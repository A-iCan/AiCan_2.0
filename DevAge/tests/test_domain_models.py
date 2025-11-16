import pytest

from aican.domain import (
	LeadRecord,
	OpportunityRecord,
	new_lead,
	new_opportunity,
)


def test_new_lead_and_serialization():
	lead = new_lead("customer@example.com", name="Jane", source="gumroad_sale")
	assert isinstance(lead, LeadRecord)
	assert lead.email == "customer@example.com"
	s = lead.serialize()
	assert s["email"] == "customer@example.com"


def test_lead_immutability_with_tag_and_metadata():
	lead = new_lead("a@b.co")
	lead2 = lead.with_tag("vip").with_metadata("plan", "pro")
	assert lead is not lead2
	assert "vip" in lead2.tags
	assert lead2.metadata["plan"] == "pro"


def test_invalid_email_raises():
	with pytest.raises(ValueError):
		new_lead("not-an-email")


def test_opportunity_stage_and_close_autoset():
	lead = new_lead("c@example.org")
	opp = new_opportunity(lead.id, stage="qualified", product_sku="aican-pro", probability=0.4)
	assert isinstance(opp, OpportunityRecord)
	opp2 = opp.advance_stage("closed_won", probability=0.95)
	assert opp2.stage == "closed_won"
	assert opp2.closed_at is not None


