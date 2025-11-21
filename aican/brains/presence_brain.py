"""
Presence Brain - Unified Social Media & Content Distribution Engine

Consolidates:
- FacebookAgent (aican/agents/social/facebook_agent.py)
- InstagramAgent (aican/agents/social/instagram_agent.py)
- PodcastProductionAgent (aican/agents/podcast_production_agent.py)
- Content generation utilities

Provides:
- Multi-channel posting (Facebook, Instagram, Podcast platforms)
- Brand voice consistency checking
- Spam/safety guardrails
- Content scheduling and optimization
- Engagement metrics tracking

Design Principles (F²S²):
- Fast: P95 latency ≤ 5s for content generation
- Safe: Brand safety guardrails, spam prevention, dry-run mode
- Simple: Single interface for all social channels
- Scalable: Stateless, can be parallelized

Based on: AiCan Dev Scientific Method
Reference: experiments/exp_presence_brain_h_integration.py
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum

# Import social agents
from aican.agents.social.facebook_agent import FacebookAgent
from aican.agents.social.instagram_agent import InstagramAgent
from aican.agents.podcast_production_agent import PodcastProductionAgent, ProductionConfig
from aican.agents.social.base import SocialChannel, SocialPost, SocialPostResult


class ContentType(str, Enum):
    """Content type for generation."""
    SOCIAL_POST = "social_post"
    PODCAST_EPISODE = "podcast_episode"
    BLOG_POST = "blog_post"


class SafetyLevel(str, Enum):
    """Brand safety level for content."""
    SAFE = "safe"
    REVIEW_REQUIRED = "review_required"
    UNSAFE = "unsafe"


@dataclass
class BrandVoiceConfig:
    """Configuration for brand voice consistency."""
    tone: str = "professional"
    industry: str = "AI & Technology"
    target_audience: str = "Technical professionals, CTOs, Product teams"
    prohibited_terms: List[str] = field(default_factory=list)
    required_disclaimers: List[str] = field(default_factory=list)


@dataclass
class ContentGenerationRequest:
    """Request for content generation."""
    content_type: ContentType
    topic: str
    channel: Optional[SocialChannel] = None
    campaign_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContentGenerationResult:
    """Result of content generation."""
    content: str
    content_type: ContentType
    brand_voice_score: float  # 0-1.0
    safety_level: SafetyLevel
    channel: Optional[SocialChannel] = None
    safety_issues: List[str] = field(default_factory=list)
    generation_time_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MultiChannelPostRequest:
    """Request for multi-channel posting."""
    content: str
    channels: List[SocialChannel]
    campaign_id: str
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MultiChannelPostResult:
    """Result of multi-channel posting."""
    campaign_id: str
    results: List[SocialPostResult]
    total_channels: int
    successful_channels: int
    failed_channels: int
    total_time_ms: float = 0.0


@dataclass
class PresenceBrainMetrics:
    """Metrics for Presence Brain operations."""
    engagement_rate: float = 0.0  # (likes + comments + shares) / impressions
    lead_capture_rate: float = 0.0  # leads captured / total interactions
    brand_voice_consistency_score: float = 0.0  # average similarity to brand voice
    spam_report_rate: float = 0.0  # spam reports / total posts
    brand_incident_rate: float = 0.0  # brand safety violations / total posts
    content_generation_latency_ms: float = 0.0  # P95 generation time
    total_posts: int = 0
    successful_posts: int = 0
    failed_posts: int = 0


class PresenceBrain:
    """
    Unified social media and content distribution brain.

    Consolidates multiple social agents into a single interface with:
    - Multi-channel posting
    - Brand voice consistency
    - Safety guardrails
    - Engagement tracking

    Usage:
        # Initialize brain
        brain = PresenceBrain(dry_run=True)

        # Generate content
        content_request = ContentGenerationRequest(
            content_type=ContentType.SOCIAL_POST,
            topic="AI in Healthcare",
            channel=SocialChannel.FACEBOOK_PAGE
        )
        content_result = brain.generate_content(content_request)

        # Post to multiple channels
        post_request = MultiChannelPostRequest(
            content=content_result.content,
            channels=[SocialChannel.FACEBOOK_PAGE, SocialChannel.INSTAGRAM_BUSINESS],
            campaign_id="campaign_123"
        )
        post_result = brain.post_multi_channel(post_request)

        # Get metrics
        metrics = brain.get_metrics()
    """

    def __init__(
        self,
        dry_run: bool = False,
        brand_voice_config: Optional[BrandVoiceConfig] = None,
        facebook_agent: Optional[FacebookAgent] = None,
        instagram_agent: Optional[InstagramAgent] = None,
        podcast_agent: Optional[PodcastProductionAgent] = None,
    ):
        """
        Initialize Presence Brain.

        Args:
            dry_run: If True, simulates posting without calling APIs
            brand_voice_config: Brand voice configuration
            facebook_agent: Optional custom Facebook agent
            instagram_agent: Optional custom Instagram agent
            podcast_agent: Optional custom Podcast agent
        """
        self.dry_run = dry_run
        self.brand_voice_config = brand_voice_config or BrandVoiceConfig()

        # Initialize social agents
        self._facebook_agent = facebook_agent or FacebookAgent(dry_run=dry_run)
        self._instagram_agent = instagram_agent or InstagramAgent(dry_run=dry_run)
        self._podcast_agent = podcast_agent or PodcastProductionAgent()

        # Metrics tracking
        self._metrics = PresenceBrainMetrics()
        self._generation_times: List[float] = []

    def generate_content(self, request: ContentGenerationRequest) -> ContentGenerationResult:
        """
        Generate content with brand voice consistency and safety checks.

        Args:
            request: Content generation request

        Returns:
            Content generation result with safety scoring
        """
        start_time = time.time()

        # Generate content based on type
        if request.content_type == ContentType.SOCIAL_POST:
            content = self._generate_social_post(request.topic, request.channel)
        elif request.content_type == ContentType.PODCAST_EPISODE:
            content = self._generate_podcast_content(request.topic, request.metadata)
        else:
            content = self._generate_generic_content(request.topic)

        # Check brand voice consistency
        brand_voice_score = self._check_brand_voice(content)

        # Check safety
        safety_level, safety_issues = self._check_safety(content)

        generation_time_ms = (time.time() - start_time) * 1000
        self._generation_times.append(generation_time_ms)

        return ContentGenerationResult(
            content=content,
            content_type=request.content_type,
            channel=request.channel,
            brand_voice_score=brand_voice_score,
            safety_level=safety_level,
            safety_issues=safety_issues,
            generation_time_ms=generation_time_ms,
            metadata=request.metadata,
        )

    def post_multi_channel(self, request: MultiChannelPostRequest) -> MultiChannelPostResult:
        """
        Post content to multiple social channels.

        Args:
            request: Multi-channel post request

        Returns:
            Results from all channels
        """
        start_time = time.time()
        results: List[SocialPostResult] = []

        for channel in request.channels:
            # Create social post
            post = SocialPost(
                campaign_id=request.campaign_id,
                channel=channel,
                caption=request.content,
                media_url=request.media_url,
                link_url=request.link_url,
                metadata=request.metadata,
            )

            # Publish to channel
            try:
                if channel == SocialChannel.FACEBOOK_PAGE:
                    result = self._facebook_agent.publish(post)
                elif channel == SocialChannel.INSTAGRAM_BUSINESS:
                    result = self._instagram_agent.publish(post)
                else:
                    result = SocialPostResult(
                        channel=channel,
                        campaign_id=request.campaign_id,
                        external_id=None,
                        status="FAILED",
                        raw_response={},
                        error=f"Unsupported channel: {channel}",
                    )
                results.append(result)

                # Update metrics
                self._metrics.total_posts += 1
                if result.status == "SUCCESS":
                    self._metrics.successful_posts += 1
                else:
                    self._metrics.failed_posts += 1

            except Exception as e:
                result = SocialPostResult(
                    channel=channel,
                    campaign_id=request.campaign_id,
                    external_id=None,
                    status="FAILED",
                    raw_response={},
                    error=str(e),
                )
                results.append(result)
                self._metrics.total_posts += 1
                self._metrics.failed_posts += 1

        total_time_ms = (time.time() - start_time) * 1000
        successful = sum(1 for r in results if r.status == "SUCCESS")
        failed = len(results) - successful

        return MultiChannelPostResult(
            campaign_id=request.campaign_id,
            results=results,
            total_channels=len(request.channels),
            successful_channels=successful,
            failed_channels=failed,
            total_time_ms=total_time_ms,
        )

    def get_metrics(self) -> PresenceBrainMetrics:
        """
        Get current metrics for Presence Brain operations.

        Returns:
            Current metrics
        """
        # Calculate P95 latency
        if self._generation_times:
            sorted_times = sorted(self._generation_times)
            p95_index = int(len(sorted_times) * 0.95)
            self._metrics.content_generation_latency_ms = sorted_times[p95_index]

        return self._metrics

    def _generate_social_post(self, topic: str, channel: Optional[SocialChannel]) -> str:
        """Generate social post content."""
        # Basic content generation (can be enhanced with LLM)
        channel_str = f" for {channel.value}" if channel else ""
        return (
            f"🚀 Exciting developments in {topic}!\n\n"
            f"We're seeing transformative impact across the industry{channel_str}. "
            f"Join us as we explore the latest innovations.\n\n"
            f"#AI #Technology #Innovation"
        )

    def _generate_podcast_content(self, topic: str, metadata: Dict[str, Any]) -> str:
        """Generate podcast episode content."""
        return (
            f"Welcome to AI Daily - today we explore {topic}. "
            f"We'll cover clinical workflows, policy updates, and patient outcomes."
        )

    def _generate_generic_content(self, topic: str) -> str:
        """Generate generic content."""
        return f"Exploring {topic}: Key insights and industry impact."

    def _check_brand_voice(self, content: str) -> float:
        """
        Check brand voice consistency.

        Returns:
            Brand voice score (0-1.0)
        """
        score = 0.8  # Base score

        # Check for prohibited terms
        content_lower = content.lower()
        for term in self.brand_voice_config.prohibited_terms:
            if term.lower() in content_lower:
                score -= 0.2

        # Check tone alignment (simple heuristic)
        if self.brand_voice_config.tone == "professional":
            # Professional tone should avoid excessive emojis
            emoji_count = sum(1 for char in content if ord(char) > 127000)
            if emoji_count > 3:
                score -= 0.1

        # Check length (professional content should be substantial)
        if len(content) < 50:
            score -= 0.1
        elif len(content) > 100:
            score += 0.1

        return max(0.0, min(1.0, score))

    def _check_safety(self, content: str) -> tuple[SafetyLevel, List[str]]:
        """
        Check content safety.

        Returns:
            Safety level and list of issues
        """
        issues: List[str] = []

        # Check for spam indicators
        if content.count('!') > 5:
            issues.append("Excessive exclamation marks (spam indicator)")

        # Check for prohibited terms
        content_lower = content.lower()
        for term in self.brand_voice_config.prohibited_terms:
            if term.lower() in content_lower:
                issues.append(f"Prohibited term found: {term}")

        # Check for required disclaimers (if applicable)
        for disclaimer in self.brand_voice_config.required_disclaimers:
            if disclaimer.lower() not in content_lower:
                issues.append(f"Missing required disclaimer: {disclaimer}")

        # Determine safety level
        if len(issues) == 0:
            return SafetyLevel.SAFE, issues
        elif len(issues) <= 2:
            return SafetyLevel.REVIEW_REQUIRED, issues
        else:
            return SafetyLevel.UNSAFE, issues

    def update_engagement_metrics(
        self,
        impressions: int,
        likes: int,
        comments: int,
        shares: int,
        leads_captured: int,
        total_interactions: int,
    ) -> None:
        """
        Update engagement metrics from platform analytics.

        Args:
            impressions: Total impressions
            likes: Total likes
            comments: Total comments
            shares: Total shares
            leads_captured: Total leads captured
            total_interactions: Total user interactions
        """
        if impressions > 0:
            self._metrics.engagement_rate = (likes + comments + shares) / impressions

        if total_interactions > 0:
            self._metrics.lead_capture_rate = leads_captured / total_interactions

    def report_spam_incident(self) -> None:
        """Report a spam incident."""
        if self._metrics.total_posts > 0:
            spam_reports = int(self._metrics.spam_report_rate * self._metrics.total_posts) + 1
            self._metrics.spam_report_rate = spam_reports / self._metrics.total_posts

    def report_brand_incident(self) -> None:
        """Report a brand safety incident."""
        if self._metrics.total_posts > 0:
            incidents = int(self._metrics.brand_incident_rate * self._metrics.total_posts) + 1
            self._metrics.brand_incident_rate = incidents / self._metrics.total_posts
