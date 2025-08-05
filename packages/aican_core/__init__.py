"""
AiCan Agent System

A production-ready multi-agent orchestration system implementing 
research-backed patterns from industry leaders.
"""

__version__ = "0.1.0"
__author__ = "AiCan Team"

from aican.orchestrator.core import AiCanOrchestrator
from aican.state.models import AiCanAgentState, create_initial_state
from aican.agents.registry import create_agent, AGENT_REGISTRY

__all__ = [
    "AiCanOrchestrator",
    "AiCanAgentState", 
    "create_initial_state",
    "create_agent",
    "AGENT_REGISTRY"
]