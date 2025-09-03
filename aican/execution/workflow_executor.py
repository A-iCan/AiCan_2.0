"""
Workflow executor implementing the core execution logic.

This module coordinates workflow execution using dependency injection
and following SOLID principles for maintainable, testable code.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ..core.interfaces import (
    IApprovalManager,
    ITaskHandlerRegistry,
    IWorkflowExecutor,
    IWorkflowRepository,
    WorkflowStatus,
)


class WorkflowExecutor(IWorkflowExecutor):
    """Executes workflows using injected dependencies."""

    def __init__(
        self,
        repository: IWorkflowRepository,
        task_registry: ITaskHandlerRegistry,
        approval_manager: IApprovalManager,
        event_publisher=None,
    ):
        """Initialize executor with injected dependencies."""
        self.repository = repository
        self.task_registry = task_registry
        self.approval_manager = approval_manager
        self.event_publisher = event_publisher
        self.logger = logging.getLogger(__name__)
        self._running_executions: Dict[str, asyncio.Task] = {}

    async def execute_workflow(
        self,
        workflow_id: str,
        execution_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute a workflow and return execution results."""
        try:
            # Get workflow definition
            workflow_data = await self.repository.get_workflow(workflow_id)
            if not workflow_data:
                raise ValueError(f"Workflow {workflow_id} not found")

            # Get execution data
            execution_data = await self.repository.get_execution(execution_id)
            if not execution_data:
                raise ValueError(f"Execution {execution_id} not found")

            # Check if workflow requires approval
            if workflow_data.get("requires_approval", False):
                approval_status = execution_data.get("approval_status")
                if approval_status != "approved" and approval_status != "auto_approved":
                    raise ValueError(f"Workflow execution {execution_id} not approved")

            # Update execution status
            execution_data["status"] = WorkflowStatus.RUNNING.value
            execution_data["started_at"] = datetime.now().isoformat()
            await self.repository.save_execution(execution_data)

            # Execute workflow tasks
            result = await self._execute_workflow_tasks(
                workflow_data, execution_data, context or {}
            )

            # Update final execution status
            execution_data["status"] = (
                WorkflowStatus.COMPLETED.value
                if result["success"]
                else WorkflowStatus.FAILED.value
            )
            execution_data["completed_at"] = datetime.now().isoformat()
            execution_data["output"] = result
            await self.repository.save_execution(execution_data)

            # Publish completion event
            if self.event_publisher:
                await self.event_publisher.publish_event(
                    "workflow_completed",
                    {
                        "workflow_id": workflow_id,
                        "execution_id": execution_id,
                        "status": execution_data["status"],
                        "result": result,
                    },
                )

            return result

        except Exception as e:
            self.logger.error(f"Workflow execution failed: {e}")

            # Update execution with error
            try:
                execution_data = await self.repository.get_execution(execution_id)
                if execution_data:
                    execution_data["status"] = WorkflowStatus.FAILED.value
                    execution_data["error"] = str(e)
                    execution_data["completed_at"] = datetime.now().isoformat()
                    await self.repository.save_execution(execution_data)
            except Exception as save_error:
                self.logger.error(f"Failed to save error state: {save_error}")

            raise

    async def _execute_workflow_tasks(
        self,
        workflow_data: Dict[str, Any],
        execution_data: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute all tasks in a workflow."""
        tasks = workflow_data.get("tasks", [])
        if not tasks:
            return {"success": True, "message": "No tasks to execute"}

        execution_context = {
            **context,
            "workflow_id": workflow_data["id"],
            "execution_id": execution_data["id"],
        }

        completed_tasks = []
        failed_tasks = []
        task_results = {}

        try:
            for task in tasks:
                task_id = task.get("id", str(uuid4()))
                task_type = task.get("type")

                self.logger.info(f"Executing task {task_id} of type {task_type}")

                # Get handler for task type
                handler = await self.task_registry.get_handler(task_type)
                if not handler:
                    error_msg = f"No handler found for task type: {task_type}"
                    self.logger.error(error_msg)
                    failed_tasks.append(task_id)
                    task_results[task_id] = {"success": False, "error": error_msg}
                    continue

                # Validate task
                validation_errors = await handler.validate(task)
                if validation_errors:
                    error_msg = (
                        f"Task validation failed: {', '.join(validation_errors)}"
                    )
                    self.logger.error(error_msg)
                    failed_tasks.append(task_id)
                    task_results[task_id] = {"success": False, "error": error_msg}
                    continue

                # Execute task
                try:
                    result = await handler.execute(task, execution_context)
                    task_results[task_id] = result

                    if result.get("success", False):
                        completed_tasks.append(task_id)
                        self.logger.info(f"Task {task_id} completed successfully")

                        # Update context with task result if specified
                        if task.get("output_variable"):
                            execution_context[task["output_variable"]] = result
                    else:
                        failed_tasks.append(task_id)
                        self.logger.error(
                            f"Task {task_id} failed: {result.get('error', 'Unknown error')}"
                        )

                        # Check if we should stop on failure
                        if task.get("stop_on_failure", True):
                            break

                except Exception as e:
                    error_msg = f"Task execution error: {str(e)}"
                    self.logger.error(error_msg)
                    failed_tasks.append(task_id)
                    task_results[task_id] = {"success": False, "error": error_msg}

                    if task.get("stop_on_failure", True):
                        break

            # Determine overall success
            success = len(failed_tasks) == 0

            return {
                "success": success,
                "completed_tasks": completed_tasks,
                "failed_tasks": failed_tasks,
                "task_results": task_results,
                "total_tasks": len(tasks),
                "execution_context": execution_context,
            }

        except Exception as e:
            self.logger.error(f"Workflow execution error: {e}")
            return {
                "success": False,
                "error": str(e),
                "completed_tasks": completed_tasks,
                "failed_tasks": failed_tasks,
                "task_results": task_results,
            }

    async def pause_execution(self, execution_id: str) -> bool:
        """Pause a running workflow execution."""
        try:
            execution_data = await self.repository.get_execution(execution_id)
            if not execution_data:
                return False

            if execution_data["status"] != WorkflowStatus.RUNNING.value:
                return False

            execution_data["status"] = WorkflowStatus.PAUSED.value
            await self.repository.save_execution(execution_data)

            # Cancel the running task if it exists
            if execution_id in self._running_executions:
                self._running_executions[execution_id].cancel()
                del self._running_executions[execution_id]

            self.logger.info(f"Paused execution {execution_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to pause execution {execution_id}: {e}")
            return False

    async def resume_execution(self, execution_id: str) -> bool:
        """Resume a paused workflow execution."""
        try:
            execution_data = await self.repository.get_execution(execution_id)
            if not execution_data:
                return False

            if execution_data["status"] != WorkflowStatus.PAUSED.value:
                return False

            # Resume execution
            task = asyncio.create_task(
                self.execute_workflow(
                    execution_data["workflow_id"],
                    execution_id,
                    execution_data.get("context", {}),
                )
            )
            self._running_executions[execution_id] = task

            self.logger.info(f"Resumed execution {execution_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to resume execution {execution_id}: {e}")
            return False

    async def cancel_execution(self, execution_id: str) -> bool:
        """Cancel a workflow execution."""
        try:
            execution_data = await self.repository.get_execution(execution_id)
            if not execution_data:
                return False

            current_status = execution_data.get("status")
            if current_status in [
                WorkflowStatus.COMPLETED.value,
                WorkflowStatus.FAILED.value,
                WorkflowStatus.CANCELLED.value,
            ]:
                return False

            execution_data["status"] = WorkflowStatus.CANCELLED.value
            execution_data["completed_at"] = datetime.now().isoformat()
            await self.repository.save_execution(execution_data)

            # Cancel the running task if it exists
            if execution_id in self._running_executions:
                self._running_executions[execution_id].cancel()
                del self._running_executions[execution_id]

            self.logger.info(f"Cancelled execution {execution_id}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to cancel execution {execution_id}: {e}")
            return False

    async def get_execution_status(self, execution_id: str) -> Optional[WorkflowStatus]:
        """Get current status of workflow execution."""
        try:
            execution_data = await self.repository.get_execution(execution_id)
            if execution_data:
                status_str = execution_data.get("status")
                return WorkflowStatus(status_str) if status_str else None
            return None

        except Exception as e:
            self.logger.error(f"Failed to get execution status {execution_id}: {e}")
            return None

    async def cleanup_completed_executions(self) -> int:
        """Clean up completed executions from memory."""
        cleaned = 0
        execution_ids_to_remove = []

        for execution_id, task in self._running_executions.items():
            if task.done():
                execution_ids_to_remove.append(execution_id)

        for execution_id in execution_ids_to_remove:
            del self._running_executions[execution_id]
            cleaned += 1

        self.logger.info(f"Cleaned up {cleaned} completed executions")
        return cleaned
