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
	Required keys: id, email
	Optional: name, source, tags, metadata
	"""
	return LeadRecord(
		id=str(raw.get("lead_id") or raw.get("id") or ""),
		email=str(raw.get("email") or ""),
		name=raw.get("name"),
		source=raw.get("source"),
		tags=list(raw.get("tags") or []),
		metadata=dict(raw.get("metadata") or {}),
	)


def build_opportunity_record(raw: Dict[str, Any]) -> OpportunityRecord:
	"""
	Create an OpportunityRecord from raw agent output with safe defaults.
	Required keys: id, lead_id, stage
	Optional: product_sku, probability, notes
	"""
	return OpportunityRecord(
		id=str(raw.get("opportunity_id") or raw.get("id") or ""),
		lead_id=str(raw.get("lead_id") or ""),
		stage=str(raw.get("stage") or "new"),
		product_sku=raw.get("product_sku"),
		probability=float(raw.get("probability") or 0.0),
		notes=list(raw.get("notes") or []),
	)


