"""
AiCan 2.0 Optimization Module

This module provides advanced optimization capabilities for workflow execution,
scheduling, error recovery, and memory management.
"""

from .intelligent_execution_engine import (
    IntelligentExecutionEngine,
    ExecutionTask,
    TaskPriority,
)
from .intelligent_scheduler import (
    IntelligentWorkflowScheduler,
    ResourceCapacity,
    WorkflowSchedulingRequest,
)
from .error_recovery import AdvancedErrorRecovery
from .memory_manager import (
    MemoryManager,
    ConnectionPool,
    memory_manager,
    initialize_memory_management,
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
