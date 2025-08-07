"""Core interfaces and abstractions for AiCan system."""

from .interfaces import (
    IApprovalManager,
    IConfigurationManager,
    IEventPublisher,
    ITaskHandler,
    ITaskHandlerRegistry,
    IWorkflowExecutor,
    IWorkflowRepository,
    TaskStatus,
    WorkflowStatus,
)

__all__ = [
    "IApprovalManager",
    "IConfigurationManager", 
    "IEventPublisher",
    "ITaskHandler",
    "ITaskHandlerRegistry",
    "IWorkflowExecutor",
    "IWorkflowRepository",
    "TaskStatus",
    "WorkflowStatus",
]