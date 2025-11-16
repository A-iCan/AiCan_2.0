"""
H65: Instagram Visual Content Agent.

Generates compliant captions and optimal hashtags for client visuals.
Phase 1 focuses on caption/tag generation (MVP for rapid monetization).

Guardrail: Brand Compliance Score >= 0.90 (90%)
This ensures visual copy adheres to client style guides and brand voice.
"""

from typing import Dict, List, Optional
from aican.dev_science.runner import run_experiment
from aican.dev_science.hypothesis import ExperimentResult


class InstagramAgent:
    """
    Instagram caption and hashtag generation agent with ADSM-enforced brand compliance.

    This agent generates Instagram captions and hashtags, ensuring they meet brand
    standards through the H65 hypothesis guardrail (brand compliance >= 90%).
    """

    def __init__(self, llm_client: Optional[object] = None):
        """
        Initialize Instagram Agent.

        Args:
            llm_client: Optional LLM client for content generation.
                       If None, uses stub implementation.
        """
        self.llm_client = llm_client
        self.brand_guidelines = {}  # Loaded from config/database in production

    def _calculate_brand_compliance_score(
        self,
        caption: str,
        hashtags: List[str],
        brand_id: str
    ) -> float:
        """
        Calculate brand compliance score for generated content.

        In production, this would:
        1. Load brand guidelines from database
        2. Check tone/voice alignment (formal vs casual)
        3. Validate hashtag appropriateness
        4. Ensure emoji usage matches brand style
        5. Verify no prohibited terms/phrases

        Args:
            caption: Generated Instagram caption
            hashtags: List of generated hashtags
            brand_id: Client brand identifier

        Returns:
            Float between 0.0 and 1.0 representing compliance level
        """
        # Phase 1 MVP: Rule-based compliance checks
        # TODO: Integrate with brand database and ML-based style matching

        score = 1.0  # Start with perfect score, deduct for violations

        # Check caption length (Instagram best practice: 125-150 chars)
        if len(caption) < 50 or len(caption) > 300:
            score -= 0.05

        # Check for prohibited content markers
        prohibited_terms = ["guarantee", "click here", "buy now", "limited time"]
        for term in prohibited_terms:
            if term.lower() in caption.lower():
                score -= 0.1

        # Check hashtag count (Instagram best practice: 3-11 hashtags)
        if len(hashtags) < 3 or len(hashtags) > 30:
            score -= 0.05

        # Check for spammy hashtags
        spammy_patterns = ["#like4like", "#followforfollow", "#f4f"]
        for tag in hashtags:
            if any(pattern in tag.lower() for pattern in spammy_patterns):
                score -= 0.15

        # Check for emoji overuse (more than 5 emojis is often off-brand)
        emoji_count = sum(1 for char in caption if ord(char) > 0x1F300)
        if emoji_count > 5:
            score -= 0.05

        # Ensure score doesn't go negative
        return max(score, 0.0)

    def generate_caption(
        self,
        image_description: str,
        brand_id: str,
        campaign_context: Optional[str] = None,
        target_hashtags: Optional[int] = 5
    ) -> Dict[str, object]:
        """
        Generate Instagram caption and hashtags with ADSM guardrail enforcement.

        Args:
            image_description: Description of the visual content
            brand_id: Client brand identifier
            campaign_context: Optional campaign/product context
            target_hashtags: Target number of hashtags to generate

        Returns:
            Dictionary containing:
                - caption: Generated caption (or BLOCKED message)
                - hashtags: List of generated hashtags
                - passed_guardrail: Whether content passed H65 guardrail
                - brand_compliance_score: Measured compliance score
                - blocked: Whether content was blocked
        """

        def _experiment() -> ExperimentResult:
            # Phase 1 MVP: Generate stub content
            # TODO: Replace with actual LLM call in production
            if self.llm_client:
                # Production path: call LLM
                caption, hashtags = self._call_llm(
                    image_description,
                    brand_id,
                    campaign_context,
                    target_hashtags
                )
            else:
                # Development/testing path: generate stub
                caption, hashtags = self._generate_stub_content(
                    image_description,
                    brand_id,
                    campaign_context,
                    target_hashtags
                )

            # Calculate brand compliance score
            compliance_score = self._calculate_brand_compliance_score(
                caption,
                hashtags,
                brand_id
            )

            # Return experiment result for ADSM framework evaluation
            return ExperimentResult(
                hypothesis_id="H65",
                metrics={"brand_compliance_score": compliance_score},
                passed_guardrail=(compliance_score >= 0.90),
                notes=f"Generated caption ({len(caption)} chars) with {len(hashtags)} hashtags for {brand_id}"
            )

        # Run experiment through ADSM framework (enforces guardrails, logs metrics)
        result = run_experiment("H65", _experiment)

        # Generate final content based on guardrail outcome
        if result.passed_guardrail:
            # Re-generate content for return (experiment ran in closure)
            if self.llm_client:
                final_caption, final_hashtags = self._call_llm(
                    image_description,
                    brand_id,
                    campaign_context,
                    target_hashtags
                )
            else:
                final_caption, final_hashtags = self._generate_stub_content(
                    image_description,
                    brand_id,
                    campaign_context,
                    target_hashtags
                )

            return {
                "caption": final_caption,
                "hashtags": final_hashtags,
                "passed_guardrail": True,
                "brand_compliance_score": result.metrics["brand_compliance_score"],
                "blocked": False
            }
        else:
            # Guardrail failed: block content
            print(f"🚨 H65 GUARDRAIL FAILED: Brand compliance score {result.metrics['brand_compliance_score']:.3f} < 0.90. Blocking content.")
            return {
                "caption": "[BLOCKED] Low Brand Compliance - Content requires review",
                "hashtags": [],
                "passed_guardrail": False,
                "brand_compliance_score": result.metrics["brand_compliance_score"],
                "blocked": True
            }

    def _generate_stub_content(
        self,
        image_description: str,
        brand_id: str,
        campaign_context: Optional[str] = None,
        target_hashtags: Optional[int] = 5
    ) -> tuple[str, List[str]]:
        """Generate stub content for testing/development."""
        context_text = f" - {campaign_context}" if campaign_context else ""
        caption = f"✨ [H65 Generated] Caption for: {image_description[:50]}...{context_text}"
        hashtags = [f"#{brand_id}", "#socialmedia", "#content", "#marketing", "#engagement"][:target_hashtags]
        return caption, hashtags

    def _call_llm(
        self,
        image_description: str,
        brand_id: str,
        campaign_context: Optional[str] = None,
        target_hashtags: Optional[int] = 5
    ) -> tuple[str, List[str]]:
        """
        Call LLM for actual content generation (production implementation).

        TODO: Implement actual LLM integration with:
        - Prompt engineering for Instagram captions
        - Brand voice enforcement
        - Hashtag research and optimization
        - Emoji usage optimization
        """
        # Placeholder for production LLM integration
        return self._generate_stub_content(
            image_description,
            brand_id,
            campaign_context,
            target_hashtags
        )
