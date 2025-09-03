"""
Core interfaces and abstractions for AiCan system.

This module defines the fundamental interfaces that promote loose coupling
and follow the Dependency Inversion Principle (DIP).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from enum import Enum


class WorkflowStatus(Enum):
    """Workflow execution status enumeration."""

    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class TaskStatus(Enum):
    """Task execution status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class IWorkflowRepository(ABC):
    """Interface for workflow data persistence following Repository Pattern."""

    @abstractmethod
    async def save_workflow(self, workflow_data: Dict[str, Any]) -> str:
        """Save workflow definition and return workflow ID."""
        pass

    @abstractmethod
    async def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve workflow definition by ID."""
        pass

    @abstractmethod
    async def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflow definitions."""
        pass

    @abstractmethod
    async def delete_workflow(self, workflow_id: str) -> bool:
        """Delete workflow definition."""
        pass

    @abstractmethod
    async def save_execution(self, execution_data: Dict[str, Any]) -> str:
        """Save workflow execution state."""
        pass

    @abstractmethod
    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve workflow execution by ID."""
        pass

    @abstractmethod
    async def list_executions(
        self, workflow_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List workflow executions, optionally filtered by workflow ID."""
        pass


class ITaskHandler(ABC):
    """Interface for handling specific task types."""

    @abstractmethod
    async def can_handle(self, task_type: str) -> bool:
        """Check if this handler can process the given task type."""
        pass

    @abstractmethod
    async def execute(
        self, task_data: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the task and return results."""
        pass

    @abstractmethod
    async def validate(self, task_data: Dict[str, Any]) -> List[str]:
        """Validate task parameters and return error messages if any."""
        pass


class ITaskHandlerRegistry(ABC):
    """Interface for managing task handlers."""

    @abstractmethod
    async def register_handler(self, task_type: str, handler: ITaskHandler) -> None:
        """Register a task handler for a specific task type."""
        pass

    @abstractmethod
    async def get_handler(self, task_type: str) -> Optional[ITaskHandler]:
        """Get handler for a specific task type."""
        pass

    @abstractmethod
    async def list_supported_types(self) -> List[str]:
        """List all supported task types."""
        pass


class IApprovalManager(ABC):
    """Interface for managing workflow approvals."""

    @abstractmethod
    async def request_approval(
        self, workflow_id: str, execution_id: str, request_data: Dict[str, Any]
    ) -> str:
        """Request approval for workflow execution."""
        pass

    @abstractmethod
    async def check_approval_status(self, approval_id: str) -> Dict[str, Any]:
        """Check the status of an approval request."""
        pass

    @abstractmethod
    async def approve(
        self, approval_id: str, approver: str, comments: Optional[str] = None
    ) -> bool:
        """Approve a workflow execution."""
        pass

    @abstractmethod
    async def reject(self, approval_id: str, approver: str, reason: str) -> bool:
        """Reject a workflow execution."""
        pass


class IWorkflowExecutor(ABC):
    """Interface for workflow execution engine."""

    @abstractmethod
    async def execute_workflow(
        self,
        workflow_id: str,
        execution_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute a workflow and return execution results."""
        pass

    @abstractmethod
    async def pause_execution(self, execution_id: str) -> bool:
        """Pause a running workflow execution."""
        pass

    @abstractmethod
    async def resume_execution(self, execution_id: str) -> bool:
        """Resume a paused workflow execution."""
        pass

    @abstractmethod
    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel a workflow execution."""
        pass

    @abstractmethod
    async def get_execution_status(self, execution_id: str) -> Optional[WorkflowStatus]:
        """Get current status of workflow execution."""
        pass


class IEventPublisher(ABC):
    """Interface for publishing workflow events."""

    @abstractmethod
    async def publish_event(self, event_type: str, event_data: Dict[str, Any]) -> None:
        """Publish a workflow event."""
        pass

    @abstractmethod
    async def subscribe(self, event_type: str, callback: Any) -> str:
        """Subscribe to workflow events."""
        pass

    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe from workflow events."""
        pass


class IConfigurationManager(ABC):
    """Interface for managing system configuration."""

    @abstractmethod
    async def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        pass

    @abstractmethod
    async def set_config(self, key: str, value: Any) -> None:
        """Set configuration value."""
        pass

    @abstractmethod
    async def get_all_config(self) -> Dict[str, Any]:
        """Get all configuration values."""
        pass
