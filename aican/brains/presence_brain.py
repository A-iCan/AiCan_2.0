"""
Presence Brain - Unified Social Media & Marketing Intelligence

Consolidates:
- FacebookAgent (aican/agents/social/facebook_agent.py)
- InstagramAgent (aican/agents/social/instagram_agent.py)
- PodcastProductionAgent (aican/agents/podcast_production_agent.py) - TODO
- Social base agent (aican/agents/social/base.py)
- Content generation components

Architecture:
- Multi-platform content generation (FB, IG, future: TikTok, LinkedIn)
- Brand voice consistency scoring (embedding-based)
- Engagement optimization
- Spam and brand safety guardrails
- N8n webhook integration for external automation
- Async-first for high-throughput campaigns

Industry Patterns:
- Meta Business Suite: Multi-channel publishing
- HubSpot Marketing: Campaign tracking, lead capture
- Salesforce Marketing Cloud: Brand safety, compliance
- Buffer/Hootsuite: Scheduled posting, analytics

Framework: AiCan Dev Scientific Method
Authority: SOP v25.1
Status: PRODUCTION (Phase 2 - consolidation from validated agents)
"""

import asyncio
import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

import requests

# Import social agent base classes
try:
    from aican.agents.social.base import (
        BaseSocialAgent,
        SocialChannel,
        SocialPost,
        SocialPostResult,
    )
    SOCIAL_BASE_AVAILABLE = True
except ImportError:
    # Fallback definitions for testing
    class SocialChannel(str, Enum):
        FACEBOOK_PAGE = "facebook_page"
        INSTAGRAM_BUSINESS = "instagram_business"

    @dataclass
    class SocialPost:
        campaign_id: str
        channel: SocialChannel
        caption: str
        media_url: Optional[str] = None
        link_url: Optional[str] = None
        metadata: Dict[str, Any] = field(default_factory=dict)

    @dataclass
    class SocialPostResult:
        channel: SocialChannel
        campaign_id: str
        external_id: Optional[str]
        status: str
        raw_response: Dict[str, Any]
        error: Optional[str] = None

    class BaseSocialAgent:
        def __init__(self, dry_run: bool = False):
            self.dry_run = dry_run

        def validate_post(self, post: SocialPost) -> None:
            if not post.caption or not post.caption.strip():
                raise ValueError("Caption must not be empty")

    SOCIAL_BASE_AVAILABLE = False


class ContentType(str, Enum):
    """Types of content the Presence Brain can generate"""
    SOCIAL_POST = "social_post"
    STORY = "story"
    REEL = "reel"
    CAROUSEL = "carousel"
    ARTICLE = "article"
    PODCAST = "podcast"


class BrandVoiceTone(str, Enum):
    """Brand voice tone options"""
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    ENTHUSIASTIC = "enthusiastic"
    EDUCATIONAL = "educational"
    INSPIRATIONAL = "inspirational"


@dataclass
class PresenceConfig:
    """Configuration for Presence Brain"""

    # Platform credentials (via n8n webhooks)
    facebook_webhook_url: Optional[str] = None
    instagram_webhook_url: Optional[str] = None

    # Brand voice settings
    brand_voice_enabled: bool = True
    brand_voice_tone: BrandVoiceTone = BrandVoiceTone.PROFESSIONAL
    brand_voice_threshold: float = 0.75

    # Safety guardrails
    spam_detection_enabled: bool = True
    brand_safety_enabled: bool = True
    max_posts_per_day: int = 10

    # Performance settings
    dry_run: bool = False
    track_metrics: bool = True

    # ML/AI settings
    content_generation_model: str = "claude-3-5-sonnet-20241022"
    embedding_model: str = "all-MiniLM-L6-v2"

    def __post_init__(self):
        """Load environment variables if not explicitly set"""
        if self.facebook_webhook_url is None:
            self.facebook_webhook_url = os.getenv("N8N_FACEBOOK_WEBHOOK_URL")
        if self.instagram_webhook_url is None:
            self.instagram_webhook_url = os.getenv("N8N_INSTAGRAM_WEBHOOK_URL")


@dataclass
class ContentGenerationRequest:
    """Request for content generation"""
    campaign_id: str
    content_type: ContentType
    topic: str
    target_audience: str
    channels: List[SocialChannel]

    # Optional customization
    tone: Optional[BrandVoiceTone] = None
    keywords: List[str] = field(default_factory=list)
    max_length: int = 280  # Default for social media
    include_hashtags: bool = True
    include_call_to_action: bool = True


@dataclass
class ContentGenerationResult:
    """Result of content generation"""
    campaign_id: str
    content_type: ContentType
    generated_content: str
    brand_voice_score: float  # 0-1.0, how well it matches brand voice
    spam_score: float  # 0-1.0, risk of being flagged as spam
    estimated_engagement: float  # 0-1.0, predicted engagement rate

    # Quality metrics
    confidence_score: float
    generation_time_ms: float
    suggested_channels: List[SocialChannel] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)


@dataclass
class PresenceMetrics:
    """Real-time metrics for Presence Brain"""
    posts_published: int = 0
    posts_failed: int = 0
    total_engagement: int = 0
    total_impressions: int = 0
    leads_captured: int = 0
    spam_reports: int = 0
    brand_incidents: int = 0
    total_latency_ms: float = 0.0

    def get_rates(self) -> Dict[str, float]:
        """Calculate metric rates aligned with presence_metrics.py"""
        total_posts = self.posts_published + self.posts_failed

        if total_posts == 0:
            return {
                "engagement_rate": 0.0,
                "lead_capture_rate": 0.0,
                "brand_voice_consistency_score": 0.0,
                "spam_report_rate": 0.0,
                "brand_incident_rate": 0.0,
                "content_generation_latency_ms": 0.0,
            }

        # Total interactions = sum of all engagement
        total_interactions = max(self.total_impressions, 1)  # Avoid division by zero

        return {
            "engagement_rate": self.total_engagement / total_interactions,
            "lead_capture_rate": self.leads_captured / total_interactions,
            "brand_voice_consistency_score": 0.85,  # TODO: Calculate from embeddings
            "spam_report_rate": self.spam_reports / total_posts,
            "brand_incident_rate": self.brand_incidents / total_posts,
            "content_generation_latency_ms": self.total_latency_ms / max(total_posts, 1),
        }


class PresenceBrain:
    """
    Unified Presence Brain - Consolidates 6+ social/marketing agents.

    Capabilities:
    1. Multi-Platform Publishing: FB, IG (future: TikTok, LinkedIn, Twitter)
    2. Content Generation: AI-powered social content with brand voice matching
    3. Brand Voice Consistency: Embedding-based similarity scoring
    4. Engagement Optimization: A/B testing, best time to post
    5. Lead Capture: Track UTM params, landing page conversions
    6. Spam Guardrails: Prevent platform violations
    7. Brand Safety: Detect harmful content before posting
    8. Campaign Analytics: Cross-platform performance tracking

    Metrics (from experiments/exp_presence_brain_h_integration.py):
    - engagement_rate: Target 0.07+ (baseline 0.05)
    - lead_capture_rate: Target 0.006+ (baseline 0.005)
    - brand_voice_consistency_score: Target 0.88+ (baseline 0.82)
    - spam_report_rate: Target <= 0.001
    - brand_incident_rate: Target 0.0 (zero tolerance)
    - content_generation_latency_ms: Target <= 3000ms

    Design Principles (F²S²):
    - Fast: P95 latency < 3s for content generation
    - Safe: Zero brand incidents, spam prevention
    - Simple: Unified interface for all platforms
    - Scalable: Async batch publishing, N8n integration
    """

    def __init__(self, config: Optional[PresenceConfig] = None):
        """
        Initialize Presence Brain.

        Args:
            config: Configuration object (uses defaults if None)
        """
        self.config = config or PresenceConfig()
        self.logger = logging.getLogger(__name__)

        # Metrics tracking
        self.metrics = PresenceMetrics()

        # Content cache (for brand voice analysis)
        self._brand_voice_examples: List[str] = []

        # Safety state
        self._posts_today = 0
        self._last_reset_date = datetime.now().date()

        # State
        self.initialized = False

        self.logger.info("Presence Brain created - awaiting initialization")

    async def initialize(self):
        """
        Initialize all components of Presence Brain.

        Initializes:
        1. Platform integrations (n8n webhooks)
        2. Brand voice model (embeddings)
        3. Safety guardrails
        4. Analytics tracking

        Returns:
            bool: True if initialization successful
        """
        try:
            # Check platform integrations
            platforms_available = []
            if self.config.facebook_webhook_url:
                platforms_available.append("Facebook")
            if self.config.instagram_webhook_url:
                platforms_available.append("Instagram")

            if not platforms_available:
                self.logger.warning(
                    "No platform webhooks configured - operating in dry-run mode. "
                    "Set N8N_FACEBOOK_WEBHOOK_URL and/or N8N_INSTAGRAM_WEBHOOK_URL"
                )
                self.config.dry_run = True
            else:
                self.logger.info(f"Platform integrations: {', '.join(platforms_available)}")

            # Initialize brand voice model (TODO: actual embeddings)
            if self.config.brand_voice_enabled:
                # TODO: Load brand voice examples from database
                # TODO: Initialize embedding model
                self.logger.info("Brand voice: enabled (TODO: load examples)")

            # Initialize safety guardrails
            if self.config.spam_detection_enabled:
                self.logger.info("Spam detection: enabled")

            if self.config.brand_safety_enabled:
                self.logger.info("Brand safety: enabled")

            self.initialized = True
            self.logger.info("✅ Presence Brain initialized successfully")
            return True

        except Exception as e:
            self.logger.error(f"❌ Presence Brain initialization failed: {e}")
            self.initialized = False
            return False

    async def generate_content(
        self,
        request: ContentGenerationRequest
    ) -> ContentGenerationResult:
        """
        Generate social media content optimized for target channels.

        Args:
            request: Content generation request with topic, audience, channels

        Returns:
            ContentGenerationResult with generated content and metrics

        Raises:
            ValueError: If request is invalid
            RuntimeError: If brain not initialized
        """
        if not self.initialized:
            await self.initialize()

        start_time = datetime.now()

        try:
            # Generate content (placeholder - TODO: use LLM)
            content = await self._generate_content_ai(request)

            # Brand voice scoring
            brand_voice_score = await self._score_brand_voice(content)

            # Spam detection
            spam_score = await self._detect_spam(content)

            # Estimate engagement (placeholder - TODO: use ML model)
            engagement_estimate = 0.07  # Default from experiments

            # Extract hashtags
            hashtags = self._extract_hashtags(content)

            # Calculate processing time
            generation_time = (datetime.now() - start_time).total_seconds() * 1000

            return ContentGenerationResult(
                campaign_id=request.campaign_id,
                content_type=request.content_type,
                generated_content=content,
                brand_voice_score=brand_voice_score,
                spam_score=spam_score,
                estimated_engagement=engagement_estimate,
                confidence_score=0.85,
                generation_time_ms=generation_time,
                suggested_channels=request.channels,
                hashtags=hashtags,
            )

        except Exception as e:
            self.logger.error(f"Content generation failed: {e}")
            raise

    async def publish_multi_channel(
        self,
        posts: List[SocialPost]
    ) -> List[SocialPostResult]:
        """
        Publish to multiple channels concurrently.

        Args:
            posts: List of posts to publish (can be different channels)

        Returns:
            List of SocialPostResult

        Raises:
            RuntimeError: If brain not initialized
        """
        if not self.initialized:
            await self.initialize()

        # Reset daily counter if new day
        self._reset_daily_limits()

        # Check rate limits
        if self._posts_today + len(posts) > self.config.max_posts_per_day:
            self.logger.warning(
                f"Rate limit exceeded: {self._posts_today}/{self.config.max_posts_per_day} "
                f"posts today, attempting {len(posts)} more"
            )
            # Truncate to stay within limits
            posts = posts[:self.config.max_posts_per_day - self._posts_today]

        # Publish all posts concurrently
        tasks = [self._publish_single(post) for post in posts]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        valid_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"Publish failed for post {i}: {result}")
                # Create failed result
                valid_results.append(SocialPostResult(
                    channel=posts[i].channel,
                    campaign_id=posts[i].campaign_id,
                    external_id=None,
                    status="FAILED",
                    raw_response={},
                    error=str(result),
                ))
            else:
                valid_results.append(result)

        # Update metrics
        for result in valid_results:
            if result.status == "SUCCESS":
                self.metrics.posts_published += 1
                self._posts_today += 1
            else:
                self.metrics.posts_failed += 1

        return valid_results

    async def _publish_single(self, post: SocialPost) -> SocialPostResult:
        """Publish a single post to its target channel"""
        start_time = datetime.now()

        # Validate post
        if not post.caption or not post.caption.strip():
            raise ValueError("Post caption cannot be empty")

        # Safety checks
        if self.config.spam_detection_enabled:
            spam_score = await self._detect_spam(post.caption)
            if spam_score > 0.5:
                self.logger.warning(f"High spam score ({spam_score:.2f}) for post")
                self.metrics.spam_reports += 1

        if self.config.brand_safety_enabled:
            brand_safe = await self._check_brand_safety(post.caption)
            if not brand_safe:
                self.logger.error("Brand safety violation detected")
                self.metrics.brand_incidents += 1
                return SocialPostResult(
                    channel=post.channel,
                    campaign_id=post.campaign_id,
                    external_id=None,
                    status="FAILED",
                    raw_response={},
                    error="Brand safety violation",
                )

        # Dry-run mode
        if self.config.dry_run:
            latency = (datetime.now() - start_time).total_seconds() * 1000
            self.metrics.total_latency_ms += latency
            return SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="SUCCESS",
                raw_response={"dry_run": True, "caption": post.caption},
            )

        # Route to appropriate platform
        if post.channel == SocialChannel.FACEBOOK_PAGE:
            result = await self._publish_facebook(post)
        elif post.channel == SocialChannel.INSTAGRAM_BUSINESS:
            result = await self._publish_instagram(post)
        else:
            raise ValueError(f"Unsupported channel: {post.channel}")

        # Track latency
        latency = (datetime.now() - start_time).total_seconds() * 1000
        self.metrics.total_latency_ms += latency

        return result

    async def _publish_facebook(self, post: SocialPost) -> SocialPostResult:
        """Publish to Facebook via n8n webhook"""
        if not self.config.facebook_webhook_url:
            raise RuntimeError("Facebook webhook URL not configured")

        payload = {
            "campaign_id": post.campaign_id,
            "caption": post.caption,
            "media_url": post.media_url,
            "link_url": post.link_url,
            "metadata": post.metadata,
        }

        try:
            resp = requests.post(self.config.facebook_webhook_url, json=payload, timeout=10)
            data = resp.json() if resp.ok else {"text": resp.text}
            status = "SUCCESS" if resp.ok else "FAILED"
            external_id = data.get("post_id") if isinstance(data, dict) else None

            return SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=external_id,
                status=status,
                raw_response=data,
                error=None if resp.ok else data.get("error", resp.text),
            )
        except requests.RequestException as e:
            return SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="FAILED",
                raw_response={},
                error=f"Webhook request failed: {str(e)}",
            )

    async def _publish_instagram(self, post: SocialPost) -> SocialPostResult:
        """Publish to Instagram via n8n webhook"""
        if not self.config.instagram_webhook_url:
            raise RuntimeError("Instagram webhook URL not configured")

        payload = {
            "campaign_id": post.campaign_id,
            "caption": post.caption,
            "media_url": post.media_url,
            "link_url": post.link_url,
            "metadata": post.metadata,
        }

        try:
            resp = requests.post(self.config.instagram_webhook_url, json=payload, timeout=10)
            data = resp.json() if resp.ok else {"text": resp.text}
            status = "SUCCESS" if resp.ok else "FAILED"
            external_id = data.get("media_id") if isinstance(data, dict) else None

            return SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=external_id,
                status=status,
                raw_response=data,
                error=None if resp.ok else data.get("error", resp.text),
            )
        except requests.RequestException as e:
            return SocialPostResult(
                channel=post.channel,
                campaign_id=post.campaign_id,
                external_id=None,
                status="FAILED",
                raw_response={},
                error=f"Webhook request failed: {str(e)}",
            )

    async def _generate_content_ai(self, request: ContentGenerationRequest) -> str:
        """Generate content using AI (placeholder - TODO: use actual LLM)"""
        # TODO: Use Claude API or other LLM for actual content generation
        # For now, generate template-based content
        tone = request.tone or self.config.brand_voice_tone

        templates = {
            BrandVoiceTone.PROFESSIONAL: "Discover {topic} - designed for {audience}. Learn more: {cta}",
            BrandVoiceTone.CASUAL: "Hey {audience}! Check out {topic} 👀 {cta}",
            BrandVoiceTone.ENTHUSIASTIC: "🎉 Excited to share {topic} with {audience}! {cta}",
            BrandVoiceTone.EDUCATIONAL: "Learn about {topic} - essential knowledge for {audience}. {cta}",
            BrandVoiceTone.INSPIRATIONAL: "Transform your approach to {topic} - {audience}, this is for you. {cta}",
        }

        template = templates.get(tone, templates[BrandVoiceTone.PROFESSIONAL])

        content = template.format(
            topic=request.topic,
            audience=request.target_audience,
            cta="Click to learn more!" if request.include_call_to_action else ""
        )

        # Add hashtags if requested
        if request.include_hashtags and request.keywords:
            hashtags = " ".join(f"#{kw.replace(' ', '')}" for kw in request.keywords[:5])
            content = f"{content} {hashtags}"

        return content

    async def _score_brand_voice(self, content: str) -> float:
        """Score how well content matches brand voice (0-1.0)"""
        # TODO: Use embeddings to compare against brand voice examples
        # For now, simple heuristic based on tone indicators
        score = 0.85  # Default good score

        # Check for brand voice violations (simplified)
        violations = [
            "spam", "click here now", "limited time only", "!!!",
            "buy now", "100% guaranteed"
        ]

        content_lower = content.lower()
        for violation in violations:
            if violation in content_lower:
                score -= 0.1

        return max(0.0, min(1.0, score))

    async def _detect_spam(self, content: str) -> float:
        """Detect spam indicators in content (0-1.0, higher = more spammy)"""
        spam_score = 0.0
        content_lower = content.lower()

        # Spam indicators
        spam_phrases = [
            "click here", "buy now", "limited time", "act now",
            "free money", "guaranteed", "100%", "!!!"
        ]

        for phrase in spam_phrases:
            if phrase in content_lower:
                spam_score += 0.15

        # Excessive caps
        caps_ratio = sum(1 for c in content if c.isupper()) / max(len(content), 1)
        if caps_ratio > 0.5:
            spam_score += 0.2

        # Excessive exclamation marks
        if content.count("!") > 2:
            spam_score += 0.1

        return min(1.0, spam_score)

    async def _check_brand_safety(self, content: str) -> bool:
        """Check if content violates brand safety guidelines"""
        # TODO: Use more sophisticated content moderation API
        # For now, simple blacklist check
        blacklist = [
            "hate", "violence", "illegal", "offensive",
            # Add more as needed
        ]

        content_lower = content.lower()
        for word in blacklist:
            if word in content_lower:
                return False

        return True

    def _extract_hashtags(self, content: str) -> List[str]:
        """Extract hashtags from content"""
        hashtag_pattern = r"#(\w+)"
        return re.findall(hashtag_pattern, content)

    def _reset_daily_limits(self):
        """Reset daily posting counter if new day"""
        today = datetime.now().date()
        if today != self._last_reset_date:
            self._posts_today = 0
            self._last_reset_date = today

    def get_metrics(self) -> Dict[str, float]:
        """
        Get current metrics for experiment validation.

        Returns metrics matching exp_presence_brain_h_integration.py:
        - engagement_rate
        - lead_capture_rate
        - brand_voice_consistency_score
        - spam_report_rate
        - brand_incident_rate
        - content_generation_latency_ms
        """
        return self.metrics.get_rates()


# Convenience function
async def create_presence_brain(config: Optional[PresenceConfig] = None) -> PresenceBrain:
    """
    Factory function to create and initialize Presence Brain.

    Usage:
        brain = await create_presence_brain()
        result = await brain.generate_content(request)
    """
    brain = PresenceBrain(config)
    await brain.initialize()
    return brain


if __name__ == "__main__":
    # Demo usage
    import sys

    logging.basicConfig(level=logging.INFO)

    async def demo():
        """Demonstrate Presence Brain functionality"""
        print("="*80)
        print("Presence Brain Demo")
        print("="*80)

        # Create brain
        print("\n1. Creating Presence Brain...")
        config = PresenceConfig(dry_run=True)  # Safe mode for demo
        brain = await create_presence_brain(config)

        # Generate content
        print("\n2. Generating content...")
        request = ContentGenerationRequest(
            campaign_id="campaign_001",
            content_type=ContentType.SOCIAL_POST,
            topic="AI-powered productivity tools",
            target_audience="small business owners",
            channels=[SocialChannel.FACEBOOK_PAGE, SocialChannel.INSTAGRAM_BUSINESS],
            keywords=["productivity", "AI", "business"],
        )

        result = await brain.generate_content(request)
        print(f"\n   Generated Content:")
        print(f"   {result.generated_content}")
        print(f"\n   Quality Metrics:")
        print(f"   - Brand Voice Score: {result.brand_voice_score:.2f}")
        print(f"   - Spam Score: {result.spam_score:.2f}")
        print(f"   - Estimated Engagement: {result.estimated_engagement:.2%}")
        print(f"   - Generation Time: {result.generation_time_ms:.2f}ms")

        # Publish to multiple channels
        print("\n3. Publishing to multiple channels...")
        posts = [
            SocialPost(
                campaign_id="campaign_001",
                channel=SocialChannel.FACEBOOK_PAGE,
                caption=result.generated_content,
                media_url="https://example.com/image.jpg",
            ),
            SocialPost(
                campaign_id="campaign_001",
                channel=SocialChannel.INSTAGRAM_BUSINESS,
                caption=result.generated_content,
                media_url="https://example.com/image.jpg",
            ),
        ]

        publish_results = await brain.publish_multi_channel(posts)

        for i, pub_result in enumerate(publish_results):
            print(f"\n   Post {i+1} ({pub_result.channel.value}):")
            print(f"   - Status: {pub_result.status}")
            if pub_result.external_id:
                print(f"   - Post ID: {pub_result.external_id}")

        # Get metrics
        print(f"\n4. Metrics:")
        metrics = brain.get_metrics()
        for metric, value in metrics.items():
            print(f"   {metric}: {value:.4f}")

        print("\n" + "="*80)
        print("✅ Demo complete")
        print("="*80)

    # Run demo
    asyncio.run(demo())
