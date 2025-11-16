from aican.domain import LeadRecord, OpportunityRecord
from datetime import datetime


def test_leadrecord_instantiation_basic():
	lead = LeadRecord(lead_id="L-1", email="user@example.com", source="test")
	assert lead.lead_id == "L-1"
	assert lead.email == "user@example.com"
	assert isinstance(lead.last_activity, datetime)


def test_opportunityrecord_instantiation_basic():
	lead = LeadRecord(lead_id="L-2", email="buyer@example.com", source="test")
	opp = OpportunityRecord(
		opportunity_id="O-1",
		lead_record=lead,
		product_slot_id="OFFER-123",
		value_arr_usd=588.0,
	)
	assert opp.opportunity_id == "O-1"
	assert opp.lead_record.lead_id == "L-2"
	assert opp.product_slot_id == "OFFER-123"

