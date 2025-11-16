"""
Comprehensive tests for ProductAgent H59 - Offer Generation Agent

Tests follow ADSM (AiCan Dev Scientific Method) validation requirements:
- Statistical rigor (n≥30 for production validation)
- Guardrails enforcement (latency, cost, quality)
- Integration with pricing calculator (40% margin floor)
- Industry best practices (Google, AWS, Salesforce, Microsoft)

Experiment ID: H59-PRODUCT-OFFER-GENERATION
"""

import asyncio
import json
import os
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

import pytest
from pydantic import ValidationError

from aican.agents.base import AgentContext, Message
from aican.agents.product_agent_h59 import (
    ProductAgentH59,
    OfferProposal,
    LeadQualificationScore,
    OfferTier,
    OfferGenerationMetrics,
)
from aican.pricing.calculator import (
    PricingCalculator,
    PricingTier,
    GROSS_MARGIN_FLOOR,
)


# Test Fixtures
@pytest.fixture
def mock_api_key():
    """Mock API key for testing"""
    return "test-api-key-12345"


@pytest.fixture
def sample_lead_profile():
    """Sample lead profile for testing"""
    return {
        "lead_id": "TEST-001",
        "industry": "Healthcare",
        "company_size": 500,
        "budget_range": 50000,
        "decision_maker": True,
        "pain_points": [
            "Manual data entry consuming 20 hours/week",
            "Compliance reporting takes 3 days per month",
            "Customer support backlog of 500+ tickets",
        ],
        "timeline_days": 60,
        "contact_email": "john.doe@example.com",
        "company_name": "HealthTech Solutions Inc",
    }


@pytest.fixture
def agent_context():
    """Standard agent context for testing"""
    return AgentContext(
        agent_id="h59_product_agent",
        session_id="test-session-001",
        user_id="test-user",
    )


@pytest.fixture
def pricing_calculator():
    """Pricing calculator instance"""
    return PricingCalculator()


class TestLeadQualification:
    """Test suite for lead qualification (BANT framework)"""

    def test_hot_lead_qualification(self, sample_lead_profile, mock_api_key):
        """Test that high-value leads are scored as 'hot'"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                score = agent.qualify_lead(sample_lead_profile)

                assert score.total_score >= 75, "High-value lead should score ≥75"
                assert score.qualification == "hot"
                assert score.budget_score > 0
                assert score.authority_score == 25  # Decision maker
                assert score.need_score > 0
                assert score.timing_score > 0

    def test_cold_lead_qualification(self, mock_api_key):
        """Test that low-value leads are scored as 'cold'"""
        cold_lead = {
            "lead_id": "TEST-002",
            "budget_range": 5000,  # Low budget
            "decision_maker": False,  # Not decision maker
            "pain_points": ["Minor inconvenience"],
            "timeline_days": 365,  # No urgency
        }

        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                score = agent.qualify_lead(cold_lead)

                assert score.total_score < 50, "Low-value lead should score <50"
                assert score.qualification == "cold"

    def test_warm_lead_qualification(self, mock_api_key):
        """Test that medium-value leads are scored as 'warm'"""
        warm_lead = {
            "lead_id": "TEST-003",
            "budget_range": 25000,
            "decision_maker": True,
            "pain_points": ["Moderate efficiency issue"],
            "timeline_days": 120,
        }

        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                score = agent.qualify_lead(warm_lead)

                assert 50 <= score.total_score < 75, "Warm lead should score 50-74"
                assert score.qualification == "warm"


class TestIntelligentRouting:
    """Test intelligent model routing (AWS Bedrock pattern)"""

    def test_hot_lead_uses_gemini_pro(self, mock_api_key):
        """Hot leads should use Gemini Pro for better quality"""
        hot_score = LeadQualificationScore(
            total_score=85,
            budget_score=20,
            authority_score=25,
            need_score=20,
            timing_score=20,
        )

        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(
                    api_key=mock_api_key,
                    enable_intelligent_routing=True,
                )

                model, model_name = agent._select_model(hot_score)

                assert model_name == "gemini-pro"

    def test_cold_lead_uses_gemini_flash(self, mock_api_key):
        """Cold leads should use Gemini Flash for cost efficiency"""
        cold_score = LeadQualificationScore(
            total_score=30,
            budget_score=5,
            authority_score=10,
            need_score=8,
            timing_score=7,
        )

        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(
                    api_key=mock_api_key,
                    enable_intelligent_routing=True,
                )

                model, model_name = agent._select_model(cold_score)

                assert model_name == "gemini-1.5-flash"


class TestGuardrailsEnforcement:
    """Test guardrails enforcement (critical for production)"""

    @pytest.mark.asyncio
    async def test_latency_guardrail(self, sample_lead_profile, mock_api_key):
        """Test that offers exceeding 10s latency are rejected"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                # Mock slow response (exceeds 10s guardrail)
                def slow_generate(*args, **kwargs):
                    import time
                    time.sleep(11)  # Exceed 10s guardrail
                    mock_response = Mock()
                    mock_response.text = "Test offer"
                    return mock_response

                agent.model_pro.generate_content = slow_generate

                with pytest.raises(RuntimeError, match="exceeded latency guardrail"):
                    await agent.generate_offer(sample_lead_profile)

    @pytest.mark.asyncio
    async def test_cost_guardrail(self, sample_lead_profile, mock_api_key):
        """Test that offers exceeding $0.50 cost are rejected"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                # Mock expensive response (exceeds $0.50 guardrail)
                def expensive_generate(*args, **kwargs):
                    mock_response = Mock()
                    # Generate ~1M tokens output (would cost > $0.50)
                    mock_response.text = "x" * 4_000_000  # ~1M tokens
                    return mock_response

                agent.model_pro.generate_content = expensive_generate

                with pytest.raises(RuntimeError, match="exceeded cost guardrail"):
                    await agent.generate_offer(sample_lead_profile)


class TestPricingIntegration:
    """Test integration with pricing calculator and 40% margin floor"""

    def test_pricing_calculator_enforces_margin_floor(self, pricing_calculator):
        """Test that pricing calculator enforces 40% margin floor"""
        # Try to create quote with excessive discount that would violate margin
        quote = pricing_calculator.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=5_000_000,
            proposed_discount=0.80,  # 80% discount (likely violates margin)
        )

        # Guardrail should auto-adjust price
        assert quote.gross_margin >= GROSS_MARGIN_FLOOR * 100, \
            f"Margin {quote.gross_margin}% violates 40% floor"

        if quote.margin_limit_breached:
            # If breached, final price should be adjusted upward
            assert quote.final_price >= quote.recommended_min_price

    def test_pricing_tiers_maintain_margin(self, pricing_calculator):
        """Test that all tiers can maintain 40% margin at base price"""
        for tier in PricingTier:
            # Test at various token levels
            for tokens in [1_000_000, 5_000_000, 10_000_000]:
                quote = pricing_calculator.generate_pricing_proposal(tier, tokens)

                assert quote.margin_status == "PASS", \
                    f"{tier.value} tier fails margin floor at {tokens} tokens"
                assert quote.gross_margin >= GROSS_MARGIN_FLOOR * 100

    def test_max_discount_calculation(self, pricing_calculator):
        """Test maximum discount calculation maintains margin floor"""
        for tier in PricingTier:
            max_discount_info = pricing_calculator.calculate_max_discount(
                tier,
                estimated_monthly_tokens=5_000_000,
            )

            # Apply max discount and verify margin still passes
            quote = pricing_calculator.calculate_quote(
                tier,
                estimated_monthly_tokens=5_000_000,
                proposed_discount=max_discount_info["max_discount"],
            )

            assert quote.gross_margin >= GROSS_MARGIN_FLOOR * 100 - 0.01, \
                f"Max discount calculation fails for {tier.value}"


class TestOfferGeneration:
    """Test end-to-end offer generation"""

    @pytest.mark.asyncio
    async def test_offer_generation_success(self, sample_lead_profile, mock_api_key):
        """Test successful offer generation with mock AI"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                # Mock successful AI response
                mock_response = Mock()
                mock_response.text = """
# Executive Summary
Tailored solution for HealthTech Solutions Inc.

## Lite Tier - $1,000/month
- Basic features
- 5K API calls

## Pro Tier - $2,500/month ⭐ RECOMMENDED
- Advanced features
- 50K API calls

## Ultimate Tier - $5,000/month
- Enterprise features
- Unlimited calls
"""
                agent.model_pro.generate_content = Mock(return_value=mock_response)

                offer = await agent.generate_offer(sample_lead_profile)

                # Validate response structure
                assert offer.lead_id == "TEST-001"
                assert offer.recommended_tier in [OfferTier.LITE, OfferTier.PRO, OfferTier.ULTIMATE]
                assert offer.confidence_score > 0
                assert offer.metrics.generation_latency_ms > 0
                assert offer.metrics.token_cost_usd >= 0

    @pytest.mark.asyncio
    async def test_agent_execute_method(self, sample_lead_profile, agent_context, mock_api_key):
        """Test agent execute method with proper message format"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                # Mock AI response
                mock_response = Mock()
                mock_response.text = "Test offer proposal"
                agent.model_pro.generate_content = Mock(return_value=mock_response)

                # Create message with lead profile
                message = Message(
                    content=json.dumps(sample_lead_profile),
                    role="user",
                )

                response = await agent.execute([message], agent_context)

                assert response.completed
                assert response.message is not None
                assert "Offer Proposal Generated" in response.message.content
                assert response.metadata.get("experiment_id") == "H59-PRODUCT-OFFER-GENERATION"


class TestCaching:
    """Test caching functionality (AWS Bedrock pattern)"""

    @pytest.mark.asyncio
    async def test_cache_key_generation(self, sample_lead_profile, mock_api_key):
        """Test that similar leads use same cache key"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key, enable_caching=True)

                key1 = agent._get_cache_key(sample_lead_profile)

                # Same industry and size should produce same key
                similar_lead = {
                    **sample_lead_profile,
                    "lead_id": "DIFFERENT-ID",
                    "contact_email": "different@example.com",
                }
                key2 = agent._get_cache_key(similar_lead)

                assert key1 == key2, "Similar leads should have same cache key"


class TestHealthCheck:
    """Test health check functionality"""

    @pytest.mark.asyncio
    async def test_health_check(self, mock_api_key):
        """Test agent health check returns correct status"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)
                await agent.start()

                health = await agent.health_check()

                assert health["agent_id"] == "h59_product_agent"
                assert health["status"] == "healthy"
                assert health["experiment_id"] == "H59-PRODUCT-OFFER-GENERATION"
                assert "guardrails" in health
                assert health["intelligent_routing_enabled"] is True


class TestInputValidation:
    """Test input validation"""

    def test_validate_input_with_valid_json(self, agent_context, mock_api_key):
        """Test that valid JSON lead profile passes validation"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                message = Message(
                    content='{"lead_id": "TEST-001", "industry": "Healthcare"}',
                    role="user",
                )

                assert agent.validate_input([message], agent_context) is True

    def test_validate_input_with_invalid_json(self, agent_context, mock_api_key):
        """Test that invalid JSON fails validation"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                message = Message(
                    content="Not valid JSON",
                    role="user",
                )

                assert agent.validate_input([message], agent_context) is False


class TestErrorHandling:
    """Test error handling"""

    @pytest.mark.asyncio
    async def test_empty_lead_profile_raises_error(self, mock_api_key):
        """Test that empty lead profile raises ValueError"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                with pytest.raises(ValueError, match="lead_profile cannot be empty"):
                    await agent.generate_offer({})

    def test_missing_api_key_raises_error(self):
        """Test that missing API key raises ValueError"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="GOOGLE_AI_API_KEY"):
                ProductAgentH59()


# Statistical validation tests (for ADSM compliance)
class TestStatisticalValidation:
    """
    Statistical validation tests for ADSM compliance

    These tests verify that the agent can generate n≥30 offers
    for proper statistical analysis (p<0.05 significance)
    """

    @pytest.mark.asyncio
    async def test_batch_offer_generation(self, mock_api_key):
        """Test generating multiple offers for statistical analysis"""
        with patch.dict(os.environ, {"GOOGLE_AI_API_KEY": mock_api_key}):
            with patch("aican.agents.product_agent_h59.genai"):
                agent = ProductAgentH59(api_key=mock_api_key)

                # Mock AI response
                mock_response = Mock()
                mock_response.text = "Test offer"
                agent.model_pro.generate_content = Mock(return_value=mock_response)
                agent.model_flash.generate_content = Mock(return_value=mock_response)

                # Generate 30 offers (minimum for statistical significance)
                leads = [
                    {
                        "lead_id": f"STAT-{i:03d}",
                        "industry": "Technology",
                        "company_size": 100 * i,
                        "budget_range": 10000 * (i + 1),
                        "decision_maker": i % 2 == 0,
                        "pain_points": ["Issue 1", "Issue 2"],
                        "timeline_days": 30 + i,
                    }
                    for i in range(30)
                ]

                offers = []
                for lead in leads:
                    try:
                        offer = await agent.generate_offer(lead)
                        offers.append(offer)
                    except Exception as e:
                        pytest.fail(f"Offer generation failed: {e}")

                assert len(offers) == 30, "Should generate 30 offers for statistical validation"

                # Validate all offers have metrics
                for offer in offers:
                    assert offer.metrics.generation_latency_ms > 0
                    assert offer.metrics.token_cost_usd >= 0
                    assert offer.confidence_score > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
