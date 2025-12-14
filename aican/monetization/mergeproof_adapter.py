# src/aican/monetization/mergeproof_adapter.py
"""
MergeProof Engagement to Monetization Adapter (refactored for DI, testability, and calibration).
"""

from __future__ import annotations
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

# Preserve the original devage-root heuristics used for backwards compatibility
import sys
current_file = Path(__file__).resolve()
devage_root = current_file.parent.parent.parent.parent.parent
if not (devage_root / "aican" / "domain" / "models.py").exists():
    devage_root = devage_root.parent
if str(devage_root) not in sys.path:
    sys.path.insert(0, str(devage_root))

from aican.domain.models import LeadRecord, OpportunityRecord  # noqa: E402
# OfferSlotEngine may live in a different repo; accept DI to reduce coupling
try:
    from aican.monetization.offer_slots import OfferSlotEngine  # noqa: E402
except Exception:
    OfferSlotEngine = None  # will raise if not provided

logger = logging.getLogger(__name__)


class MergeProofToMonetizationAdapter:
    """
    Adapter that converts MergeProof engagement results into monetization primitives.

    Use dependency injection for OfferSlotEngine to allow vendoring/versioning.
    """

    def __init__(self, offer_engine: Optional[Any] = None):
        """
        Initialize the adapter.

        Args:
            offer_engine: Optional instance implementing OfferSlotEngine interface.
                          If None, we will attempt to construct OfferSlotEngine() if available.
        """
        if offer_engine is not None:
            self.offer_engine = offer_engine
        else:
            if OfferSlotEngine is None:
                raise RuntimeError("OfferSlotEngine not found. Please provide offer_engine or vendor OfferSlotEngine.")
            self.offer_engine = OfferSlotEngine()

    def create_lead_record(self, engagement_result: Dict[str, Any]) -> LeadRecord:
        email = engagement_result.get("customer_email") or engagement_result.get("email")
        name = engagement_result.get("customer_name") or engagement_result.get("name") or "Unknown"

        repo_url = engagement_result.get("repo_url", "")
        if repo_url and "/" in repo_url:
            company = engagement_result.get("company") or repo_url.split("/")[-2]
        else:
            company = engagement_result.get("company") or "Unknown"

        experiment_id = engagement_result.get("experiment_id") or engagement_result.get("hypothesis_id", "unknown")
        created_at = engagement_result.get("created_at") or datetime.now(timezone.utc).isoformat()

        lead = LeadRecord(
            lead_id=f"lead_{engagement_result.get('engagement_id', experiment_id)}",
            email=email or f"lead_{experiment_id}@mergeproof.local",
            name=name,
            source="mergeproof_engagement",
            status="new",
            metadata={
                "repo_url": repo_url,
                "experiment_id": experiment_id,
                "engagement_type": "mergeproof_audit",
                "company": company,
                "created_at": created_at,
            },
        )
        logger.info("Created LeadRecord: %s for %s", lead.lead_id, email)
        return lead

    def create_opportunity_record(self, engagement_result: Dict[str, Any], lead: LeadRecord) -> OpportunityRecord:
        lighthouse_delta = engagement_result.get("lighthouse_delta", {}) or {}
        performance_delta = max(0, int(lighthouse_delta.get("performance", 0)))
        accessibility_delta = max(0, int(lighthouse_delta.get("accessibility", 0)))
        case_study = bool(engagement_result.get("case_study_mentioned", False))

        base_value = int(os.getenv("MERGEPROOF_BASE_VALUE", "1500"))
        performance_multiplier = 1.0 + (performance_delta / 100.0)
        case_study_bonus = int(os.getenv("MERGEPROOF_CASE_STUDY_BONUS", "500")) if case_study else 0

        estimated_value = int(base_value * performance_multiplier + case_study_bonus)

        status = engagement_result.get("status", "unknown")
        if status == "completed":
            stage = "closed_won"
        elif status == "failed":
            stage = "closed_lost"
        else:
            stage = "drafting"

        opportunity = OpportunityRecord(
            opportunity_id=f"opp_{engagement_result.get('engagement_id', 'unknown')}",
            lead_record=lead,
            lead_id=lead.lead_id,
            product_slot_id=f"mergeproof_audit_{engagement_result.get('engagement_id', 'unknown')}",
            product_sku="mergeproof_audit",
            value_arr_usd=float(estimated_value),
            stage=stage,
            price_cents=int(estimated_value * 100),
            currency="USD",
            metadata={
                "repo_url": engagement_result.get("repo_url", ""),
                "experiment_id": engagement_result.get("experiment_id", ""),
                "lighthouse_delta": lighthouse_delta,
                "performance_delta": performance_delta,
                "accessibility_delta": accessibility_delta,
                "case_study_mentioned": case_study,
                "engagement_status": status,
                "created_at": engagement_result.get("created_at") or datetime.now(timezone.utc).isoformat(),
            },
        )
        logger.info("Created OpportunityRecord: %s (stage=%s, value=$%s)", opportunity.opportunity_id, stage, estimated_value)
        return opportunity

    def generate_offer_slot_config(self, engagement_result: Dict[str, Any], opportunity: OpportunityRecord) -> Dict[str, Any]:
        lighthouse_delta = engagement_result.get("lighthouse_delta", {}) or {}
        performance_delta = max(0, int(lighthouse_delta.get("performance", 0)))

        # Parameterize tiers via env vars to allow calibration without code change
        premium_threshold = int(os.getenv("MERGEPROOF_PREMIUM_THRESHOLD", "20"))
        standard_threshold = int(os.getenv("MERGEPROOF_STANDARD_THRESHOLD", "10"))
        premium_price = int(os.getenv("MERGEPROOF_PREMIUM_PRICE", "2500"))
        standard_price = int(os.getenv("MERGEPROOF_STANDARD_PRICE", "1500"))
        basic_price = int(os.getenv("MERGEPROOF_BASIC_PRICE", "1000"))
        case_study_bonus_amount = int(os.getenv("MERGEPROOF_CASE_STUDY_BONUS", "500"))

        if performance_delta >= premium_threshold:
            tier = "premium"
            base_price = premium_price
        elif performance_delta >= standard_threshold:
            tier = "standard"
            base_price = standard_price
        else:
            tier = "basic"
            base_price = basic_price

        if engagement_result.get("case_study_mentioned", False):
            base_price += case_study_bonus_amount

        offer_config = {
            "slot_id": f"offer_{opportunity.opportunity_id}",
            "product": "mergeproof_audit",
            "tier": tier,
            "price_cents": int(base_price * 100),
            "currency": "USD",
            "metadata": {
                "opportunity_id": opportunity.opportunity_id,
                "lead_id": opportunity.lead_id,
                "repo_url": engagement_result.get("repo_url", ""),
                "experiment_id": engagement_result.get("experiment_id", ""),
                "performance_delta": performance_delta,
                "accessibility_delta": lighthouse_delta.get("accessibility", 0),
                "case_study_mentioned": engagement_result.get("case_study_mentioned", False),
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        }
        logger.info("Generated offer slot config: %s (tier=%s, price=$%s)", offer_config["slot_id"], tier, base_price)
        return offer_config

    def process_engagement(self, engagement_result: Dict[str, Any]) -> Dict[str, Any]:
        lead = self.create_lead_record(engagement_result)
        opportunity = self.create_opportunity_record(engagement_result, lead)
        offer_config = self.generate_offer_slot_config(engagement_result, opportunity)
        offer_summary = self._generate_offer_summary(offer_config, opportunity)
        # Optionally register offer with offer_engine if interface supports it
        try:
            if hasattr(self.offer_engine, "register_offer"):
                self.offer_engine.register_offer(offer_config)
        except Exception as e:
            logger.warning("offer_engine.register_offer failed: %s", e)

        return {
            "lead": lead,
            "opportunity": opportunity,
            "offer_config": offer_config,
            "offer_summary": offer_summary,
        }

    def _generate_offer_summary(self, offer_config: Dict[str, Any], opportunity: OpportunityRecord) -> str:
        price = offer_config["price_cents"] / 100
        tier = offer_config["tier"]
        performance_delta = offer_config["metadata"].get("performance_delta", 0)
        summary = f"""
MergeProof Audit Offer Summary
==============================
Tier: {tier.upper()}
Price: ${price:,.2f} USD
Performance Uplift: {performance_delta}%
Opportunity Stage: {opportunity.stage}
Estimated Value: ${opportunity.value_arr_usd:,.2f} USD

Repository: {opportunity.metadata.get('repo_url', 'N/A')}
Experiment ID: {opportunity.metadata.get('experiment_id', 'N/A')}
        """.strip()
        return summary
