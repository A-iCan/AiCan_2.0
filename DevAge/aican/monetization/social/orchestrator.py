import time
from typing import Dict, Any, Optional

from aican.integrations.notion_client import NotionClient
from aican.orchestration.n8n_client import N8nClient


def _validate_post_payload(payload: Dict[str, Any]) -> Optional[str]:
	"""
	Minimal contract validation for orchestration payloads.
	Required: text/caption-like field OR media URLs, plus channel/campaign_id provided separately by caller.
	Returns error message string if invalid, else None.
	"""
	if not isinstance(payload, dict):
		return "invalid_payload_type"
	if not payload.get("text") and not payload.get("caption") and not payload.get("media_urls"):
		return "missing_content"
	return None


def execute_social_post_orchestration(
	*,
	post_payload: Dict[str, Any],
	guardrail_passed: bool,
	dry_run: bool,
	campaign_id: Optional[str],
	channel: str,
	correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
	"""
	Shared orchestration for H64/H65 agents.
	- If dry_run: no external call; returns {"status": "DRY_RUN"}.
	- If guardrail failed: returns {"status": "BLOCKED"}.
	- Else: triggers n8n and logs to Notion; fail-fast on error.
	"""
	if dry_run:
		return {"status": "DRY_RUN"}
	if not guardrail_passed:
		return {"status": "BLOCKED", "error": "guardrail_failed"}
	validation_error = _validate_post_payload(post_payload)
	if validation_error:
		return {"status": "FAILED", "error": validation_error}

	n8n = N8nClient()
	payload = {"campaign_id": campaign_id, "channel": channel, **post_payload}
	if correlation_id:
		payload["correlation_id"] = correlation_id
	n8n_result = n8n.trigger_social_post(payload)

	notion = NotionClient()
	if n8n_result.get("status") == "FAILED":
		notion.log_social_post_result(
			{
				"campaign_id": campaign_id or f"{channel}-{int(time.time())}",
				"status": "FAILED",
				"channel": channel,
				"error": n8n_result.get("error"),
			}
		)
		return {"status": "FAILED", "error": n8n_result.get("error")}

	notion.log_social_post_result(
		{
			"campaign_id": campaign_id or f"{channel}-{int(time.time())}",
			"status": "INITIATED",
			"channel": channel,
			"external_id": n8n_result.get("external_id"),
		}
	)
	return {
		"status": "INITIATED",
		"external_id": n8n_result.get("external_id"),
		"workflow_id": n8n_result.get("workflow_id"),
		"idempotency_key": n8n_result.get("idempotency_key"),
		"signature": n8n_result.get("signature"),
	}


