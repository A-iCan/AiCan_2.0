"""MergeProof Landing Page - Customer Discovery Route

Sales strategy: Before building intake form, discover actual customer demand
via landing page + email outreach.
"""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/mergeproof", tags=["mergeproof"])


class ContactRequest(BaseModel):
    """Simple contact form for interested parties"""
    name: str
    email: str
    company: str
    message: str


@router.get("/landing")
async def landing_page():
    """Landing page showing MergeProof audit service.
    
    This is the customer discovery page - before they reach checkout,
    they need to know the service exists and understand what it does.
    """
    return {
        "service": "MergeProof Code Audit",
        "description": "Professional code audits for software quality assurance",
        "pricing": {
            "standard": "$1,500 (5-7 business days)",
            "rush": "$2,500 (2-3 business days)"
        },
        "features": [
            "Comprehensive code review",
            "Security vulnerability detection",
            "Performance optimization suggestions",
            "Architecture assessment",
            "Detailed report with recommendations"
        ],
        "ideal_for": [
            "Teams wanting external code review",
            "Pre-launch security assessment",
            "Architecture validation",
            "Technical due diligence"
        ],
        "process": [
            "1. Contact us with project details",
            "2. Schedule audit window",
            "3. Provide code access",
            "4. Receive detailed audit report",
            "5. Implement recommendations"
        ],
        "next_step": "Email contact@mergeproof.io with project details to get started"
    }


@router.post("/contact")
async def contact_form(request: ContactRequest):
    """Customer inquiry form.
    
    This allows prospects to express interest without requiring payment.
    Sales strategy: respond to each inquiry within 24 hours.
    """
    return {
        "status": "submitted",
        "message": f"Thanks {request.name}! We'll review your inquiry and contact you at {request.email} within 24 hours.",
        "inquiry_id": f"INQ-{request.email.split('@')[0].upper()}"
    }


@router.get("/pricing")
async def pricing_page():
    """Pricing and audit scope information"""
    return {
        "standard_audit": {
            "price": "$1,500",
            "timeline": "5-7 business days",
            "includes": [
                "Code structure analysis",
                "Security review",
                "Performance suggestions",
                "Written report"
            ]
        },
        "rush_audit": {
            "price": "$2,500",
            "timeline": "2-3 business days",
            "includes": [
                "All standard features",
                "Priority scheduling",
                "Follow-up call with lead auditor"
            ]
        },
        "custom": {
            "price": "Quote required",
            "timeline": "Negotiable",
            "for": "Large codebases, specialized requirements"
        }
    }
