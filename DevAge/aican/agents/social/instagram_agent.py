from aican.orchestration.n8n_client import N8nClient
from typing import Any, Dict

from aican.integrations.notion_client import NotionClient

class InstagramAgent:
    def __init__(self, dry_run: bool = True) -> None:
        self.dry_run = dry_run
        self.notion = NotionClient()

    def publish(self, post: Any) -> Any:
        # Minimal stub: simulate success and log to Notion
        result: Dict[str, Any] = {
            "campaign_id": getattr(post, "campaign_id", "UNKNOWN"),
            "status": "SUCCESS",
            "channel": "INSTAGRAM",
            "external_id": "stub-post-id"
        }
        self.n8n = getattr(self, "n8n", N8nClient())
        self.n8n.execute_workflow({"channel": result.get("channel"), "campaign_id": result.get("campaign_id"), "external_id": result.get("external_id"), "status": result.get("status")})
        self.notion.log_social_post_result(result)
        return type("Result", (), {"status": "SUCCESS", "error": None})()
