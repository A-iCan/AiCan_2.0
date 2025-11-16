"""
Base classes and models for social media agents (Facebook, Instagram, etc.).

This module provides:
- SocialChannel: Enum for different social platforms
- SocialPost: Data model for social media posts
- SocialPostResult: Result of publishing a post
- BaseSocialAgent: Base class with ADSM guardrails (dry-run, validation)

Following ADSM principles:
- Fast: Minimal overhead, direct API calls
- Safe: Dry-run mode, validation before posting
- Simple: Single responsibility, clear interfaces
- Scalable: Stateless, can be parallelized
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Any
import datetime as dt


class SocialChannel(str, Enum):
    """Supported social media channels."""
    FACEBOOK_PAGE = "facebook_page"
    INSTAGRAM_BUSINESS = "instagram_business"


@dataclass
class SocialPost:
    """
    Data model for a social media post.

    Attributes:
        campaign_id: Unique identifier for the marketing campaign
        channel: Target social media channel
        caption: Post caption/text content
        media_url: Optional URL to image/video media
        link_url: Optional URL to include in post
        scheduled_at: Optional scheduled publish time
        metadata: Additional platform-specific or tracking data
    """
    campaign_id: str
    channel: SocialChannel
    caption: str
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    scheduled_at: Optional[dt.datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SocialPostResult:
    """
    Result of a social media post publish operation.

    Attributes:
        channel: The channel where post was published
        campaign_id: Campaign identifier for tracking
        external_id: Platform-specific post ID (e.g., FB post ID, IG media ID)
        status: "SUCCESS" or "FAILED"
        raw_response: Full API response from platform
        error: Error message if status is FAILED
    """
    channel: SocialChannel
    campaign_id: str
    external_id: Optional[str]
    status: str  # "SUCCESS" | "FAILED"
    raw_response: Dict[str, Any]
    error: Optional[str] = None


class BaseSocialAgent:
    """
    Base class for social media agents (Facebook, Instagram, etc.).

    ADSM Guardrails:
    - Validates posts before publishing (no empty captions, etc.)
    - Supports dry-run mode to prevent accidental client spam
    - Provides clear success/failure feedback

    Subclasses must implement:
    - publish(post: SocialPost) -> SocialPostResult

    Usage:
        agent = FacebookAgent(dry_run=True)  # Safe testing
        result = agent.publish(post)
        assert result.status == "SUCCESS"
    """

    def __init__(self, dry_run: bool = False):
        """
        Initialize social agent.

        Args:
            dry_run: If True, simulates posting without actually calling APIs.
                    Use for testing and validation.
        """
        self.dry_run = dry_run

    def validate_post(self, post: SocialPost) -> None:
        """
        Validate post before publishing.

        Raises:
            ValueError: If post fails validation (e.g., empty caption)
        """
        if not post.caption or not post.caption.strip():
            raise ValueError("SocialPost.caption must not be empty.")

        # Additional validation can be added here:
        # - Max caption length per platform
        # - Required fields per platform
        # - Content policy checks

    def publish(self, post: SocialPost) -> SocialPostResult:
        """
        Publish a post to the social platform.

        Args:
            post: The social post to publish

        Returns:
            SocialPostResult with status and platform response

        Raises:
            NotImplementedError: Subclasses must implement this
        """
        raise NotImplementedError("Subclasses must implement publish().")
