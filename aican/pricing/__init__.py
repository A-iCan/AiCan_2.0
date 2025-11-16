"""
Pricing module for AiCan monetization

Provides pricing calculation with mandatory 40% gross margin guardrail.
"""

from .calculator import (
    PricingCalculator,
    PricingQuote,
    PricingTier,
    PricingTierConfig,
    PricingQuoteDetails,
    GROSS_MARGIN_FLOOR,
    PRICING_TIERS,
    calculate_quote,
)

__all__ = [
    "PricingCalculator",
    "PricingQuote",
    "PricingTier",
    "PricingTierConfig",
    "PricingQuoteDetails",
    "GROSS_MARGIN_FLOOR",
    "PRICING_TIERS",
    "calculate_quote",
]
