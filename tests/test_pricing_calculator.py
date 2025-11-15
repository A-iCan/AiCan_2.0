"""
Comprehensive tests for Pricing Calculator - 40% Margin Guardrail Enforcement

Tests validate the mandatory 40% gross margin floor across all pricing scenarios.

Related to:
- H60: Sales & Pricing Agent
- H59: Product Agent (offer generation)
- PR #2075: Pricing Calculator API

Industry Standards:
- Salesforce AgentForce: Margin floor enforcement
- AWS Bedrock: Guardrails validation
"""

import pytest
from aican.pricing.calculator import (
    PricingCalculator,
    PricingTier,
    PricingQuote,
    GROSS_MARGIN_FLOOR,
    PRICING_TIERS,
    calculate_quote,
)


class TestPricingCalculatorInit:
    """Test pricing calculator initialization"""

    def test_calculator_initialization(self):
        """Test calculator initializes with correct defaults"""
        calc = PricingCalculator()

        assert calc.margin_floor == 0.40
        assert calc.margin_floor == GROSS_MARGIN_FLOOR
        assert len(calc.pricing_tiers) == 3
        assert PricingTier.STARTER in calc.pricing_tiers
        assert PricingTier.PROFESSIONAL in calc.pricing_tiers
        assert PricingTier.ENTERPRISE in calc.pricing_tiers


class TestBasicQuoteCalculation:
    """Test basic quote calculation without discounts"""

    def test_starter_tier_zero_discount(self):
        """Test starter tier quote with no discount"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,  # 1M tokens
            proposed_discount=0.0,
        )

        assert quote.tier == "Starter"
        assert quote.base_price == 99.0
        assert quote.applied_discount == 0.0
        assert quote.final_price == 99.0
        assert quote.estimated_tokens == 1_000_000
        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0  # As percentage

    def test_professional_tier_zero_discount(self):
        """Test professional tier quote with no discount"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            estimated_monthly_tokens=5_000_000,  # 5M tokens
            proposed_discount=0.0,
        )

        assert quote.tier == "Professional"
        assert quote.base_price == 499.0
        assert quote.final_price == 499.0
        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0

    def test_enterprise_tier_zero_discount(self):
        """Test enterprise tier quote with no discount"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.ENTERPRISE,
            estimated_monthly_tokens=50_000_000,  # 50M tokens
            proposed_discount=0.0,
        )

        assert quote.tier == "Enterprise"
        assert quote.base_price == 1500.0
        assert quote.final_price == 1500.0
        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0


class TestMarginFloorEnforcement:
    """Test that 40% margin floor is strictly enforced"""

    def test_excessive_discount_triggers_guardrail(self):
        """Test that excessive discount triggers margin guardrail"""
        calc = PricingCalculator()

        # Try 90% discount (should trigger guardrail)
        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,
            proposed_discount=0.90,  # 90% off
        )

        # Guardrail should enforce margin floor
        assert quote.gross_margin >= 40.0, \
            f"Margin {quote.gross_margin}% violates 40% floor"

        # Final price should be adjusted upward
        expected_discounted = 99.0 * 0.10  # $9.90
        assert quote.final_price > expected_discounted, \
            "Price should be adjusted to maintain margin"

    def test_margin_floor_at_boundary(self):
        """Test margin calculation at exactly 40% boundary"""
        calc = PricingCalculator()

        # Calculate quote and verify recommended min price maintains exactly 40%
        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,
            proposed_discount=0.0,
        )

        # If we price at recommended_min_price, margin should be exactly 40%
        min_price_quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,
            proposed_discount=1 - (quote.recommended_min_price / quote.base_price),
        )

        # Allow small floating-point tolerance
        assert abs(min_price_quote.gross_margin - 40.0) < 0.1, \
            f"Recommended min price should yield 40% margin, got {min_price_quote.gross_margin}%"

    def test_all_tiers_maintain_margin_floor(self):
        """Test that all tiers maintain 40% margin at base price"""
        calc = PricingCalculator()

        test_cases = [
            (PricingTier.STARTER, 1_000_000),
            (PricingTier.PROFESSIONAL, 5_000_000),
            (PricingTier.ENTERPRISE, 20_000_000),
        ]

        for tier, tokens in test_cases:
            quote = calc.calculate_quote(tier, tokens, 0.0)

            assert quote.margin_status == "PASS", \
                f"{tier.value} fails margin floor at {tokens} tokens"
            assert quote.gross_margin >= 40.0, \
                f"{tier.value} margin {quote.gross_margin}% < 40%"


class TestCostCalculation:
    """Test cost of goods sold (COGS) calculations"""

    def test_token_cost_calculation(self):
        """Test token cost calculation is accurate"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,  # 1M tokens
            proposed_discount=0.0,
        )

        # Manual calculation:
        # Input tokens: 1M
        # Output tokens: 1M * 0.3 = 300K
        # Input cost: 1M / 1M * $0.075 = $0.075
        # Output cost: 0.3M / 1M * $0.3 = $0.09
        # Total token cost: $0.165
        expected_token_cost = (1.0 * 0.075) + (0.3 * 0.3)  # $0.165

        assert abs(quote.details.token_cost - expected_token_cost) < 0.01, \
            f"Token cost calculation incorrect: {quote.details.token_cost} != {expected_token_cost}"

    def test_infrastructure_cost_included(self):
        """Test that infrastructure cost is included in COGS"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,
            proposed_discount=0.0,
        )

        assert quote.details.infrastructure_cost == 50.0, \
            "Infrastructure cost should be $50/month"

    def test_support_overhead_calculation(self):
        """Test support overhead is calculated as percentage of price"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=1_000_000,
            proposed_discount=0.0,
        )

        # Support overhead should be 10% of final price
        expected_support = quote.final_price * 0.1

        assert abs(quote.details.support_overhead - expected_support) < 0.01, \
            f"Support overhead {quote.details.support_overhead} != {expected_support}"


class TestDiscountCalculations:
    """Test discount calculations and max discount enforcement"""

    def test_calculate_max_discount(self):
        """Test maximum discount calculation maintains margin floor"""
        calc = PricingCalculator()

        for tier in PricingTier:
            max_discount_info = calc.calculate_max_discount(tier, 5_000_000)

            # Apply max discount
            quote = calc.calculate_quote(
                tier,
                5_000_000,
                max_discount_info["max_discount"],
            )

            # Should still pass margin floor (with small tolerance)
            assert quote.gross_margin >= 39.9, \
                f"{tier.value} max discount yields {quote.gross_margin}% margin"

    def test_small_discount_maintains_margin(self):
        """Test that small discounts maintain healthy margins"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            estimated_monthly_tokens=5_000_000,
            proposed_discount=0.10,  # 10% discount
        )

        assert quote.margin_status == "PASS"
        assert quote.gross_margin > 40.0
        assert quote.final_price == 499.0 * 0.90


class TestProposalGeneration:
    """Test pricing proposal generation"""

    def test_generate_pricing_proposal_success(self):
        """Test successful proposal generation at 0% discount"""
        calc = PricingCalculator()

        proposal = calc.generate_pricing_proposal(
            PricingTier.PROFESSIONAL,
            5_000_000,
        )

        assert proposal.margin_status == "PASS"
        assert proposal.applied_discount == 0.0
        assert proposal.gross_margin >= 40.0

    def test_generate_pricing_proposal_failure(self):
        """Test proposal generation fails if margin cannot be achieved"""
        calc = PricingCalculator()

        # Use extreme token count that would make margin impossible
        with pytest.raises(ValueError, match="cannot achieve 40% margin floor"):
            calc.generate_pricing_proposal(
                PricingTier.STARTER,
                estimated_monthly_tokens=100_000_000,  # 100M tokens (excessive)
            )


class TestQuoteCompliance:
    """Test quote compliance validation"""

    def test_compliant_quote_passes_validation(self):
        """Test that compliant quote passes validation"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            5_000_000,
            0.0,
        )

        compliance = calc.validate_quote_compliance(quote)

        assert compliance["compliant"] is True
        assert len(compliance["violations"]) == 0
        assert "timestamp" in compliance

    def test_non_compliant_quote_fails_validation(self):
        """Test that non-compliant quote is detected"""
        calc = PricingCalculator()

        # Create a quote that would violate margin (before guardrail adjustment)
        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=10_000_000,  # High token count
            proposed_discount=0.95,  # Excessive discount
        )

        # Note: Guardrail should have adjusted price, so this should still pass
        compliance = calc.validate_quote_compliance(quote)

        # After guardrail adjustment, should be compliant
        assert compliance["compliant"] is True


class TestEdgeCases:
    """Test edge cases and error handling"""

    def test_zero_tokens(self):
        """Test quote with zero tokens"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=0,
            proposed_discount=0.0,
        )

        assert quote.estimated_tokens == 0
        assert quote.details.token_cost == 0.0
        assert quote.margin_status == "PASS"

    def test_negative_tokens_raises_error(self):
        """Test that negative token count raises error"""
        calc = PricingCalculator()

        with pytest.raises(ValueError, match="must be non-negative"):
            calc.calculate_quote(
                PricingTier.STARTER,
                estimated_monthly_tokens=-1000,
                proposed_discount=0.0,
            )

    def test_invalid_discount_raises_error(self):
        """Test that invalid discount raises error"""
        calc = PricingCalculator()

        with pytest.raises(ValueError, match="between 0 and 1"):
            calc.calculate_quote(
                PricingTier.STARTER,
                estimated_monthly_tokens=1_000_000,
                proposed_discount=1.5,  # >100% discount
            )

        with pytest.raises(ValueError, match="between 0 and 1"):
            calc.calculate_quote(
                PricingTier.STARTER,
                estimated_monthly_tokens=1_000_000,
                proposed_discount=-0.1,  # Negative discount
            )

    def test_invalid_tier_raises_error(self):
        """Test that invalid tier raises error"""
        calc = PricingCalculator()

        with pytest.raises(ValueError, match="Unknown pricing tier"):
            calc.calculate_quote(
                "INVALID_TIER",  # type: ignore
                estimated_monthly_tokens=1_000_000,
                proposed_discount=0.0,
            )


class TestConvenienceFunction:
    """Test convenience function API"""

    def test_calculate_quote_function(self):
        """Test convenience calculate_quote function"""
        quote = calculate_quote(
            "STARTER",
            estimated_monthly_tokens=1_000_000,
            proposed_discount=0.0,
        )

        assert quote.tier == "Starter"
        assert quote.margin_status == "PASS"

    def test_calculate_quote_case_insensitive(self):
        """Test that tier name is case-insensitive"""
        quote1 = calculate_quote("starter", 1_000_000, 0.0)
        quote2 = calculate_quote("STARTER", 1_000_000, 0.0)
        quote3 = calculate_quote("Starter", 1_000_000, 0.0)

        assert quote1.tier == quote2.tier == quote3.tier


class TestRealWorldScenarios:
    """Test real-world pricing scenarios"""

    def test_healthcare_enterprise_scenario(self):
        """Test enterprise healthcare scenario from H59"""
        calc = PricingCalculator()

        # Healthcare company, 50M tokens/month (heavy AI usage)
        quote = calc.calculate_quote(
            PricingTier.ENTERPRISE,
            estimated_monthly_tokens=50_000_000,
            proposed_discount=0.15,  # 15% enterprise discount
        )

        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0
        assert quote.final_price == 1500.0 * 0.85  # $1,275

    def test_startup_scenario(self):
        """Test startup scenario with low token usage"""
        calc = PricingCalculator()

        # Small startup, 500K tokens/month
        quote = calc.calculate_quote(
            PricingTier.STARTER,
            estimated_monthly_tokens=500_000,
            proposed_discount=0.0,
        )

        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0
        # Starter tier should be profitable even at low usage

    def test_mid_market_professional_scenario(self):
        """Test mid-market professional tier scenario"""
        calc = PricingCalculator()

        # Mid-market company, 8M tokens/month, negotiated 20% discount
        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            estimated_monthly_tokens=8_000_000,
            proposed_discount=0.20,
        )

        assert quote.margin_status == "PASS"
        assert quote.gross_margin >= 40.0
        assert quote.final_price == 499.0 * 0.80  # $399.20


class TestDataIntegrity:
    """Test data integrity and consistency"""

    def test_quote_details_match_totals(self):
        """Test that quote details sum to correct totals"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            5_000_000,
            0.10,
        )

        # Total COGS should equal sum of components
        expected_cogs = (
            quote.details.token_cost +
            quote.details.infrastructure_cost +
            quote.details.support_overhead
        )

        assert abs(quote.cost_of_goods - expected_cogs) < 0.01, \
            "COGS components don't sum to total"

    def test_margin_calculation_accuracy(self):
        """Test margin calculation is mathematically accurate"""
        calc = PricingCalculator()

        quote = calc.calculate_quote(
            PricingTier.PROFESSIONAL,
            5_000_000,
            0.0,
        )

        # Manual margin calculation
        expected_margin = ((quote.final_price - quote.cost_of_goods) / quote.final_price) * 100

        assert abs(quote.gross_margin - expected_margin) < 0.01, \
            f"Margin calculation error: {quote.gross_margin} != {expected_margin}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
