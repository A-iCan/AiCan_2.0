"""
Agent Orchestration Module

Implements industry best practices from:
- Anthropic: Orchestrator-worker pattern (90.2% performance improvement)
- Google/AWS/Microsoft: OpenTelemetry observability
- Salesforce: Trust Layer integration
"""

from aican.orchestration.orchestrator import (
    AgentOrchestrator,
    ExecutionPlan,
    SubTask,
    TaskStatus,
)

__all__ = [
    "AgentOrchestrator",
    "ExecutionPlan",
    "SubTask",
    "TaskStatus",
]
