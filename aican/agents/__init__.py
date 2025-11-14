"""
AiCan Agentic System - Production-Ready Autonomous Agents

Complete autonomous agent framework with:
- Persistence (Memory Bank)
- Event-Driven Execution (Autonomous Triggers)
- Multi-Agent Orchestration (Supervisor Pattern)
- Observability (Command Center)
- Hypothesis Testing (BSX Integration)
- Zero-Regression Deployment (Auto-PR System)
"""

# Base classes
# Core infrastructure
from .agent_memory_bank import AgentMemoryBank, Memory, get_memory_bank

# Complete system
from .agentic_system import AgenticSystem

# Agents
from .auto_pr_system import AutoPRSystem, PRMetadata, ValidationCheck, ValidationCheckType
from .autonomous_triggers import (
    AutonomousTriggerEngine,
    FileChangeWatcher,
    TriggerCondition,
    TriggerEvent,
    TriggerRule,
    TriggerType,
)
from .base import (
    AgentCapability,
    AgentContext,
    AgentResponse,
    BaseAgent,
    Message,
    ToolInvocation,
    ToolResult,
)
from .bsx_agent import BSXAgent, BSXMetrics, HypothesisTest
from .claude_sdk_agent import (
    AgentConfig,
    AgentMetrics,
    AgentRole,
    ClaudeOrchestrator,
    ClaudeSDKAgent,
    ToolCallResult,
)
from .command_center import AgentCommandCenter, AgentMetric, GoldenSignals, get_command_center
from .supervisor_orchestrator import Subtask, SupervisorOrchestrator, Task, TaskComplexity

__all__ = [
    # Base classes
    "BaseAgent",
    "AgentContext",
    "Message",
    "ToolInvocation",
    "ToolResult",
    "AgentResponse",
    "AgentCapability",
    # Memory Bank
    "AgentMemoryBank",
    "Memory",
    "get_memory_bank",
    # Autonomous Triggers
    "AutonomousTriggerEngine",
    "TriggerEvent",
    "TriggerRule",
    "TriggerType",
    "TriggerCondition",
    "FileChangeWatcher",
    # Command Center
    "AgentCommandCenter",
    "AgentMetric",
    "GoldenSignals",
    "get_command_center",
    # Agents
    "ClaudeSDKAgent",
    "ClaudeOrchestrator",
    "AgentConfig",
    "AgentMetrics",
    "AgentRole",
    "ToolCallResult",
    "SupervisorOrchestrator",
    "Task",
    "Subtask",
    "TaskComplexity",
    "BSXAgent",
    "HypothesisTest",
    "BSXMetrics",
    "AutoPRSystem",
    "PRMetadata",
    "ValidationCheck",
    "ValidationCheckType",
    # Complete system
    "AgenticSystem",
]
