"""
AiCan 2.0 Optimization Module

This module provides advanced optimization capabilities for workflow execution,
scheduling, and error recovery.
"""

from .intelligent_execution_engine import IntelligentExecutionEngine, ExecutionTask, TaskPriority
from .intelligent_scheduler import IntelligentWorkflowScheduler, ResourceCapacity, WorkflowSchedulingRequest
from .error_recovery import AdvancedErrorRecovery

__all__ = [
    'IntelligentExecutionEngine',
    'ExecutionTask', 
    'TaskPriority',
    'IntelligentWorkflowScheduler',
    'ResourceCapacity',
    'WorkflowSchedulingRequest',
    'AdvancedErrorRecovery'
]