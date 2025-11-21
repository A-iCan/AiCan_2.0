"""Runtime adapter that pairs OfferSlotEngine with MergeProof experiment logging."""

from __future__ import annotations

from typing import Any, Dict, Optional

from aican.monetization.offer_slot_mergeproof_bridge import MergeProofOfferBridge
from aican.monetization.offer_slots import OfferSlotEngine


class OfferSlotExperimentRuntime:
    """High-level facade combining the slots engine with monetization logging."""

    def __init__(
        self,
        *,
        engine: Optional[OfferSlotEngine] = None,
        bridge: Optional[MergeProofOfferBridge] = None,
        slot_experiment_map: Optional[Dict[str, str]] = None,
    ) -> None:
        self.engine = engine or OfferSlotEngine()
        self.bridge = bridge or MergeProofOfferBridge(slot_experiment_map=slot_experiment_map)

    # ------------------------------------------------------------------
    # Offer evaluation + logging helpers
    # ------------------------------------------------------------------

    def get_offer(self, slot_id: str, event: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        offer = self.engine.get_offer(slot_id=slot_id, event=event, context=context)
        if offer:
            user_id = context.get("user", {}).get("id")
            correlation_id = context.get("correlation_id")
            self.bridge.log_offer_shown(
                slot_id=slot_id,
                variant_id=offer["variant_id"],
                user_id=user_id or "unknown-user",
                account_id=context.get("user", {}).get("account_id"),
                correlation_id=correlation_id,
                properties={"offer": offer},
            )
        return offer

    def track_impression(self, slot_id: str, variant_id: str, user_id: str, **kwargs: Any) -> None:
        self.bridge.log_offer_shown(
            slot_id=slot_id,
            variant_id=variant_id,
            user_id=user_id,
            properties={"phase": "impression", **kwargs},
        )
        self.engine.track_impression(slot_id, variant_id, user_id)

    def track_click(self, slot_id: str, variant_id: str, user_id: str, **kwargs: Any) -> None:
        self.bridge.log_offer_clicked(
            slot_id=slot_id,
            variant_id=variant_id,
            user_id=user_id,
            properties=kwargs,
        )
        self.engine.track_click(slot_id, variant_id, user_id)

    def track_conversion(
        self,
        slot_id: str,
        variant_id: str,
        user_id: str,
        revenue: float,
        *,
        currency: str = "USD",
        conversion_event: str = "subscription_created",
        **kwargs: Any,
    ) -> None:
        self.bridge.log_offer_converted(
            slot_id=slot_id,
            variant_id=variant_id,
            user_id=user_id,
            revenue=revenue,
            currency=currency,
            conversion_event=conversion_event,
            properties=kwargs,
        )
        self.engine.track_conversion(slot_id, variant_id, user_id, revenue, conversion_event)


__all__ = ["OfferSlotExperimentRuntime"]
