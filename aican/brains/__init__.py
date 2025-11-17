"""
AiCan Brains - Domain-Specialized Intelligence Modules

This module contains "brain" implementations - consolidated, domain-specialized
agents that replace multiple overlapping single-purpose agents.

Architecture: Three-Brain Model
- Inbox Brain: Email/inbox processing (consolidates 5 agents)
- Presence Brain: Social media/marketing (consolidates 6 agents) - TODO
- Sales Brain: CRM/leads/pricing (consolidates 7 agents) - TODO

Design Principles (F²S²):
- Fast: P95 latency < 5s
- Safe: Zero security incidents, PII protection
- Simple: Single interface per domain
- Scalable: Async-first, stateless design

Framework: AiCan Dev Scientific Method
Authority: SOP v25.1
Status: Phase 1 - Inbox Brain COMPLETE, others TODO
"""

from aican.brains.inbox_brain import (
    InboxBrain,
    InboxConfig,
    InboxTaskType,
    ActionType,
    EmailAnalysisResult,
    create_inbox_brain,
)

__all__ = [
    "InboxBrain",
    "InboxConfig",
    "InboxTaskType",
    "ActionType",
    "EmailAnalysisResult",
    "create_inbox_brain",
]

__version__ = "0.1.0"  # Phase 1: Inbox Brain only
