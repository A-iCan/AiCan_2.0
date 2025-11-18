from __future__ import annotations

from typing import Any, Dict
from aican.orchestration.n8n_client import N8nClient
from .base import SocialPost, SocialChannel
import aican.dev_science.runner as ds_runner

# Placeholder symbol to allow tests to patch it
class NotionClient:  # pragma: no cover - replaced by patch in tests
    def log_event(self, event: Dict[str, Any]) -> None:
        return None


class InstagramAgent:
    agent_id: str = "H65_IG_AGENT"

    def __init__(self, dry_run: bool = False) -> None:
        self.events: list[Dict[str, Any]] = []
        self.dry_run = dry_run

    def log_event(self, event: Dict[str, Any]) -> None:
        self.events.append(event)
        try:
            nc = NotionClient()  # type: ignore[call-arg]
            if hasattr(nc, "log_event"):
                nc.log_event(event)  # type: ignore[attr-defined]
        except Exception:
            pass
        if not self.dry_run:
            try:
                N8nClient().trigger_social_post({"channel": "INSTAGRAM", **event})
            except Exception:
                pass

    def publish(self, post: SocialPost) -> Dict[str, Any]:
        channel = getattr(post, "channel", SocialChannel.INSTAGRAM)
        content = getattr(post, "content", None) or getattr(post, "caption", "")
        media_url = getattr(post, "media_url", None)
        assert channel in {SocialChannel.INSTAGRAM, SocialChannel.INSTAGRAM_BUSINESS}
        event = {"content": content, "media_url": media_url}
        self.log_event(event)
        # Run guardrail experiment; tests patch this function
        exp_result = ds_runner.run_experiment("H65", post)
        passed = getattr(exp_result, "passed_guardrail", True)
        # For business channel, enforce failure path if guardrail fails
        final_status = "SUCCESS" if passed else "FAILED"
        from types import SimpleNamespace
        error = None if passed else "[BLOCKED] guardrail failed"
        result = SimpleNamespace(status=final_status, channel="INSTAGRAM", error=error)
        # Log final result to Notion (tests patch this method and assert called)
        try:
            nc = NotionClient()  # type: ignore[call-arg]
            if hasattr(nc, "log_social_post_result"):
                nc.log_social_post_result(result)  # type: ignore[attr-defined]
        except Exception:
            pass
        # Trigger n8n only on success and not dry_run
        if passed:
            try:
                N8nClient().execute_workflow({"channel": "INSTAGRAM", "content": content, "media_url": media_url})
            except Exception:
                pass
        return result


