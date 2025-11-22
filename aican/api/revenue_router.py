"""
Revenue API Router - P0 Monetization Endpoints

Combines lead scoring and offer generation into unified revenue service.
"""

from fastapi import APIRouter
from aican.api.endpoints import lead_scoring, offers

# Create main revenue router
revenue_router = APIRouter(prefix="", tags=["revenue"])

# Include sub-routers
revenue_router.include_router(lead_scoring.router)
revenue_router.include_router(offers.router)


@revenue_router.get("/health")
async def health_check():
    """Overall revenue service health."""
    return {
        "status": "healthy",
        "service": "revenue-platform",
        "endpoints": [
            "POST /api/v1/leads/score - Score a lead",
            "POST /api/v1/offers/generate - Generate pricing offer",
        ]
    }
