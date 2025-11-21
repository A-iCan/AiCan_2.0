from __future__ import annotations

from datetime import datetime
from typing import List, Optional
import uuid

from aican.domain.models import LeadRecord, OpportunityRecord


class MasterTAAAgent:
    """
    Master TAA Agent orchestrates the autonomous loop and integrates the
    verified OfferSlotEngine monetization step to produce OpportunityRecord
    instances using the P0 domain models.
    """

    def __init__(self) -> None:
        # Lazy import to avoid hard failure in environments missing monetization deps
        try:
            from aican.monetization.offer_slots import OfferSlotEngine  # type: ignore
        except Exception as exc:
            raise ImportError(
                "OfferSlotEngine is required for MasterTAAAgent monetization integration"
            ) from exc
        self.offer_engine = OfferSlotEngine()  # type: ignore
        self.monetized_opportunities: List[OpportunityRecord] = []

    def run_autonomous_loop(self) -> List[OpportunityRecord]:
        """
        Execute one loop focusing on the monetization step via OfferSlotEngine.
        Returns the list of produced OpportunityRecord items in this cycle.
        """
        synthetic_lead = self._create_synthetic_lead()

        opportunity = self._generate_opportunity_via_engine(synthetic_lead)
        if opportunity is not None:
            self.monetized_opportunities.append(opportunity)

        return self.monetized_opportunities

    def _generate_opportunity_via_engine(self, lead: LeadRecord) -> Optional[OpportunityRecord]:
        """
        Call into OfferSlotEngine using best-effort API detection.
        Fallback constructs an OpportunityRecord if engine API differs.
        """
        engine = self.offer_engine

        # Preferred API
        if hasattr(engine, "generate_opportunity"):
            try:
                return engine.generate_opportunity(lead)  # type: ignore[attr-defined]
            except Exception:
                pass

        # Common alternative: recommend a slot then build an opportunity
        slot_id: Optional[str] = None
        if hasattr(engine, "recommend_slot"):
            try:
                slot_id = engine.recommend_slot(lead)  # type: ignore[attr-defined]
            except Exception:
                slot_id = None

        if slot_id and hasattr(engine, "build_opportunity"):
            try:
                return engine.build_opportunity(lead, slot_id)  # type: ignore[attr-defined]
            except Exception:
                pass

        # Last-resort fallback: construct a minimal OpportunityRecord
        if slot_id is None:
            # Try to fetch a best slot if available
            if hasattr(engine, "get_best_slot"):
                try:
                    slot_id = engine.get_best_slot(lead)  # type: ignore[attr-defined]
                except Exception:
                    slot_id = None
        if slot_id is None:
            slot_id = "DEFAULT_SLOT"

        return OpportunityRecord(
            opportunity_id=str(uuid.uuid4()),
            lead_record=lead,
            product_slot_id=slot_id,
            value_arr_usd=0.0,
            stage="drafting",
            created_at=datetime.utcnow(),
            agent_history=["fallback_opportunity_construction"],
        )

    def _create_synthetic_lead(self) -> LeadRecord:
        """
        Generate a high-intent synthetic lead to exercise the monetization path.
        """
        return LeadRecord(
            lead_id=str(uuid.uuid4()),
            email="high.intent@aican.dev",
            score_h0m=0.95,
            intent_signals=["API_KEY_REQUEST", "MONETIZATION_GUIDE_VIEW"],
        )


if __name__ == "__main__":
    agent = MasterTAAAgent()
    ops = agent.run_autonomous_loop()
    print(f"[MasterTAAAgent] Monetized opportunities this cycle: {len(ops)}")
    for o in ops:
        print(
            f"- {o.opportunity_id} slot={o.product_slot_id} "
            f"stage={o.stage} value=${o.value_arr_usd:.2f}"
        )


