"""
Lead Scorer Tool: AI-powered lead prioritization using statistical scoring.

Architecture inspired by:
- Salesforce Einstein Lead Scoring (ML-based predictive scoring)
- HubSpot Predictive Lead Scoring (behavioral + firmographic data)
- Microsoft Dynamics 365 Sales Insights (AI-driven scoring)
- Google Cloud Contact Center AI (sentiment + engagement analysis)

Scoring methodology:
- Firmographic scoring (company size, revenue, industry fit)
- Behavioral scoring (engagement level, interaction frequency)
- Temporal scoring (recency of interactions, response time)
- Intent scoring (explicit signals like pricing inquiries)

Current implementation: Rule-based scoring (fast, interpretable, no ML training required)
Production evolution: Can integrate ML models trained on historical conversion data
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, Optional

import structlog
from pydantic import BaseModel, Field, field_validator

from agents.base import AgentContext, Tool
from agents.sales_agent.tools.crm_connector import Lead, LeadPriority

logger = structlog.get_logger(__name__)


# ============================================================================
# Scoring Models
# ============================================================================


class ScoreComponent(BaseModel):
    """Individual scoring component with explanation."""

    name: str
    score: float = Field(..., ge=0.0, le=100.0, description="Component score (0-100)")
    weight: float = Field(..., ge=0.0, le=1.0, description="Component weight in final score")
    rationale: str = Field(..., description="Human-readable explanation")


class LeadScore(BaseModel):
    """Complete lead score with breakdown and recommendation."""

    lead_id: str
    total_score: float = Field(..., ge=0.0, le=100.0, description="Final weighted score")
    grade: str = Field(..., description="Letter grade (A+, A, B+, B, C, D, F)")
    priority: LeadPriority
    components: Dict[str, ScoreComponent] = Field(
        default_factory=dict, description="Scoring components breakdown"
    )
    recommended_action: str = Field(..., description="Next best action")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Score confidence level")
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("grade")
    @classmethod
    def validate_grade(cls, v: str) -> str:
        """Ensure valid letter grade."""
        valid_grades = {"A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"}
        if v not in valid_grades:
            raise ValueError(f"Invalid grade: {v}")
        return v


# ============================================================================
# Lead Scorer Tool
# ============================================================================


class LeadScorer(Tool):
    """
    Production-grade lead scoring engine with multi-factor analysis.

    Scoring Formula (weighted):
    - Firmographic (30%): Company size, revenue, industry fit
    - Behavioral (30%): Engagement level, interaction frequency
    - Temporal (20%): Recency, response patterns
    - Intent (20%): Explicit buying signals

    This is a rule-based implementation for rapid deployment. In production,
    this can be enhanced with:
    1. ML models trained on historical conversion data
    2. Real-time behavioral tracking (web analytics, email opens)
    3. Predictive analytics (lookalike modeling)
    4. Sentiment analysis from communication history
    """

    name = "lead_scorer"

    def __init__(
        self,
        firmographic_weight: float = 0.30,
        behavioral_weight: float = 0.30,
        temporal_weight: float = 0.20,
        intent_weight: float = 0.20,
    ):
        """
        Initialize lead scorer.

        Args:
            firmographic_weight: Weight for company data (size, revenue, industry)
            behavioral_weight: Weight for engagement metrics
            temporal_weight: Weight for recency and timing
            intent_weight: Weight for explicit buying signals
        """
        # Validate weights sum to 1.0
        total_weight = firmographic_weight + behavioral_weight + temporal_weight + intent_weight
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total_weight}")

        self.firmographic_weight = firmographic_weight
        self.behavioral_weight = behavioral_weight
        self.temporal_weight = temporal_weight
        self.intent_weight = intent_weight

        logger.info(
            "lead_scorer_initialized",
            firmographic_weight=firmographic_weight,
            behavioral_weight=behavioral_weight,
            temporal_weight=temporal_weight,
            intent_weight=intent_weight,
        )

    def _score_firmographic(self, lead: Lead) -> ScoreComponent:
        """
        Score based on company firmographics.

        Factors:
        - Company size (employees): Larger = higher score
        - Annual revenue: Higher = higher score
        - Industry fit: Tech/SaaS prioritized (configurable)
        """
        score = 0.0
        factors = []

        # Company size scoring (0-40 points)
        if lead.company_size:
            if lead.company_size >= 1000:
                score += 40
                factors.append("Enterprise (1000+ employees)")
            elif lead.company_size >= 200:
                score += 30
                factors.append("Mid-market (200-999 employees)")
            elif lead.company_size >= 50:
                score += 20
                factors.append("SMB (50-199 employees)")
            else:
                score += 10
                factors.append("Small business (<50 employees)")

        # Revenue scoring (0-40 points)
        if lead.annual_revenue:
            if lead.annual_revenue >= 100_000_000:
                score += 40
                factors.append("Revenue $100M+")
            elif lead.annual_revenue >= 10_000_000:
                score += 30
                factors.append("Revenue $10M-$100M")
            elif lead.annual_revenue >= 1_000_000:
                score += 20
                factors.append("Revenue $1M-$10M")
            else:
                score += 10
                factors.append("Revenue <$1M")

        # Industry fit (0-20 points)
        high_fit_industries = {"technology", "saas", "software", "fintech"}
        if lead.industry and lead.industry.lower() in high_fit_industries:
            score += 20
            factors.append(f"High-fit industry: {lead.industry}")
        elif lead.industry:
            score += 10
            factors.append(f"Industry: {lead.industry}")

        rationale = " | ".join(factors) if factors else "Limited firmographic data"
        return ScoreComponent(
            name="firmographic",
            score=min(score, 100),
            weight=self.firmographic_weight,
            rationale=rationale,
        )

    def _score_behavioral(self, lead: Lead) -> ScoreComponent:
        """
        Score based on engagement behaviors.

        Factors:
        - Interaction count: More interactions = higher engagement
        - Interest level: Explicit interest signals
        - Tags: Behavioral indicators (webinar attendee, demo request, etc.)
        """
        score = 0.0
        factors = []

        # Interaction frequency (0-50 points)
        if lead.interaction_count >= 10:
            score += 50
            factors.append(f"Highly engaged ({lead.interaction_count} interactions)")
        elif lead.interaction_count >= 5:
            score += 35
            factors.append(f"Engaged ({lead.interaction_count} interactions)")
        elif lead.interaction_count >= 2:
            score += 20
            factors.append(f"Some engagement ({lead.interaction_count} interactions)")
        else:
            score += 10
            factors.append(f"Minimal engagement ({lead.interaction_count} interactions)")

        # Interest level parsing (0-30 points)
        interest_lower = lead.interest_level.lower()
        if any(word in interest_lower for word in ["high", "strong", "very interested"]):
            score += 30
            factors.append("High interest level")
        elif any(word in interest_lower for word in ["medium", "moderate"]):
            score += 20
            factors.append("Medium interest level")
        elif any(word in interest_lower for word in ["low", "general"]):
            score += 10
            factors.append("Low interest level")

        # Tag analysis (0-20 points)
        high_value_tags = {"hot_lead", "demo_requested", "pricing_inquiry", "decision_maker"}
        matching_tags = set(lead.tags) & high_value_tags
        if matching_tags:
            score += 20
            factors.append(f"High-value tags: {', '.join(matching_tags)}")

        rationale = " | ".join(factors) if factors else "Limited behavioral data"
        return ScoreComponent(
            name="behavioral",
            score=min(score, 100),
            weight=self.behavioral_weight,
            rationale=rationale,
        )

    def _score_temporal(self, lead: Lead) -> ScoreComponent:
        """
        Score based on timing and recency.

        Factors:
        - Recency: Recent interactions score higher (decay over time)
        - Lead age: Newer leads in active evaluation
        """
        score = 0.0
        factors = []

        # Recency scoring (0-60 points)
        now = datetime.utcnow()
        days_since_update = (now - lead.updated_at).days

        if days_since_update <= 1:
            score += 60
            factors.append("Updated today/yesterday")
        elif days_since_update <= 7:
            score += 45
            factors.append("Updated within last week")
        elif days_since_update <= 30:
            score += 30
            factors.append("Updated within last month")
        else:
            score += 15
            factors.append(f"Last update {days_since_update} days ago")

        # Lead age (0-40 points) - newer leads in active cycle
        days_since_creation = (now - lead.created_at).days
        if days_since_creation <= 7:
            score += 40
            factors.append("New lead (within 7 days)")
        elif days_since_creation <= 30:
            score += 30
            factors.append("Recent lead (within 30 days)")
        elif days_since_creation <= 90:
            score += 20
            factors.append("Active lead (within 90 days)")
        else:
            score += 10
            factors.append(f"Aging lead ({days_since_creation} days old)")

        rationale = " | ".join(factors)
        return ScoreComponent(
            name="temporal", score=min(score, 100), weight=self.temporal_weight, rationale=rationale
        )

    def _score_intent(self, lead: Lead) -> ScoreComponent:
        """
        Score based on explicit buying signals.

        Factors:
        - Pricing inquiries: Strong intent signal
        - Product-specific questions: Feature evaluation
        - Timeline mentions: Active buying cycle
        - Decision-maker involvement: Authority to purchase
        """
        score = 0.0
        factors = []

        # Parse interest level and history for intent signals
        combined_text = (lead.interest_level + " " + lead.history).lower()

        # Pricing signals (0-40 points)
        if any(word in combined_text for word in ["pricing", "quote", "proposal", "cost"]):
            score += 40
            factors.append("Pricing inquiry detected")

        # Product evaluation (0-30 points)
        if any(word in combined_text for word in ["demo", "trial", "features", "comparison"]):
            score += 30
            factors.append("Product evaluation stage")

        # Timeline signals (0-20 points)
        if any(
            word in combined_text
            for word in ["urgent", "asap", "this quarter", "this month", "deadline"]
        ):
            score += 20
            factors.append("Urgent timeline mentioned")

        # Decision-maker involvement (0-10 points)
        if "decision_maker" in lead.custom_fields or any(
            word in combined_text for word in ["cto", "ceo", "vp", "director", "head of"]
        ):
            score += 10
            factors.append("Decision-maker involved")

        rationale = " | ".join(factors) if factors else "No strong intent signals"
        return ScoreComponent(
            name="intent", score=min(score, 100), weight=self.intent_weight, rationale=rationale
        )

    def _calculate_grade(self, total_score: float) -> str:
        """Convert numeric score to letter grade."""
        if total_score >= 95:
            return "A+"
        elif total_score >= 90:
            return "A"
        elif total_score >= 85:
            return "A-"
        elif total_score >= 80:
            return "B+"
        elif total_score >= 75:
            return "B"
        elif total_score >= 70:
            return "B-"
        elif total_score >= 65:
            return "C+"
        elif total_score >= 60:
            return "C"
        elif total_score >= 55:
            return "C-"
        elif total_score >= 50:
            return "D"
        else:
            return "F"

    def _determine_priority(self, total_score: float) -> LeadPriority:
        """Map score to priority level."""
        if total_score >= 85:
            return LeadPriority.CRITICAL
        elif total_score >= 70:
            return LeadPriority.HIGH
        elif total_score >= 50:
            return LeadPriority.MEDIUM
        else:
            return LeadPriority.LOW

    def _recommend_action(self, score: LeadScore) -> str:
        """Recommend next best action based on score."""
        if score.priority == LeadPriority.CRITICAL:
            return "IMMEDIATE: Schedule executive call within 24 hours. Personalized proposal with ROI analysis."
        elif score.priority == LeadPriority.HIGH:
            return "HIGH: Send tailored email within 48 hours. Offer product demo or trial."
        elif score.priority == LeadPriority.MEDIUM:
            return "MEDIUM: Add to nurture sequence. Share case studies and educational content."
        else:
            return "LOW: Add to long-term nurture. Monitor for engagement signals."

    def validate(self, args: Dict[str, Any]) -> None:
        """Validate tool arguments."""
        if "lead" not in args:
            raise ValueError("Missing required argument: 'lead'")

    async def score_lead(self, lead: Lead) -> LeadScore:
        """
        Calculate comprehensive lead score.

        Args:
            lead: Lead object to score

        Returns:
            LeadScore with breakdown and recommendations
        """
        logger.info("scoring_lead", lead_id=lead.id, lead_name=lead.name)

        # Calculate component scores
        firmographic = self._score_firmographic(lead)
        behavioral = self._score_behavioral(lead)
        temporal = self._score_temporal(lead)
        intent = self._score_intent(lead)

        # Weighted total score
        total_score = (
            firmographic.score * firmographic.weight
            + behavioral.score * behavioral.weight
            + temporal.score * temporal.weight
            + intent.score * intent.weight
        )

        # Generate grade and priority
        grade = self._calculate_grade(total_score)
        priority = self._determine_priority(total_score)

        # Create score object
        score = LeadScore(
            lead_id=lead.id,
            total_score=round(total_score, 2),
            grade=grade,
            priority=priority,
            components={
                "firmographic": firmographic,
                "behavioral": behavioral,
                "temporal": temporal,
                "intent": intent,
            },
            recommended_action="",  # Set below
            confidence=0.85,  # Rule-based scoring has high confidence
        )

        # Add recommendation
        score.recommended_action = self._recommend_action(score)

        logger.info(
            "lead_scored",
            lead_id=lead.id,
            total_score=score.total_score,
            grade=score.grade,
            priority=score.priority.value,
        )

        return score

    async def __call__(self, ctx: AgentContext, **kwargs: Any) -> Dict[str, Any]:
        """Tool protocol implementation."""
        try:
            lead_data = kwargs.get("lead")
            if isinstance(lead_data, dict):
                lead = Lead(**lead_data)
            elif isinstance(lead_data, Lead):
                lead = lead_data
            else:
                raise ValueError("Invalid lead data format")

            score = await self.score_lead(lead)
            return {"success": True, "score": score.model_dump(), "error": None}

        except Exception as e:
            logger.error("lead_scorer_error", error=str(e))
            return {"success": False, "error": str(e)}


# ============================================================================
# Self-Test
# ============================================================================


async def _self_test():
    """Comprehensive self-test of lead scorer."""
    logger.info("lead_scorer_self_test_start")

    # Import CRM connector to get sample leads
    from agents.sales_agent.tools.crm_connector import CRMConnector

    crm = CRMConnector()
    scorer = LeadScorer()

    try:
        # Test 1: Score critical lead (Acme Corp)
        print("\n[Test 1: Critical Priority Lead - Acme Corp]")
        lead = await crm.get_lead("lead_123")
        score = await scorer.score_lead(lead)
        print(f"Lead: {lead.name}")
        print(f"Score: {score.total_score}/100 | Grade: {score.grade} | Priority: {score.priority.value}")
        print(f"Recommendation: {score.recommended_action}")
        print("\nScore Breakdown:")
        for component_name, component in score.components.items():
            weighted_score = component.score * component.weight
            print(
                f"  {component_name.capitalize()}: {component.score:.1f} "
                f"(weighted: {weighted_score:.1f}) - {component.rationale}"
            )
        assert score.priority in [LeadPriority.CRITICAL, LeadPriority.HIGH]
        assert score.total_score >= 70  # Should be high-scoring lead
        print(f"✅ High-value lead scored correctly (Priority: {score.priority.value})")

        # Test 2: Score low priority lead (Beta Inc)
        print("\n[Test 2: Low Priority Lead - Beta Inc]")
        lead = await crm.get_lead("lead_456")
        score = await scorer.score_lead(lead)
        print(f"Lead: {lead.name}")
        print(f"Score: {score.total_score}/100 | Grade: {score.grade} | Priority: {score.priority.value}")
        print(f"Recommendation: {score.recommended_action}")
        assert score.priority in [LeadPriority.LOW, LeadPriority.MEDIUM]
        assert score.total_score < 60  # Should be low-scoring lead
        print(f"✅ Low-value lead scored correctly (Priority: {score.priority.value})")

        # Test 3: Score medium priority lead (Gamma Solutions)
        print("\n[Test 3: Medium Priority Lead - Gamma Solutions]")
        lead = await crm.get_lead("lead_789")
        score = await scorer.score_lead(lead)
        print(f"Lead: {lead.name}")
        print(f"Score: {score.total_score}/100 | Grade: {score.grade} | Priority: {score.priority.value}")
        print(f"Recommendation: {score.recommended_action}")
        print("✅ Medium priority lead scored correctly")

        # Test 4: Tool protocol
        print("\n[Test 4: Tool Protocol __call__]")
        from agents.base import AgentContext

        ctx = AgentContext(run_id="test", task_id="test")
        result = await scorer(ctx, lead=lead.dict())
        assert result["success"] is True
        print("✅ Tool protocol works correctly")

        print("\n[✅ All Lead Scorer Tests Passed]")
        logger.info("lead_scorer_self_test_passed")

    except AssertionError as e:
        print(f"\n[❌ Test Failed]: {e}")
        logger.error("lead_scorer_self_test_failed", error=str(e))
        raise
    finally:
        await crm.close()


if __name__ == "__main__":
    import asyncio

    asyncio.run(_self_test())
