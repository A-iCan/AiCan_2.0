"""
Agent Orchestration Module

Implements industry best practices from:
- Anthropic: Orchestrator-worker pattern (90.2% performance improvement)
- Google/AWS/Microsoft: OpenTelemetry observability
- Salesforce: Trust Layer integration

Note: Lazy imports to avoid dependency issues.
Use direct imports for specific components:
  from aican.orchestration.cg_coordination_agent import CGCoordinationAgent
  from aican.orchestration.orchestrator import AgentOrchestrator (requires pydantic)
"""

# Lazy imports - only load when explicitly requested
def get_orchestrator():
    """Get AgentOrchestrator (requires pydantic dependency)."""
    from aican.orchestration.orchestrator import AgentOrchestrator
    return AgentOrchestrator

def get_cg_coordinator():
    """Get CGCoordinationAgent (standalone, no heavy dependencies)."""
    from aican.orchestration.cg_coordination_agent import CGCoordinationAgent
    return CGCoordinationAgent

__all__ = [
    "get_orchestrator",
    "get_cg_coordinator",
]
