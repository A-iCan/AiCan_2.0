"""Agents module for AiCan Agent System"""

from aican.agents.specialized import (
    BaseSpecializedAgent,
    ResearchAgent,
    CodeAgent,
    DataAgent,
    TestingAgent,
    DeploymentAgent,
    MonitoringAgent
)
from aican.agents.email_agent import EmailAgent
from aican.agents.registry import AGENT_REGISTRY, create_agent

__all__ = [
    "BaseSpecializedAgent",
    "ResearchAgent",
    "CodeAgent",
    "DataAgent",
    "TestingAgent",
    "DeploymentAgent",
    "MonitoringAgent",
    "EmailAgent",
    "AGENT_REGISTRY",
    "create_agent"
]