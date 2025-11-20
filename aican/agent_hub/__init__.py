"""
Agent Hub: central event bus & coordination layer for [A]iCan agents.

This package will define:
- AgentEvent schema
- AgentHubClient (Python client)
- BaseAgent class for interface-based agents
"""

from .schema import AgentEvent, EventType, Priority
from .client import AgentHubClient
from .base_agent import BaseAgent

__all__ = ["AgentEvent", "EventType", "Priority", "AgentHubClient", "BaseAgent"]

