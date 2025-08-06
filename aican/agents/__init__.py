"""
AiCan Agent System - Agent Modules

This package contains all specialized agents for the AiCan system,
implementing research-backed patterns for enterprise multi-agent orchestration.

Enhanced with Master Orchestrator Tu Agent for CEO-level task handling.
"""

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

# CEO Orchestrator Modules
from .master_orchestrator_tu import (
    MasterOrchestratorTu,
    CEOTask,
    CEOTaskType,
    TaskPriority,
    DecisionType,
    TuDecision,
    create_master_orchestrator_tu,
    create_ceo_task
)

from .ceo_task_handler import (
    CEOTaskHandler,
    create_ceo_task_handler
)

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
    "create_agent",
    # CEO Orchestrator
    "MasterOrchestratorTu",
    "CEOTask",
    "CEOTaskType",
    "TaskPriority",
    "DecisionType", 
    "TuDecision",
    "create_master_orchestrator_tu",
    "create_ceo_task",
    "CEOTaskHandler",
    "create_ceo_task_handler"
]