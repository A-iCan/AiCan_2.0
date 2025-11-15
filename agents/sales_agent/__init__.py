"""
SalesAgent: AI-powered sales automation for H60/H61 experiments.

This agent implements:
- H60: Sales & Pricing Agent for Revenue Optimization
- H61: Lead Scoring with Subscription Token Model Validation
"""

from agents.sales_agent.tools.lead_scorer import LeadScorer

__all__ = ["LeadScorer"]
