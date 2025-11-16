"""
Domain adapters: helpers to construct canonical monetization records
from raw agent outputs, ensuring consistent shapes across the system.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Union

from aican.domain.models import LeadRecord, OpportunityRecord


def _coerce_datetime(value: Union[str, datetime, None]) -> datetime:
	if isinstance(value, datetime):
		return value
	if isinstance(value, str):
		try:
			return datetime.fromisoformat(value.replace("Z", "+00:00"))
		except ValueError:
			pass
	return datetime.now(tz=timezone.utc)


def _coerce_signals(value: Any) -> List[str]:
	if isinstance(value, list):
		return [str(item) for item in value]
	if isinstance(value, str):
		return [value]
	return []


def build_lead_record(raw: Dict[str, Any]) -> LeadRecord:
	"""
	Create a LeadRecord from raw agent output with safe defaults.

	Required keys: lead_id, email
	Optional: source, status, score_h0m, last_activity, intent_signals
	"""
	return LeadRecord(
		lead_id=str(raw.get("lead_id") or raw.get("id") or ""),
		email=str(raw.get("email") or ""),
		source=str(raw.get("source") or "unknown"),
		status=str(raw.get("status") or "new"),
		score_h0m=float(raw.get("score_h0m") or 0.0),
		last_activity=_coerce_datetime(raw.get("last_activity")),
		intent_signals=_coerce_signals(raw.get("intent_signals")),
	)


def _ensure_lead_record(raw: Dict[str, Any]) -> LeadRecord:
	lead_candidate = raw.get("lead_record") or raw.get("lead")
	if isinstance(lead_candidate, LeadRecord):
		return lead_candidate
	if isinstance(lead_candidate, dict):
		return build_lead_record(lead_candidate)
	return build_lead_record(
		{
			"lead_id": raw.get("lead_id") or raw.get("lead_record_id") or "",
			"email": raw.get("lead_email") or raw.get("email") or "",
			"source": raw.get("lead_source"),
			"status": raw.get("lead_status"),
			"intent_signals": raw.get("lead_intent_signals"),
		}
	)


def _coerce_history(value: Any) -> List[str]:
	if isinstance(value, list):
		return [str(entry) for entry in value]
	if isinstance(value, str):
		return [value]
	return []


def _resolve_value_arr_usd(raw: Dict[str, Any]) -> float:
	if raw.get("value_arr_usd") is not None:
		return float(raw["value_arr_usd"])
	if raw.get("price_cents") is not None:
		return float(raw["price_cents"]) / 100.0
	if raw.get("price_usd") is not None:
		return float(raw["price_usd"])
	return 0.0


def build_opportunity_record(raw: Dict[str, Any]) -> OpportunityRecord:
	"""
	Create an OpportunityRecord from raw agent output with safe defaults.

	Required keys: opportunity_id, lead (or lead_id/email), product_slot_id, value
	Optional: stage, agent_history
	"""
	lead = _ensure_lead_record(raw)
	return OpportunityRecord(
		opportunity_id=str(raw.get("opportunity_id") or raw.get("id") or ""),
		lead_record=lead,
		product_slot_id=str(raw.get("product_slot_id") or raw.get("product_sku") or "unknown"),
		value_arr_usd=_resolve_value_arr_usd(raw),
		stage=str(raw.get("stage") or "drafting"),
		agent_history=_coerce_history(raw.get("agent_history")),
	)


