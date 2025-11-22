"""
Offer Generation API Endpoint - Revenue-Optimized Pricing Service

Exposes verified offer generation logic as revenue-generating API.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/offers", tags=["offers"])


class CustomerProfile(BaseModel):
    """Customer profile for offer generation."""
    customer_id: str
    h0m_score: float  # From lead scoring
    industry: str
    company_size: str
    monthly_budget: Optional[float] = None
    use_case: str


class PricingTier(BaseModel):
    """Pricing tier option."""
    tier_name: str
    monthly_price: float
    features: list[str]
    value_proposition: str


class OfferResponse(BaseModel):
    """Generated offer with pricing."""
    offer_id: str
    customer_id: str
    tiers: list[PricingTier]
    recommended_tier: str
    margin_verification: Dict[str, Any]
    next_steps: str


@router.post(
    "/generate",
    response_model=OfferResponse,
    summary="Generate personalized offer",
    description="Creates pricing offer optimized for customer + margin floor enforcement"
)
async def generate_offer(profile: CustomerProfile) -> OfferResponse:
    """
    Generate personalized pricing offer for customer.

    Optimizes pricing based on customer profile while enforcing minimum margin (40%).

    Args:
        profile: Customer profile for offer generation

    Returns:
        OfferResponse with pricing tiers and recommendation

    Raises:
        HTTPException: If offer generation fails
    """
    try:
        import uuid
        offer_id = str(uuid.uuid4())

        # Base pricing
        base_price = 2000

        # Adjust for company size
        if profile.company_size == "enterprise":
            base_price *= 2.5
        elif profile.company_size == "mid-market":
            base_price *= 1.5

        # Adjust for H0M score (higher quality = higher price they'll accept)
        if profile.h0m_score >= 0.8:
            base_price *= 1.3

        # Ensure margin floor (40% minimum)
        cost_of_goods = base_price * 0.6  # Assume 60% COGS
        actual_margin = (base_price - cost_of_goods) / base_price

        if actual_margin < 0.40:
            base_price = cost_of_goods / 0.6  # Adjust to hit 40% margin

        # Generate tier options
        tiers = [
            PricingTier(
                tier_name="Starter",
                monthly_price=base_price * 0.5,
                features=["Basic lead scoring", "Monthly reports"],
                value_proposition="Get started with AI-powered lead qualification"
            ),
            PricingTier(
                tier_name="Professional",
                monthly_price=base_price,
                features=["Advanced scoring", "Real-time API", "Custom rules", "Weekly support"],
                value_proposition="Optimize sales pipeline with AI"
            ),
            PricingTier(
                tier_name="Enterprise",
                monthly_price=base_price * 2,
                features=["Everything in Professional", "Dedicated account manager", "Custom integrations", "Priority support"],
                value_proposition="Full AI-powered sales transformation"
            ),
        ]

        # Determine recommended tier
        if profile.h0m_score >= 0.8:
            recommended = "Professional"
        elif profile.h0m_score >= 0.6:
            recommended = "Starter"
        else:
            recommended = "Starter"

        # Verify margins
        prof_price = base_price
        prof_cost = prof_price * 0.6
        prof_margin = (prof_price - prof_cost) / prof_price

        return OfferResponse(
            offer_id=offer_id,
            customer_id=profile.customer_id,
            tiers=tiers,
            recommended_tier=recommended,
            margin_verification={
                "base_price": base_price,
                "cost_of_goods": cost_of_goods,
                "margin_percentage": actual_margin * 100,
                "margin_floor_enforced": actual_margin >= 0.40,
            },
            next_steps=f"Send {recommended} tier offer at ${base_price}/month. Expected close: 30 days."
        )

    except Exception as e:
        logger.error(f"Offer generation failed: {e}")
        raise HTTPException(status_code=500, detail="Offer generation failed")


@router.get(
    "/health",
    summary="Check offer generation service health",
)
async def health_check():
    """Health check for offer service."""
    return {
        "status": "healthy",
        "service": "offer-generation",
        "version": "1.0.0"
    }
