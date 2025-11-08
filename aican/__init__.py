"""
AiCan Agent System

A production-ready multi-agent orchestration system implementing
research-backed patterns from industry leaders.
"""

__version__ = "0.1.0"
__author__ = "AiCan Team"

# Import core modules with graceful error handling for testing
try:
    from aican.agents.registry import AGENT_REGISTRY, create_agent
    from aican.orchestrator.core import AiCanOrchestrator
    from aican.state.models import AiCanAgentState, create_initial_state
except ImportError:
    # Allow imports to fail gracefully for testing and development
    pass

__all__ = [
    "AiCanOrchestrator",
    "AiCanAgentState",
    "create_initial_state",
    "create_agent",
    "AGENT_REGISTRY",
]
