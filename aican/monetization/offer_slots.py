"""
Offer Slots Framework - Configuration-driven monetization surfaces

This module implements the Offer Slots Engine that reads config/offer_slots.json
and determines which offers to show based on user events, behavior, and targeting rules.

Industry Patterns:
- Stripe: Embeddable pricing tables
- AWS: Contextual quota upgrade prompts
- Salesforce: Feature gate teasers
- Google Cloud: Performance-based upgrade suggestions

Author: AiCan Monetization Team
Version: 1.0.0
Date: 2025-11-15
"""

import json
import hashlib
import random
from typing import Dict, Optional, List, Any, TYPE_CHECKING
from datetime import datetime, timedelta, timezone
from pathlib import Path

if TYPE_CHECKING:  # pragma: no cover
    from aican.monetization.offer_slot_mergeproof_bridge import MergeProofOfferBridge


class OfferSlotEngine:
    """
    Main engine for evaluating offer slot triggers and selecting variants.

    Example usage:
        engine = OfferSlotEngine()
        offer = engine.get_offer(
            slot_id="automation_run_success",
            event="automation_run_completed",
            context={
                "status": "success",
                "user": {"id": "user_123", "plan": "free", "automation_runs_count": 6}
            }
        )

        if offer:
            # Show offer to user
            engine.track_impression(offer["slot_id"], offer["variant_id"], "user_123")
    """

    def __init__(
        self,
        config_path: str = "config/offer_slots.json",
        *,
        experiment_bridge: Optional["MergeProofOfferBridge"] = None,
        slot_experiment_map: Optional[Dict[str, str]] = None,
    ):
        """
        Initialize the engine by loading offer slot configuration.

        Args:
            config_path: Path to offer_slots.json config file
            experiment_bridge: Optional monetization logger bridge
            slot_experiment_map: Optional mapping slot -> experiment id
        """
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Offer slots config not found: {config_path}")

        with open(config_file, 'r') as f:
            self.config = json.load(f)

        # Backward-compatibility: support legacy key "offers" as alias for "offer_slots"
        if "offer_slots" not in self.config and "offers" in self.config:
            # Do not mutate original list reference; create a shallow copy
            self.config["offer_slots"] = list(self.config["offers"])

        # Index slots by ID for fast lookup (raises if still missing)
        self.slots = {slot["id"]: slot for slot in self.config["offer_slots"]}
        self.global_settings = self.config.get("global_settings", {})
        self.experimentation = self.config.get("experimentation", {})

        self._experiment_bridge = experiment_bridge
        if self._experiment_bridge is None:
            try:
                from aican.monetization.offer_slot_mergeproof_bridge import MergeProofOfferBridge  # noqa: WPS433

                self._experiment_bridge = MergeProofOfferBridge(
                    slot_experiment_map=slot_experiment_map
                )
            except Exception:
                self._experiment_bridge = None

        # TODO: Connect to analytics/database for tracking
        self._user_displays = {}  # In-memory tracking (replace with DB)
        self._user_dismissals = {}  # Track dismissals

    def get_offer(
        self,
        slot_id: str,
        event: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluate if an offer should be shown based on trigger conditions.

        Args:
            slot_id: ID of the offer slot (e.g., "automation_run_success")
            event: Event name that triggered this evaluation (e.g., "automation_run_completed")
            context: Event context including user data and event-specific fields

        Returns:
            Offer dictionary with content and analytics config if conditions met, else None

        Example:
            offer = engine.get_offer(
                slot_id="automation_run_success",
                event="automation_run_completed",
                context={
                    "status": "success",
                    "user": {
                        "id": "user_123",
                        "plan": "free",
                        "automation_runs_count": 6
                    }
                }
            )

            # Returns:
            # {
            #     "slot_id": "automation_run_success",
            #     "variant_id": "control",
            #     "offer_id": "upgrade_to_pro_automation_limit",
            #     "content": {
            #         "headline": "🚀 Scale Your Automation",
            #         "body": "...",
            #         "cta_text": "Upgrade to Pro",
            #         "cta_url": "/pricing?utm_source=automation_success"
            #     },
            #     "analytics": {...}
            # }
        """
        # Check if global settings allow offers
        if not self.global_settings.get("enabled", True):
            return None

        # Get slot configuration
        slot = self.slots.get(slot_id)
        if not slot:
            raise ValueError(f"Unknown slot ID: {slot_id}")

        # Check if event matches
        if slot["trigger"]["event"] != event:
            return None

        # Evaluate all trigger conditions (AND logic)
        for condition in slot["trigger"]["conditions"]:
            if not self._evaluate_condition(condition, context):
                return None

        # Check targeting rules
        user_id = context.get("user", {}).get("id")
        if not user_id:
            raise ValueError("context.user.id is required")

        if not self._check_targeting(slot, user_id):
            return None

        # Select variant using A/B testing
        variant = self._select_variant(slot, user_id)

        return {
            "slot_id": slot_id,
            "variant_id": variant["id"],
            "offer_id": variant["offer_id"],
            "content": variant["content"],
            "analytics": slot["analytics"]
        }

    def _evaluate_condition(self, condition: Dict, context: Dict) -> bool:
        """
        Evaluate a single trigger condition.

        Args:
            condition: Condition dict with field, operator, value
            context: Event context to check against

        Returns:
            True if condition is met, False otherwise
        """
        # Navigate to field value using dot notation (e.g., "user.plan")
        field_path = condition["field"].split(".")
        value = context

        for key in field_path:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return False

            if value is None:
                return False

        operator = condition["operator"]
        target = condition["value"]

        # Evaluate based on operator
        if operator == "equals":
            return value == target
        elif operator == "in":
            return value in target
        elif operator == "greater_than":
            return value > target
        elif operator == "greater_than_or_equal":
            return value >= target
        elif operator == "less_than":
            return value < target
        elif operator == "less_than_or_equal":
            return value <= target
        elif operator == "within_hours":
            # Parse datetime and check if within hours
            if isinstance(value, str):
                value_dt = datetime.fromisoformat(value)
            elif isinstance(value, datetime):
                value_dt = value
            else:
                return False

            # Ensure timezone-aware comparison
            now = datetime.now(timezone.utc)
            cutoff = now - timedelta(hours=target)

            # Convert value_dt to UTC if it has timezone info, otherwise assume UTC
            if value_dt.tzinfo is None:
                value_dt = value_dt.replace(tzinfo=timezone.utc)
            else:
                value_dt = value_dt.astimezone(timezone.utc)

            return value_dt >= cutoff
        else:
            raise ValueError(f"Unknown operator: {operator}")

    def _check_targeting(self, slot: Dict, user_id: str) -> bool:
        """
        Check if user meets targeting rules (max displays, cooldown).

        Args:
            slot: Slot configuration
            user_id: User ID to check

        Returns:
            True if user is eligible, False otherwise
        """
        targeting = slot["targeting"]

        # Check max displays per user
        max_displays = targeting.get("max_displays_per_user")
        if max_displays is not None:
            display_count = self._get_user_display_count(slot["id"], user_id)
            if display_count >= max_displays:
                return False

        # Check cooldown period
        cooldown_hours = targeting.get("cooldown_hours")
        if cooldown_hours is not None and cooldown_hours > 0:
            last_shown = self._get_last_shown_time(slot["id"], user_id)
            if last_shown:
                cutoff = datetime.now() - timedelta(hours=cooldown_hours)
                if last_shown >= cutoff:
                    return False

        # Check if user has dismissed too many times
        if self.global_settings.get("track_dismissals", True):
            dismissal_count = self._get_user_dismissal_count(slot["id"], user_id)
            if dismissal_count >= 3:  # Hard-coded threshold (make configurable)
                return False

        return True

    def _select_variant(self, slot: Dict, user_id: str) -> Dict:
        """
        Select A/B test variant using weighted random assignment.

        Uses sticky assignments: same user always gets same variant.

        Args:
            slot: Slot configuration
            user_id: User ID for consistent hashing

        Returns:
            Selected variant dictionary
        """
        variants = slot["variants"]

        # Check if sticky assignments are enabled
        if self.experimentation.get("sticky_assignments", True):
            # Use consistent hashing based on user ID
            hash_seed = f"{slot['id']}:{user_id}:{self.experimentation.get('hash_seed', 'user_id')}"
            hash_value = int(hashlib.md5(hash_seed.encode()).hexdigest(), 16)

            # Use hash to select variant
            random.seed(hash_value)
        else:
            # Truly random assignment
            random.seed()

        # Weighted random selection
        weights = [v["weight"] for v in variants]

        # Validate weights sum to 1.0 (allow small floating-point error)
        weight_sum = sum(weights)
        if not (0.99 <= weight_sum <= 1.01):
            raise ValueError(f"Variant weights must sum to 1.0, got {weight_sum}")

        selected = random.choices(variants, weights=weights)[0]

        # Reset random seed for normal operation
        random.seed()

        return selected

    def track_impression(self, slot_id: str, variant_id: str, user_id: str) -> None:
        """
        Log that an offer was shown to a user.

        Args:
            slot_id: Offer slot ID
            variant_id: Variant ID shown
            user_id: User who saw the offer
        """
        # TODO: Send to analytics system (PostHog, Mixpanel, etc.)
        timestamp = datetime.now().isoformat()

        # Update in-memory tracking (replace with DB write)
        key = f"{slot_id}:{user_id}"
        if key not in self._user_displays:
            self._user_displays[key] = []

        self._user_displays[key].append({
            "timestamp": timestamp,
            "variant_id": variant_id
        })

        print(f"[IMPRESSION] slot={slot_id}, variant={variant_id}, user={user_id}, time={timestamp}")
        if self._experiment_bridge:
            self._experiment_bridge.log_offer_shown(
                slot_id=slot_id,
                variant_id=variant_id,
                user_id=user_id,
                properties={"phase": "impression"},
            )

    def track_click(self, slot_id: str, variant_id: str, user_id: str) -> None:
        """
        Log that a user clicked on an offer CTA.

        Args:
            slot_id: Offer slot ID
            variant_id: Variant ID clicked
            user_id: User who clicked
        """
        timestamp = datetime.now().isoformat()
        print(f"[CLICK] slot={slot_id}, variant={variant_id}, user={user_id}, time={timestamp}")

        # TODO: Send to analytics system
        if self._experiment_bridge:
            self._experiment_bridge.log_offer_clicked(
                slot_id=slot_id,
                variant_id=variant_id,
                user_id=user_id,
            )

    def track_dismiss(self, slot_id: str, variant_id: str, user_id: str) -> None:
        """
        Log that a user dismissed an offer.

        Args:
            slot_id: Offer slot ID
            variant_id: Variant ID dismissed
            user_id: User who dismissed
        """
        timestamp = datetime.now().isoformat()

        # Update dismissal tracking
        key = f"{slot_id}:{user_id}"
        if key not in self._user_dismissals:
            self._user_dismissals[key] = 0
        self._user_dismissals[key] += 1

        print(f"[DISMISS] slot={slot_id}, variant={variant_id}, user={user_id}, time={timestamp}")

        # TODO: Send to analytics system

    def track_conversion(
        self,
        slot_id: str,
        variant_id: str,
        user_id: str,
        revenue: float,
        conversion_event: str
    ) -> None:
        """
        Log that a user converted after seeing an offer.

        Args:
            slot_id: Offer slot ID
            variant_id: Variant ID that led to conversion
            user_id: User who converted
            revenue: Revenue attributed to conversion (in USD)
            conversion_event: Event name (e.g., "subscription_created")
        """
        timestamp = datetime.now().isoformat()
        print(
            f"[CONVERSION] slot={slot_id}, variant={variant_id}, user={user_id}, "
            f"event={conversion_event}, revenue=${revenue:.2f}, time={timestamp}"
        )

        # TODO: Send to analytics system with attribution
        if self._experiment_bridge:
            self._experiment_bridge.log_offer_converted(
                slot_id=slot_id,
                variant_id=variant_id,
                user_id=user_id,
                revenue=revenue,
                conversion_event=conversion_event,
            )

    def _get_user_display_count(self, slot_id: str, user_id: str) -> int:
        """Get number of times slot was shown to user."""
        key = f"{slot_id}:{user_id}"
        return len(self._user_displays.get(key, []))

    def _get_last_shown_time(self, slot_id: str, user_id: str) -> Optional[datetime]:
        """Get last time slot was shown to user."""
        key = f"{slot_id}:{user_id}"
        displays = self._user_displays.get(key, [])

        if not displays:
            return None

        last_display = displays[-1]
        return datetime.fromisoformat(last_display["timestamp"])

    def _get_user_dismissal_count(self, slot_id: str, user_id: str) -> int:
        """Get number of times user dismissed this slot."""
        key = f"{slot_id}:{user_id}"
        return self._user_dismissals.get(key, 0)

    def get_all_slots(self) -> List[Dict]:
        """Get list of all configured offer slots."""
        return list(self.slots.values())

    def validate_config(self) -> List[str]:
        """
        Validate offer slots configuration for errors.

        Returns:
            List of error messages (empty if valid)
        """
        errors = []

        for slot in self.config["offer_slots"]:
            slot_id = slot.get("id", "unknown")

            # Check required fields
            required_fields = ["id", "name", "location", "surface_type", "trigger", "targeting", "variants"]
            for field in required_fields:
                if field not in slot:
                    errors.append(f"Slot '{slot_id}': Missing required field '{field}'")

            # Validate variants
            if "variants" in slot:
                weights = [v.get("weight", 0) for v in slot["variants"]]
                weight_sum = sum(weights)

                if not (0.99 <= weight_sum <= 1.01):
                    errors.append(
                        f"Slot '{slot_id}': Variant weights must sum to 1.0, got {weight_sum}"
                    )

                for variant in slot["variants"]:
                    if "content" not in variant:
                        errors.append(f"Slot '{slot_id}': Variant missing 'content' field")

        return errors


def main():
    """CLI tool for validating offer slots configuration."""
    import sys

    engine = OfferSlotEngine()

    print("🔍 Validating offer slots configuration...")
    errors = engine.validate_config()

    if errors:
        print(f"\n❌ Found {len(errors)} error(s):\n")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)
    else:
        print("\n✅ Configuration is valid!\n")
        print(f"Loaded {len(engine.slots)} offer slots:")
        for slot_id, slot in engine.slots.items():
            variants_count = len(slot["variants"])
            location = slot["location"]
            print(f"  - {slot_id}: {slot['name']} ({variants_count} variants) @ {location}")

        sys.exit(0)


if __name__ == "__main__":
    main()
