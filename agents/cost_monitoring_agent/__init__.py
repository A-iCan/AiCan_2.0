"""
CostMonitoringAgent (H63): P0 Financial Guardrail for LLM Usage.

This agent enforces budget limits on Vertex AI usage to prevent
cost overruns and justify the Google AI Ultra R&D subscription.
"""

from .cost_monitoring_agent import CostMonitoringAgent

__all__ = ["CostMonitoringAgent"]
