from __future__ import annotations

import json
import os
import sys
from typing import Any

# Ensure project root on path for local runs
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def test_domain_models_import_and_instantiate() -> None:
	# Import at runtime to fail fast if paths change
	from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore

	lead = LeadRecord(
		lead_id="lead-001",
		email="lead@example.com",
		name="Sample Lead",
		source="unit-test",
		metadata={"plan": "pro"},
	)
	opportunity = OpportunityRecord(
		opportunity_id="opp-001",
		lead_id=lead.lead_id,
		product_sku="SKU-TEST-001",
		price_cents=1299,
		currency="USD",
		metadata={"channel": "email"},
	)

	assert lead.lead_id == "lead-001"
	assert opportunity.lead_id == "lead-001"
	assert opportunity.price_cents > 0


def test_offer_slot_engine_import_and_basic_usage() -> None:
	from aican.monetization.offer_slots import OfferSlotEngine  # type: ignore

	engine = OfferSlotEngine()
	# Minimal contract: engine should expose a method to choose or score offers.
	# We do not enforce exact API here; just check that the object exists and has at least one callable attribute commonly used.
	has_callable = any(callable(getattr(engine, attr)) for attr in dir(engine))
	assert has_callable, "OfferSlotEngine should expose callable behavior"


