"""
Domain adapters: helpers to construct canonical monetization records
from raw agent outputs, ensuring consistent shapes across the system.
"""
from __future__ import annotations

from typing import Any, Dict

from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore


def build_lead_record(raw: Dict[str, Any]) -> LeadRecord:
	"""
	Create a LeadRecord from raw agent output with safe defaults.
	Required keys: lead_id, email
	Optional: name, source, metadata
	"""
	return LeadRecord(
		lead_id=str(raw.get("lead_id") or raw.get("id") or ""),
		email=str(raw.get("email") or ""),
		name=str(raw.get("name") or ""),
		source=str(raw.get("source") or "unknown"),
		metadata=dict(raw.get("metadata") or {}),
	)


def build_opportunity_record(raw: Dict[str, Any]) -> OpportunityRecord:
	"""
	Create an OpportunityRecord from raw agent output with safe defaults.
	Required keys: opportunity_id, lead_id, product_sku, price_cents, currency
	Optional: metadata
	"""
	return OpportunityRecord(
		opportunity_id=str(raw.get("opportunity_id") or raw.get("id") or ""),
		lead_id=str(raw.get("lead_id") or ""),
		product_sku=str(raw.get("product_sku") or ""),
		price_cents=int(raw.get("price_cents") or 0),
		currency=str(raw.get("currency") or "USD"),
		metadata=dict(raw.get("metadata") or {}),
	)


