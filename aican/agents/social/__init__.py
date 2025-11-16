"""
Social media agents for AiCan.

This package provides agents for posting to various social platforms:
- Facebook Pages
- Instagram Business accounts
- (Future: TikTok, LinkedIn, Twitter/X, etc.)

Quick start:
    from aican.agents.social import FacebookAgent, InstagramAgent, SocialPost, SocialChannel

    # Create a post
    post = SocialPost(
        campaign_id="campaign-123",
        channel=SocialChannel.FACEBOOK_PAGE,
        caption="Check out our new product!",
        link_url="https://example.com/product"
    )

    # Publish (dry-run mode for safety)
    agent = FacebookAgent(dry_run=True)
    result = agent.publish(post)
    print(result.status)  # "SUCCESS" or "FAILED"

Integration with AiCan ecosystem:
- Use TuAgent/MasterOrchestratorTu to orchestrate multi-channel campaigns
- Log results to Notion via NotionIntegrationAgent
- Track metrics in Scientific Notebook for TAA analysis
- Configure N8n webhooks for production posting
"""

from .base import (
    SocialChannel,
    SocialPost,
    SocialPostResult,
    BaseSocialAgent,
)
from .facebook_agent import FacebookAgent
from .instagram_agent import InstagramAgent

__all__ = [
    # Base models
    "SocialChannel",
    "SocialPost",
    "SocialPostResult",
    "BaseSocialAgent",
    # Agent implementations
    "FacebookAgent",
    "InstagramAgent",
]
