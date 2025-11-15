"""Sales Agent Tools: Production-grade integrations for CRM, lead scoring, and analytics."""

from agents.sales_agent.tools.crm_connector import CRMConnector, Lead, ActivityLog
from agents.sales_agent.tools.lead_scorer import LeadScorer, LeadScore

__all__ = ["CRMConnector", "Lead", "ActivityLog", "LeadScorer", "LeadScore"]
