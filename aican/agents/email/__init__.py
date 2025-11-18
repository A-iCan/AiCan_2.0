"""
Consolidated Email Agent Package
Production-ready email automation with multi-tenancy support

Consolidates:
- EmailAgent (analysis capabilities)
- GmailProductAgent (Gmail API + ML)
- GmailMVPAgent (billing + usage tracking)

Version: 2.0.0 (2025-11-17)
NNP Score: 0.77 (KEEP - production deployment)
"""

from .gmail_product_agent_v2 import (
    GmailProductAgentV2,
    AgentConfig,
    EmailState,
    EmailCategory,
    Priority,
    ActionType,
    GmailAPIClient,
    WritingStyleAnalyzer,
)

__all__ = [
    "GmailProductAgentV2",
    "AgentConfig",
    "EmailState",
    "EmailCategory",
    "Priority",
    "ActionType",
    "GmailAPIClient",
    "WritingStyleAnalyzer",
]

__version__ = "2.0.0"
