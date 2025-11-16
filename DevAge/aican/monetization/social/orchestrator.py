import time
from typing import Dict, Any, Optional

from aican.integrations.notion_client import NotionClient
from aican.orchestration.n8n_client import N8nClient


def execute_social_post_orchestration(
	*,
	post_payload: Dict[str, Any],
	guardrail_passed: bool,
	dry_run: bool,
	campaign_id: Optional[str],
	channel: str,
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

	n8n = N8nClient()
	n8n_result = n8n.trigger_social_post({"campaign_id": campaign_id, "channel": channel, **post_payload})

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
	}


