from typing import Any, Dict

from aican.integrations.notion_client import NotionClient

class FacebookAgent:
    def __init__(self, dry_run: bool = True) -> None:
        self.dry_run = dry_run
        self.notion = NotionClient()

    def publish(self, post: Any) -> Any:
        # Minimal stub: simulate success and log to Notion
        result: Dict[str, Any] = {
            "campaign_id": getattr(post, "campaign_id", "UNKNOWN"),
            "status": "SUCCESS",
            "channel": "FACEBOOK",
            "external_id": "stub-post-id"
        }
        self.notion.log_social_post_result(result)
        return type("Result", (), {"status": "SUCCESS", "error": None})()
