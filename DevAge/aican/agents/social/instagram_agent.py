"""
Instagram posting agent for business accounts.

Supports two modes:
1. N8n bridge mode (preferred): Posts via N8N_INSTAGRAM_WEBHOOK_URL
2. Direct client mode (fallback): Uses a local instagram_client instance

Instagram Business/Creator accounts can post via the Instagram Graph API.
This agent delegates the complex multi-step process (create media container,
publish container) to either n8n or a local client.

Environment variables:
- N8N_INSTAGRAM_WEBHOOK_URL: Webhook endpoint for Instagram posting via n8n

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


class InstagramAgent(BaseSocialAgent):
    """
    Instagram posting agent (business accounts via IG Graph).

    Prefers bridging via n8n. If N8N_INSTAGRAM_WEBHOOK_URL is not set,
    optionally falls back to a local `instagram_client`.

    Usage with n8n:
        os.environ["N8N_INSTAGRAM_WEBHOOK_URL"] = "https://n8n.example.com/webhook/ig-post"
        agent = InstagramAgent(dry_run=False)
        result = agent.publish(post)

    Usage with local client:
        from integrations.instagram_client import InstagramClient
        client = InstagramClient(access_token="...")
        agent = InstagramAgent(dry_run=False, instagram_client=client)
        result = agent.publish(post)

    Dry-run mode (safe testing):
        agent = InstagramAgent(dry_run=True)
        result = agent.publish(post)  # No actual API call
    """

    def __init__(self, dry_run: bool = False, instagram_client: Optional[Any] = None):
        """
        Initialize Instagram agent.

        Args:
            dry_run: If True, simulates posting without calling APIs
            instagram_client: Optional direct Instagram Graph API client
        """
        super().__init__(dry_run=dry_run)
        self._webhook_url = os.getenv("N8N_INSTAGRAM_WEBHOOK_URL")
        self._instagram_client = instagram_client

    def publish(self, post: SocialPost) -> SocialPostResult:
        """
        Publish a post to Instagram Business account.

        Args:
            post: Social post with channel=INSTAGRAM_BUSINESS

        Returns:
            SocialPostResult with platform response

        Raises:
            ValueError: If post.channel is not INSTAGRAM_BUSINESS
            RuntimeError: If agent is misconfigured (no webhook URL or client)
        """
        # Validate channel routing
        if post.channel != SocialChannel.INSTAGRAM_BUSINESS:
            raise ValueError(
                f"InstagramAgent can only handle INSTAGRAM_BUSINESS, got {post.channel}."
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
        if self._instagram_client:
            return self._publish_via_client(post)

        # Configuration error
        raise RuntimeError(
            "InstagramAgent misconfigured: set N8N_INSTAGRAM_WEBHOOK_URL or provide an instagram_client."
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
            external_id = data.get("media_id") if isinstance(data, dict) else None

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
        """Publish via local Instagram client."""
        try:
            result = self._instagram_client.publish_post(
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
