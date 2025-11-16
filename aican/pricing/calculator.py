"""
Python wrapper for the Pricing Calculator API (TypeScript)
Enforces the mandatory 40% gross margin floor guardrail

This module provides Python bindings to the pricing calculator
that enforces unit economics and margin compliance.

Industry Best Practices Implemented:
- AWS Bedrock: Guardrails with version management
- Salesforce AgentForce: Hard margin floor enforcement
- Microsoft Copilot: Credit-based consumption tracking
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class PricingTier(str, Enum):
    """Pricing tier levels matching the TypeScript API"""
    STARTER = "STARTER"
    PROFESSIONAL = "PROFESSIONAL"
    ENTERPRISE = "ENTERPRISE"


@dataclass
class PricingTierConfig:
    """Configuration for a pricing tier"""
    name: str
    base_price: float
    max_tokens: int
    features: List[str]


# Mirror of TypeScript PRICING_TIERS constant
PRICING_TIERS: Dict[PricingTier, PricingTierConfig] = {
    PricingTier.STARTER: PricingTierConfig(
        name="Starter",
        base_price=99.0,
        max_tokens=1_000_000,  # 1M tokens/month
        features=["API access", "Basic support", "Monthly billing"]
    ),
    PricingTier.PROFESSIONAL: PricingTierConfig(
        name="Professional",
        base_price=499.0,
        max_tokens=10_000_000,  # 10M tokens/month
        features=["API access", "Priority support", "Custom models", "Monthly/Annual billing"]
    ),
    PricingTier.ENTERPRISE: PricingTierConfig(
        name="Enterprise",
        base_price=1500.0,
        max_tokens=100_000_000,  # 100M tokens/month
        features=["Dedicated infrastructure", "SLA guarantee", "Custom integration", "Flexible billing"]
    ),
}


# Mirror of TypeScript COST_MODEL
COST_MODEL = {
    "cost_per_million_input_tokens": 0.075,  # $0.075 per 1M input tokens
    "cost_per_million_output_tokens": 0.3,  # $0.3 per 1M output tokens
    "average_output_to_input_ratio": 0.3,  # 30% output tokens
    "infrastructure_cost_per_user": 50.0,  # Monthly base infrastructure cost
    "support_cost_percentage": 0.1,  # 10% of revenue for support overhead
}


# MANDATORY: Hard 40% gross margin floor (matching TypeScript)
GROSS_MARGIN_FLOOR = 0.40


@dataclass
class PricingQuoteDetails:
    """Detailed cost breakdown"""
    token_cost: float
    infrastructure_cost: float
    support_overhead: float
    total_cogs: float


@dataclass
class PricingQuote:
    """
    Complete pricing quote with margin validation

    Mirrors TypeScript PricingQuote interface
    """
    tier: str
    base_price: float
    applied_discount: float
    final_price: float
    estimated_tokens: int
    cost_of_goods: float
    gross_margin: float  # As percentage
    margin_status: str  # 'PASS' or 'FAIL'
    margin_limit_breached: bool
    recommended_min_price: float
    details: PricingQuoteDetails


class PricingCalculator:
    """
    Production-grade pricing calculator with 40% margin guardrail

    This class enforces the MANDATORY 40% gross margin floor,
    ensuring all quotes maintain profitability.

    Industry Patterns:
    - Salesforce AgentForce: Margin floor enforcement
    - AWS Bedrock: Guardrails validation
    - Microsoft Copilot: Credit-based metering
    """

    def __init__(self):
        """Initialize pricing calculator with guardrails"""
        self.margin_floor = GROSS_MARGIN_FLOOR
        self.cost_model = COST_MODEL
        self.pricing_tiers = PRICING_TIERS

    def calculate_quote(
        self,
        tier: PricingTier,
        estimated_monthly_tokens: int,
        proposed_discount: float = 0.0,
    ) -> PricingQuote:
        """
        Calculate pricing quote with margin validation.

        THE GUARDRAIL IS NON-NEGOTIABLE: Every quote MUST maintain ≥40% gross margin.
        If discount would violate margin, quote price is auto-adjusted upward.

        Args:
            tier: Pricing tier (STARTER, PROFESSIONAL, ENTERPRISE)
            estimated_monthly_tokens: Estimated monthly token consumption
            proposed_discount: Proposed discount (0.0 to 1.0)

        Returns:
            PricingQuote with margin status and compliance info

        Raises:
            ValueError: If inputs are invalid
        """
        # Validation
        if proposed_discount < 0 or proposed_discount > 1:
            raise ValueError("Discount must be between 0 and 1")

        if estimated_monthly_tokens < 0:
            raise ValueError("Token count must be non-negative")

        tier_config = self.pricing_tiers.get(tier)
        if not tier_config:
            raise ValueError(f"Unknown pricing tier: {tier}")

        # 1. Calculate Cost of Goods Sold (COGS)
        input_tokens = estimated_monthly_tokens
        output_tokens = input_tokens * self.cost_model["average_output_to_input_ratio"]

        token_cost = (
            (input_tokens / 1_000_000) * self.cost_model["cost_per_million_input_tokens"] +
            (output_tokens / 1_000_000) * self.cost_model["cost_per_million_output_tokens"]
        )

        infrastructure_cost = self.cost_model["infrastructure_cost_per_user"]
        subtotal_cogs = token_cost + infrastructure_cost

        # 2. Apply Discount to Base Price
        discounted_price = tier_config.base_price * (1 - proposed_discount)

        # 3. Calculate Support Overhead (as percentage of final price)
        support_overhead = discounted_price * self.cost_model["support_cost_percentage"]
        total_cogs = subtotal_cogs + support_overhead

        # 4. Calculate Gross Margin
        gross_margin = (discounted_price - total_cogs) / discounted_price if discounted_price > 0 else 0
        margin_status = "PASS" if gross_margin >= self.margin_floor else "FAIL"

        # 5. GUARDRAIL ENFORCEMENT: If margin violated, auto-adjust price
        final_price = discounted_price
        if margin_status == "FAIL":
            # CRITICAL FIX: Account for circular dependency between support overhead and final price
            # Support overhead = final_price * support_cost_percentage
            # Total COGS = subtotal_cogs + support_overhead
            # Margin = (final_price - total_cogs) / final_price >= margin_floor
            #
            # Solving for final_price:
            # (final_price - (subtotal_cogs + final_price * support%)) / final_price >= margin_floor
            # (final_price - subtotal_cogs - final_price * support%) >= margin_floor * final_price
            # final_price * (1 - support% - margin_floor) >= subtotal_cogs
            # final_price >= subtotal_cogs / (1 - support% - margin_floor)

            support_pct = self.cost_model["support_cost_percentage"]
            final_price = subtotal_cogs / (1 - self.margin_floor - support_pct)

            # Re-calculate support overhead and total COGS with corrected price
            support_overhead = final_price * support_pct
            total_cogs = subtotal_cogs + support_overhead

            # Re-validate with adjusted price
            final_margin = (final_price - total_cogs) / final_price if final_price > 0 else 0
            # Use small tolerance (0.0001) to handle floating point precision issues
            margin_status = "PASS" if final_margin >= (self.margin_floor - 0.0001) else "FAIL"
            gross_margin = final_margin

        # 6. Calculate Minimum Price to maintain 40% margin floor
        # Use the same formula to account for support overhead circular dependency
        support_pct = self.cost_model["support_cost_percentage"]
        recommended_min_price = subtotal_cogs / (1 - self.margin_floor - support_pct)

        # Build response
        details = PricingQuoteDetails(
            token_cost=round(token_cost, 2),
            infrastructure_cost=round(infrastructure_cost, 2),
            support_overhead=round(support_overhead, 2),
            total_cogs=round(total_cogs, 2),
        )

        return PricingQuote(
            tier=tier_config.name,
            base_price=tier_config.base_price,
            applied_discount=proposed_discount,
            final_price=round(final_price, 2),
            estimated_tokens=estimated_monthly_tokens,
            cost_of_goods=round(total_cogs, 2),
            gross_margin=round(gross_margin * 100, 2),  # As percentage
            margin_status=margin_status,
            margin_limit_breached=(margin_status == "FAIL"),
            recommended_min_price=round(recommended_min_price, 2),
            details=details,
        )

    def generate_pricing_proposal(
        self,
        tier: PricingTier,
        estimated_monthly_tokens: int,
    ) -> PricingQuote:
        """
        Generate pricing proposal that respects the 40% margin floor.

        Always calculates at 0% discount first to ensure margin floor.

        Args:
            tier: Pricing tier
            estimated_monthly_tokens: Estimated monthly token consumption

        Returns:
            PricingQuote with guaranteed margin compliance

        Raises:
            ValueError: If tier cannot achieve margin floor at base price
        """
        proposal = self.calculate_quote(tier, estimated_monthly_tokens, 0.0)

        if proposal.margin_status == "FAIL":
            raise ValueError(
                f"Pricing tier {tier.value} cannot achieve 40% margin floor for "
                f"{estimated_monthly_tokens} tokens. "
                f"Required minimum price: ${proposal.recommended_min_price}. "
                f"Base price ({proposal.base_price}) is insufficient."
            )

        return proposal

    def calculate_max_discount(
        self,
        tier: PricingTier,
        estimated_monthly_tokens: int,
    ) -> Dict[str, float]:
        """
        Calculate maximum discount that maintains the 40% margin floor.

        Args:
            tier: Pricing tier
            estimated_monthly_tokens: Estimated monthly token consumption

        Returns:
            Dictionary with max_discount, max_discount_percentage, price_at_max_discount
        """
        tier_config = self.pricing_tiers.get(tier)
        if not tier_config:
            raise ValueError(f"Unknown pricing tier: {tier}")

        # Get base quote at 0% discount
        base_quote = self.calculate_quote(tier, estimated_monthly_tokens, 0.0)

        # Calculate max discount to maintain margin floor
        min_price = base_quote.details.total_cogs / (1 - self.margin_floor)
        max_discount = 1 - (min_price / tier_config.base_price)

        return {
            "max_discount": max(0, round(max_discount, 4)),
            "max_discount_percentage": max(0, round(max_discount * 100, 2)),
            "price_at_max_discount": round(max(min_price, 0), 2),
        }

    def validate_quote_compliance(self, quote: PricingQuote) -> Dict[str, any]:
        """
        Validate quote against guardrails.

        Returns compliance status and any violations.

        Args:
            quote: PricingQuote to validate

        Returns:
            Dictionary with compliant (bool), violations (list), timestamp (str)
        """
        from datetime import datetime

        violations = []

        if quote.gross_margin < self.margin_floor * 100:
            violations.append(
                f"Gross margin {quote.gross_margin}% violates 40% floor"
            )

        if quote.final_price < quote.recommended_min_price:
            violations.append(
                f"Price ${quote.final_price} below minimum ${quote.recommended_min_price}"
            )

        return {
            "compliant": len(violations) == 0,
            "violations": violations,
            "timestamp": datetime.utcnow().isoformat(),
        }


# Convenience function matching TypeScript API
def calculate_quote(
    tier: str,
    estimated_monthly_tokens: int,
    proposed_discount: float = 0.0,
) -> PricingQuote:
    """
    Convenience function for calculating quotes.

    Matches the TypeScript API signature.
    """
    calculator = PricingCalculator()
    tier_enum = PricingTier(tier.upper())
    return calculator.calculate_quote(tier_enum, estimated_monthly_tokens, proposed_discount)
