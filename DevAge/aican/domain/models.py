from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class LeadRecord:
	"""
	P0 Domain Model: LeadRecord
	- Minimal, pragmatic structure to unblock monetization agents.
	"""
	lead_id: str
	email: str
	source: str = "unknown"  # e.g., gumroad_sale, inbound_email, manual
	status: str = "new"  # new, qualified, disqualified, archived
	score_h0m: float = 0.0  # H60-derived score (0..1 or 0..100 depending on agent policy)
	last_activity: datetime = field(default_factory=datetime.utcnow)
	intent_signals: List[str] = field(default_factory=list)


@dataclass
class OpportunityRecord:
	"""
	P0 Domain Model: OpportunityRecord
	- Couples a lead to a concrete monetization target (product/offer).
	"""
	opportunity_id: str
	lead_record: LeadRecord
	product_slot_id: str  # Logical link to OfferSlotEngine entries
	value_arr_usd: float
	stage: str = "drafting"  # drafting, presented, closed_won, closed_lost
	created_at: datetime = field(default_factory=datetime.utcnow)
	agent_history: List[str] = field(default_factory=list)

"""
P0 Domain Models: LeadRecord and OpportunityRecord.
These models resolve critical import errors and establish a typed foundation
for monetization agents (H59, H60, H64, H65).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class LeadRecord:
    lead_id: str
    email: str
    source: str = "ai_scan"
    status: str = "new"  # new, qualified, disqualified, archived
    score_h0m: float = 0.0  # H60-calculated monetization score
    last_activity: datetime = field(default_factory=datetime.utcnow)
    intent_signals: List[str] = field(default_factory=list)


@dataclass
class OpportunityRecord:
    opportunity_id: str
    lead_record: LeadRecord
    product_slot_id: str  # Links to OfferSlotEngine ids or config keys
    value_arr_usd: float
    stage: str = "drafting"  # drafting, presented, closed_won, closed_lost
    created_at: datetime = field(default_factory=datetime.utcnow)
    agent_history: List[str] = field(default_factory=list)


