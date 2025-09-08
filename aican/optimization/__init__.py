"""
AiCan 2.0 Optimization Module

This module provides advanced optimization capabilities for workflow execution,
scheduling, error recovery, and memory management.
"""

from .error_recovery import AdvancedErrorRecovery
from .intelligent_execution_engine import (
    ExecutionTask,
    IntelligentExecutionEngine,
    TaskPriority,
)
from .intelligent_scheduler import (
    IntelligentWorkflowScheduler,
    ResourceCapacity,
    WorkflowSchedulingRequest,
)
from .memory_manager import (
    ConnectionPool,
    MemoryManager,
    initialize_memory_management,
    memory_manager,
)

__all__ = [
    "IntelligentExecutionEngine",
    "ExecutionTask",
    "TaskPriority",
    "IntelligentWorkflowScheduler",
    "ResourceCapacity",
    "WorkflowSchedulingRequest",
    "AdvancedErrorRecovery",
    "MemoryManager",
    "ConnectionPool",
    "memory_manager",
    "initialize_memory_management",
]
