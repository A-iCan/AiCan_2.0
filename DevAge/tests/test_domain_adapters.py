from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def test_build_lead_and_opportunity_records() -> None:
	from aican.agents.core.domain_adapters import build_lead_record, build_opportunity_record  # type: ignore

	lead = build_lead_record(
		{
			"lead_id": "L-100",
			"email": "l@example.com",
			"name": "Lee Example",
			"source": "unit",
			"metadata": {"utm": "abc"},
		}
	)
	assert lead.lead_id == "L-100"
	assert lead.email == "l@example.com"
	assert lead.metadata.get("utm") == "abc"

	opp = build_opportunity_record(
		{
			"opportunity_id": "O-200",
			"lead_id": "L-100",
			"product_sku": "SKU-1",
			"price_cents": 2500,
			"currency": "USD",
		}
	)
	assert opp.opportunity_id == "O-200"
	assert opp.lead_id == "L-100"
	assert opp.price_cents == 2500


