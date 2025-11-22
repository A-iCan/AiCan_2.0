from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class LeadRecord:
    lead_id: str
    email: str
    name: str = ""
    source: str = "ai_scan"
    status: str = "new"  # new, qualified, disqualified, archived
    score_h0m: float = 0.0  # H60-calculated monetization score
    last_activity: datetime = field(default_factory=datetime.utcnow)
    intent_signals: List[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass
class OpportunityRecord:
    opportunity_id: str
    lead_record: Optional[LeadRecord] = None
    product_slot_id: str = ""  # Links to OfferSlotEngine ids or config keys
    value_arr_usd: float = 0.0
    stage: str = "drafting"  # drafting, presented, closed_won, closed_lost
    created_at: datetime = field(default_factory=datetime.utcnow)
    agent_history: List[str] = field(default_factory=list)
    # Legacy/alternate fields accepted by some tests
    lead_id: Optional[str] = None
    product_sku: Optional[str] = None
    price_cents: Optional[int] = None
    currency: str = "USD"
    metadata: dict = field(default_factory=dict)


