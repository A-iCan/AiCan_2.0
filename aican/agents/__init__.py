"""
AiCan 2.0 Agents Package

This package provides base contracts and implementations for agents.
"""

from .base import (
    BaseAgent,
    SimpleAgent,
    Message,
    ToolInvocation,
    AgentResponse,
    AgentContext
)

__all__ = [
    "BaseAgent",
    "SimpleAgent", 
    "Message",
    "ToolInvocation",
    "AgentResponse",
    "AgentContext"
]