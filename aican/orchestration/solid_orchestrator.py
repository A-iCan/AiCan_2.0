"""
Refactored workflow orchestrator following SOLID principles.

This module demonstrates proper dependency injection and separation of concerns,
replacing the monolithic WorkflowEngine with a well-structured system.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ..approval.approval_manager import ApprovalManager
from ..core.interfaces import (
    IApprovalManager,
    ITaskHandlerRegistry,
    IWorkflowExecutor,
    IWorkflowRepository,
    WorkflowStatus,
)
from ..execution.task_handlers import (
    ApiCallHandler,
    ConditionalHandler,
    PythonScriptHandler,
    ShellCommandHandler,
    WaitHandler,
)
from ..execution.task_registry import TaskHandlerRegistry
from ..execution.workflow_executor import WorkflowExecutor
from ..persistence.workflow_repository import SqliteWorkflowRepository


class SOLIDWorkflowOrchestrator:
    """
    Main orchestrator class following SOLID principles.

    Uses dependency injection to manage components and promote loose coupling.
    Each component has a single responsibility and can be easily tested/mocked.
    """

    def __init__(
        self,
        repository: Optional[IWorkflowRepository] = None,
        task_registry: Optional[ITaskHandlerRegistry] = None,
        approval_manager: Optional[IApprovalManager] = None,
        executor: Optional[IWorkflowExecutor] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """Initialize orchestrator with dependency injection."""
        self.config = config or {}
        self.logger = logging.getLogger(__name__)

        # Initialize components with dependency injection
        self.repository = repository or SqliteWorkflowRepository(
            self.config.get("database_path", "aican_workflows.db")
        )

        self.task_registry = task_registry or TaskHandlerRegistry()

        self.approval_manager = approval_manager or ApprovalManager(
            self.config.get("tu_agent_integration")
        )

        self.executor = executor or WorkflowExecutor(
            self.repository,
            self.task_registry,
            self.approval_manager,
            self.config.get("event_publisher"),
        )

        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the orchestrator and register default task handlers."""
        if self._initialized:
            return

        try:
            # Register default task handlers
            await self._register_default_handlers()

            self.logger.info("SOLID Workflow Orchestrator initialized successfully")
            self._initialized = True

        except Exception as e:
            self.logger.error(f"Failed to initialize orchestrator: {e}")
            raise

    async def _register_default_handlers(self) -> None:
        """Register default task handlers."""
        handlers = [
            ("shell_command", ShellCommandHandler()),
            ("python_script", PythonScriptHandler()),
            ("wait", WaitHandler()),
            ("api_call", ApiCallHandler()),
            ("conditional", ConditionalHandler()),
        ]

        for task_type, handler in handlers:
            await self.task_registry.register_handler(task_type, handler)

        self.logger.info("Registered default task handlers")

    async def create_workflow(self, workflow_definition: Dict[str, Any]) -> str:
        """Create a new workflow from definition."""
        if not self._initialized:
            await self.initialize()

        # Ensure workflow has required fields
        if "id" not in workflow_definition:
            workflow_definition["id"] = str(uuid4())

        if "created_at" not in workflow_definition:
            workflow_definition["created_at"] = datetime.now().isoformat()

        workflow_definition["updated_at"] = datetime.now().isoformat()

        # Validate workflow definition
        validation_errors = await self._validate_workflow(workflow_definition)
        if validation_errors:
            raise ValueError(
                f"Workflow validation failed: {', '.join(validation_errors)}"
            )

        # Save workflow
        workflow_id = await self.repository.save_workflow(workflow_definition)

        self.logger.info(f"Created workflow {workflow_id}")
        return workflow_id

    async def start_workflow_execution(
        self, workflow_id: str, context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Start a new workflow execution."""
        if not self._initialized:
            await self.initialize()

        # Get workflow definition
        workflow_data = await self.repository.get_workflow(workflow_id)
        if not workflow_data:
            raise ValueError(f"Workflow {workflow_id} not found")

        # Create execution record
        execution_id = str(uuid4())
        execution_data = {
            "id": execution_id,
            "workflow_id": workflow_id,
            "status": WorkflowStatus.PENDING.value,
            "created_at": datetime.now().isoformat(),
            "context": context or {},
            "approval_status": "pending",
        }

        # Handle approval if required
        if workflow_data.get("requires_approval", False):
            approval_id = await self.approval_manager.request_approval(
                workflow_id,
                execution_id,
                {
                    "workflow_name": workflow_data.get("name", "Unnamed"),
                    "description": workflow_data.get("description", ""),
                    "context": context or {},
                },
            )
            execution_data["approval_id"] = approval_id

            # Check if auto-approval is enabled for this workflow
            if workflow_data.get("auto_approve", False):
                await self.approval_manager.auto_approve(
                    approval_id, "Auto-approved workflow"
                )
                execution_data["approval_status"] = "auto_approved"
        else:
            execution_data["approval_status"] = "not_required"

        # Save execution
        await self.repository.save_execution(execution_data)

        # Start execution if approved or approval not required
        if execution_data["approval_status"] in ["auto_approved", "not_required"]:
            # Start execution asynchronously
            asyncio.create_task(
                self.executor.execute_workflow(workflow_id, execution_id, context)
            )

        self.logger.info(f"Started workflow execution {execution_id}")
        return execution_id

    async def approve_workflow_execution(
        self, execution_id: str, approver: str, comments: Optional[str] = None
    ) -> bool:
        """Approve a pending workflow execution."""
        execution_data = await self.repository.get_execution(execution_id)
        if not execution_data:
            return False

        approval_id = execution_data.get("approval_id")
        if not approval_id:
            return False

        # Approve the execution
        success = await self.approval_manager.approve(approval_id, approver, comments)
        if success:
            # Update execution status
            execution_data["approval_status"] = "approved"
            execution_data["approved_by"] = approver
            execution_data["approved_at"] = datetime.now().isoformat()
            await self.repository.save_execution(execution_data)

            # Start execution
            asyncio.create_task(
                self.executor.execute_workflow(
                    execution_data["workflow_id"],
                    execution_id,
                    execution_data.get("context", {}),
                )
            )

        return success

    async def reject_workflow_execution(
        self, execution_id: str, approver: str, reason: str
    ) -> bool:
        """Reject a pending workflow execution."""
        execution_data = await self.repository.get_execution(execution_id)
        if not execution_data:
            return False

        approval_id = execution_data.get("approval_id")
        if not approval_id:
            return False

        # Reject the execution
        success = await self.approval_manager.reject(approval_id, approver, reason)
        if success:
            # Update execution status
            execution_data["approval_status"] = "rejected"
            execution_data["status"] = WorkflowStatus.CANCELLED.value
            execution_data["rejected_by"] = approver
            execution_data["rejection_reason"] = reason
            execution_data["completed_at"] = datetime.now().isoformat()
            await self.repository.save_execution(execution_data)

        return success

    async def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow definition."""
        return await self.repository.get_workflow(workflow_id)

    async def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows."""
        return await self.repository.list_workflows()

    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get execution details."""
        return await self.repository.get_execution(execution_id)

    async def list_executions(
        self, workflow_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List executions."""
        return await self.repository.list_executions(workflow_id)

    async def pause_execution(self, execution_id: str) -> bool:
        """Pause a running execution."""
        return await self.executor.pause_execution(execution_id)

    async def resume_execution(self, execution_id: str) -> bool:
        """Resume a paused execution."""
        return await self.executor.resume_execution(execution_id)

    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel an execution."""
        return await self.executor.cancel_execution(execution_id)

    async def register_task_handler(self, task_type: str, handler) -> None:
        """Register a custom task handler."""
        await self.task_registry.register_handler(task_type, handler)

    async def get_supported_task_types(self) -> List[str]:
        """Get list of supported task types."""
        return await self.task_registry.list_supported_types()

    async def _validate_workflow(
        self, workflow_definition: Dict[str, Any]
    ) -> List[str]:
        """Validate workflow definition."""
        errors = []

        # Check required fields
        required_fields = ["id", "name"]
        for field in required_fields:
            if field not in workflow_definition:
                errors.append(f"Missing required field: {field}")

        # Validate tasks
        tasks = workflow_definition.get("tasks", [])
        for i, task in enumerate(tasks):
            if "type" not in task:
                errors.append(f"Task {i}: Missing task type")
                continue

            task_type = task["type"]
            handler = await self.task_registry.get_handler(task_type)
            if not handler:
                errors.append(f"Task {i}: Unsupported task type '{task_type}'")
                continue

            # Validate task parameters
            task_errors = await handler.validate(task)
            for error in task_errors:
                errors.append(f"Task {i}: {error}")

        return errors

    async def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status."""
        return {
            "initialized": self._initialized,
            "supported_task_types": await self.get_supported_task_types(),
            "pending_approvals": len(
                await self.approval_manager.list_pending_approvals()
            ),
            "approval_counts": self.approval_manager.get_approval_count(),
            "handler_count": self.task_registry.get_handler_count(),
        }
