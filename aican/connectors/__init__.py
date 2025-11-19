"""Enterprise System Connectors.

Provides standardized connectors for enterprise CRM, ERP, and ITSM systems.

Based on industry best practices from:
- Microsoft Copilot Studio (1,000+ connectors)
- Salesforce Agentforce (external system integration)
- Google Vertex AI (enterprise data integration)

Reference: ENTERPRISE_AI_ASSESSMENT_2025.md § 3.1 Priority 2
"""

from aican.connectors.base import BaseConnector, ConnectorConfig, ConnectorException

__all__ = ["BaseConnector", "ConnectorConfig", "ConnectorException"]
