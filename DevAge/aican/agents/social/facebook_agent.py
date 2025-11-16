"""
Facebook posting agent.

Supports two modes:
1. N8n bridge mode (preferred): Posts via N8N_FACEBOOK_WEBHOOK_URL
2. Direct client mode (fallback): Uses a local facebook_client instance

This design keeps Facebook Graph API complexity out of AiCan core,
delegating to n8n for token management, page selection, etc.

Environment variables:
- N8N_FACEBOOK_WEBHOOK_URL: Webhook endpoint for Facebook posting via n8n

Integration with existing ecosystem:
- Logs to Notion via NotionIntegrationAgent (caller's responsibility)
- Logs to Scientific Notebook for TAA analysis (caller's responsibility)
- Can be orchestrated by TuAgent/MasterOrchestratorTu
"""

import os
from typing import Any, Optional
import requests

from .base import BaseSocialAgent, SocialPost, SocialPostResult, SocialChannel
from aican.integrations.notion_client import NotionClient


class FacebookAgent(BaseSocialAgent):
    """
    Facebook posting agent.

    Prefers bridging via n8n. If N8N_FACEBOOK_WEBHOOK_URL is not set,
    optionally falls back to a local `facebook_client`.

    Usage with n8n:
        os.environ["N8N_FACEBOOK_WEBHOOK_URL"] = "https://n8n.example.com/webhook/fb-post"
        agent = FacebookAgent(dry_run=False)
        result = agent.publish(post)

    Usage with local client:
        from integrations.facebook_client import FacebookClient
        client = FacebookClient(access_token="...")
        agent = FacebookAgent(dry_run=False, facebook_client=client)
        result = agent.publish(post)

    Dry-run mode (safe testing):
        agent = FacebookAgent(dry_run=True)
        result = agent.publish(post)  # No actual API call
    """

    def __init__(self, dry_run: bool = False, facebook_client: Optional[Any] = None):
        """
        Initialize Facebook agent.

        Args:
            dry_run: If True, simulates posting without calling APIs
            facebook_client: Optional direct Facebook Graph API client
        """
        super().__init__(dry_run=dry_run)
        self._webhook_url = os.getenv("N8N_FACEBOOK_WEBHOOK_URL")
        self._facebook_client = facebook_client

    def publish(self, post: SocialPost) -> SocialPostResult:
        """
        Publish a post to Facebook Page.

        Args:
            post: Social post with channel=FACEBOOK_PAGE

        Returns:
            SocialPostResult with platform response

        Raises:
            ValueError: If post.channel is not FACEBOOK_PAGE
            RuntimeError: If agent is misconfigured (no webhook URL or client)
        """
        # Validate channel routing
        if post.channel != SocialChannel.FACEBOOK_PAGE:
            raise ValueError(
                f"FacebookAgent can only handle FACEBOOK_PAGE, got {post.channel}."
            )

        # Validate content
        self.validate_post(post)

        # Dry-run mode: simulate success
        if self.dry_run:
            _res = SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="SUCCESS",
                raw_response={"dry_run": True, "caption": post.caption},
            )
            try:
                NotionClient().log_social_post_result(
                    {
                        "campaign_id": post.campaign_id,
                        "status": _res.status,
                        "channel": post.channel.name,
                        "external_id": _res.external_id,
                    }
                )
            except Exception:
                pass
            return _res

        # Mode 1: N8n webhook (preferred)
        if self._webhook_url:
            return self._publish_via_n8n(post)

        # Mode 2: Direct client (fallback)
        if self._facebook_client:
            return self._publish_via_client(post)

        # Configuration error
        raise RuntimeError(
            "FacebookAgent misconfigured: set N8N_FACEBOOK_WEBHOOK_URL or provide a facebook_client."
        )

    def _publish_via_n8n(self, post: SocialPost) -> SocialPostResult:
        """Publish via n8n webhook."""
        payload = {
            "campaign_id": post.campaign_id,
            "caption": post.caption,
            "media_url": post.media_url,
            "link_url": post.link_url,
            "metadata": post.metadata,
        }

        try:
            resp = requests.post(self._webhook_url, json=payload, timeout=10)
            try:
                data = resp.json()
            except Exception:
                data = {"text": resp.text}

            status = "SUCCESS" if resp.ok else "FAILED"
            external_id = data.get("post_id") if isinstance(data, dict) else None

            _res = SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=external_id,
                status=status,
                raw_response=data,
                error=None if resp.ok else (
                    data.get("error") if isinstance(data, dict) else resp.text
                ),
            )
            try:
                NotionClient().log_social_post_result(
                    {
                        "campaign_id": post.campaign_id,
                        "status": _res.status,
                        "channel": post.channel.name,
                        "external_id": _res.external_id,
                    }
                )
            except Exception:
                pass
            return _res
        except requests.RequestException as e:
            _res = SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="FAILED",
                raw_response={},
                error=f"N8n webhook request failed: {str(e)}",
            )
            try:
                NotionClient().log_social_post_result(
                    {
                        "campaign_id": post.campaign_id,
                        "status": _res.status,
                        "channel": post.channel.name,
                        "external_id": _res.external_id,
                    }
                )
            except Exception:
                pass
            return _res

    def _publish_via_client(self, post: SocialPost) -> SocialPostResult:
        """Publish via local Facebook client."""
        try:
            result = self._facebook_client.publish_post(
                caption=post.caption,
                media_url=post.media_url,
                link_url=post.link_url,
                metadata=post.metadata,
            )
            _res = SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=result.get("id"),
                status="SUCCESS",
                raw_response=result,
            )
            try:
                NotionClient().log_social_post_result(
                    {
                        "campaign_id": post.campaign_id,
                        "status": _res.status,
                        "channel": post.channel.name,
                        "external_id": _res.external_id,
                    }
                )
            except Exception:
                pass
            return _res
        except Exception as e:
            _res = SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="FAILED",
                raw_response={},
                error=str(e),
            )
            try:
                NotionClient().log_social_post_result(
                    {
                        "campaign_id": post.campaign_id,
                        "status": _res.status,
                        "channel": post.channel.name,
                        "external_id": _res.external_id,
                    }
                )
            except Exception:
                pass
            return _res
