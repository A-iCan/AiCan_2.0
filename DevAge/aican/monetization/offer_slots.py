from datetime import datetime
from typing import Any, Dict, Optional
import random
import uuid


class OfferSlotEngine:
    """
    Minimal OfferSlotEngine used for generating demo offers.
    This version is dependency-free and designed for quick verification.
    """

    def generate_offer_for_slot(self, customer_id: str, slot_type: str = "standard") -> Dict[str, Any]:
        base_price = {"standard": 99, "premium": 199, "enterprise": 999}.get(slot_type, 99)
        discount_pct = random.choice([0, 5, 10, 15, 20])
        final_price = round(base_price * (1 - discount_pct / 100.0), 2)
        return {
            "customer_id": customer_id,
            "slot_type": slot_type,
            "base_price": base_price,
            "discount_pct": discount_pct,
            "final_price": final_price,
            "offer_id": f"offer_{int(datetime.utcnow().timestamp())}",
            "message": f"{slot_type.title()} plan at ${final_price} ({discount_pct}% off)",
            "generated_at": datetime.utcnow().isoformat(),
        }

    # Back-compat convenience method used by upstream scripts
    def generate_offer_for_customer(self, customer_id: str) -> Dict[str, Any]:
        return self.generate_offer_for_slot(customer_id=customer_id, slot_type="standard")

    def generate_opportunity(self, lead: Any) -> Optional[Any]:
        """
        Generate an OpportunityRecord from a LeadRecord.
        Uses lead score_h0m to determine slot tier and calculates ARR value.
        
        Args:
            lead: LeadRecord instance with score_h0m and intent_signals
            
        Returns:
            OpportunityRecord with calculated value_arr_usd, or None if lead score too low
        """
        # Import here to avoid circular dependency
        from aican.domain.models import OpportunityRecord
        
        # Threshold: only generate opportunities for high-intent leads
        if not hasattr(lead, 'score_h0m') or lead.score_h0m < 0.7:
            return None
        
        # Determine slot tier based on lead score and intent signals
        score = lead.score_h0m
        intent_signals = getattr(lead, 'intent_signals', [])
        
        # High score (>=0.9) or enterprise signals → enterprise tier
        if score >= 0.9 or any('ENTERPRISE' in str(s).upper() for s in intent_signals):
            slot_id = "API_CORE_ENTERPRISE"
            base_arr = 999.00
        # Medium-high score (>=0.85) or premium signals → premium tier
        elif score >= 0.85 or any('PREMIUM' in str(s).upper() for s in intent_signals):
            slot_id = "API_CORE_PRO"
            base_arr = 199.00
        # Standard tier for qualified leads
        else:
            slot_id = "API_CORE_STANDARD"
            base_arr = 99.00
        
        # Apply small variance based on intent signals (up to +20% for strong signals)
        signal_bonus = min(len(intent_signals) * 0.05, 0.20)
        value_arr_usd = round(base_arr * (1 + signal_bonus), 2)
        
        return OpportunityRecord(
            opportunity_id=str(uuid.uuid4()),
            lead_record=lead,
            product_slot_id=slot_id,
            value_arr_usd=value_arr_usd,
            stage="drafting",
            created_at=datetime.utcnow(),
            agent_history=["OfferSlotEngine.generate_opportunity"],
        )


