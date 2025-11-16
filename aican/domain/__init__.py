"""
Domain models for AiCan agent system.

This package contains canonical domain models that all agents should use
for consistent data representation across the system.
"""

from .models import LeadRecord, OpportunityRecord, new_lead, new_opportunity

__all__ = [
    "LeadRecord",
    "OpportunityRecord",
    "new_lead",
    "new_opportunity",
]
