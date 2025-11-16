"""
H67 Operational Monitoring Agent (P5 Production Health Guardrail)

Implements production-grade monitoring following industry best practices:
- Google SRE: SLI/SLO framework, multi-burn-rate alerting
- OpenTelemetry: Standardized metrics collection
- AWS CloudWatch: Operational health dashboards
- Salesforce: Domain-specific KPIs and alerting

This agent monitors all H59-H66 guardrails and provides comprehensive
operational visibility into the AiCan 2.0 autonomous system.
"""

from .operational_monitoring_agent import OperationalMonitoringAgent

__all__ = ["OperationalMonitoringAgent"]
