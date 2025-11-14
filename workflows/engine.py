from __future__ import annotations

import asyncio
import signal
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional, TypeVar, Union
from enum import Enum
import uuid
from datetime import datetime, timedelta
import logging

from observability.logging import get_logger, log_workflow_event
from observability.metrics import track_step, WORKFLOW_STATUS
from memory.base import CheckpointStore, InMemoryCheckpointStore

T = TypeVar("T")


class WorkflowStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class RetryableError(Exception):
    """Base exception for retryable errors."""
    pass


class NonRetryableError(Exception):
    """Base exception for non-retryable errors."""
    pass


@dataclass
class WorkflowContext:
    """Context for workflow execution."""
    workflow_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    metadata: Dict[str, Any] = None
    checkpoint_store: Optional[CheckpointStore] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.checkpoint_store is None:
            self.checkpoint_store = InMemoryCheckpointStore()


@dataclass
class StepConfig:
    """Configuration for workflow step."""
    name: str
    func: Callable[..., Awaitable[Any]]
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    timeout_seconds: float = 300.0
    idempotent: bool = False
    checkpoint_enabled: bool = True


class WorkflowEngine:
    """Production-grade workflow engine with retries, timeouts, and checkpoints."""
    
    def __init__(
        self,
        default_timeout_seconds: float = 300.0,
        default_max_retries: int = 3,
        checkpoint_store: Optional[CheckpointStore] = None,
    ):
        self.default_timeout_seconds = default_timeout_seconds
        self.default_max_retries = default_max_retries
        self.checkpoint_store = checkpoint_store or InMemoryCheckpointStore()
        self.logger = get_logger("workflow_engine")
        self._running_workflows: Dict[str, asyncio.Task] = {}
        self._cancelled = False
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum: int, frame) -> None:
            self.logger.info("Received shutdown signal", signal=signum)
            self._cancelled = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def execute_workflow(
        self,
        steps: List[StepConfig],
        context: WorkflowContext,
        resume_from_checkpoint: bool = True,
    ) -> Any:
        """Execute workflow with retries, timeouts, and checkpoints."""
        workflow_id = context.workflow_id
        start_time = datetime.utcnow()
        
        self.logger.info(
            "Starting workflow execution",
            workflow_id=workflow_id,
            steps_count=len(steps),
            resume_from_checkpoint=resume_from_checkpoint,
        )
        
        WORKFLOW_STATUS.labels(status="started").inc()
        log_workflow_event(workflow_id, "workflow_start", "started", steps_count=len(steps))
        
        try:
            # Find resume point if checkpoint resume is enabled
            start_step_idx = 0
            if resume_from_checkpoint:
                start_step_idx = await self._find_resume_point(steps, context)
            
            # Execute steps
            last_result = None
            for step_idx in range(start_step_idx, len(steps)):
                if self._cancelled:
                    raise asyncio.CancelledError("Workflow cancelled")
                
                step = steps[step_idx]
                step_id = f"step_{step_idx}_{step.name}"
                
                # Check for existing checkpoint
                if step.checkpoint_enabled and step.idempotent:
                    checkpoint_result = await context.checkpoint_store.load_checkpoint(
                        workflow_id, step_id
                    )
                    if checkpoint_result is not None:
                        self.logger.info(
                            "Resuming from checkpoint",
                            workflow_id=workflow_id,
                            step_id=step_id,
                        )
                        last_result = checkpoint_result
                        continue
                
                # Execute step
                last_result = await self._execute_step(
                    step, step_id, context, last_result
                )
                
                # Save checkpoint
                if step.checkpoint_enabled:
                    await context.checkpoint_store.save_checkpoint(
                        workflow_id, step_id, last_result
                    )
            
            # Workflow completed successfully
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            self.logger.info(
                "Workflow completed successfully",
                workflow_id=workflow_id,
                execution_time_seconds=execution_time,
            )
            
            WORKFLOW_STATUS.labels(status="completed").inc()
            log_workflow_event(
                workflow_id, "workflow_complete", "completed",
                execution_time_seconds=execution_time
            )
            
            return last_result
            
        except asyncio.CancelledError:
            WORKFLOW_STATUS.labels(status="cancelled").inc()
            log_workflow_event(workflow_id, "workflow_cancel", "cancelled")
            raise
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            self.logger.error(
                "Workflow failed",
                workflow_id=workflow_id,
                error=str(e),
                execution_time_seconds=execution_time,
            )
            
            WORKFLOW_STATUS.labels(status="failed").inc()
            log_workflow_event(
                workflow_id, "workflow_error", "failed",
                error=str(e), execution_time_seconds=execution_time
            )
            raise
        finally:
            # Cleanup
            if workflow_id in self._running_workflows:
                del self._running_workflows[workflow_id]
    
    async def _execute_step(
        self,
        step: StepConfig,
        step_id: str,
        context: WorkflowContext,
        previous_result: Any,
    ) -> Any:
        """Execute a single workflow step with retries and timeout."""
        workflow_id = context.workflow_id
        
        self.logger.info(
            "Executing step",
            workflow_id=workflow_id,
            step_id=step_id,
            step_name=step.name,
        )
        
        log_workflow_event(
            workflow_id, step_id, "step_start",
            step_name=step.name
        )
        
        last_error = None
        for attempt in range(step.max_retries + 1):
            try:
                start_time = time.time()
                
                # Execute with timeout
                result = await asyncio.wait_for(
                    step.func(context, previous_result),
                    timeout=step.timeout_seconds
                )
                
                execution_time = time.time() - start_time
                self.logger.info(
                    "Step completed successfully",
                    workflow_id=workflow_id,
                    step_id=step_id,
                    attempt=attempt + 1,
                    execution_time_seconds=execution_time,
                )
                
                log_workflow_event(
                    workflow_id, step_id, "step_complete",
                    attempt=attempt + 1,
                    execution_time_seconds=execution_time
                )
                
                return result
                
            except asyncio.TimeoutError:
                last_error = NonRetryableError(f"Step '{step.name}' timed out after {step.timeout_seconds} seconds")
                break
            except NonRetryableError:
                raise  # Don't retry non-retryable errors
            except RetryableError as e:
                last_error = e
            except Exception as e:
                # Treat unknown exceptions as retryable
                last_error = RetryableError(f"Step '{step.name}' failed: {str(e)}")
            
            # Log retry attempt
            if attempt < step.max_retries:
                retry_delay = step.retry_delay_seconds * (2 ** attempt)  # Exponential backoff
                self.logger.warning(
                    "Step failed, retrying",
                    workflow_id=workflow_id,
                    step_id=step_id,
                    attempt=attempt + 1,
                    max_retries=step.max_retries,
                    retry_delay_seconds=retry_delay,
                    error=str(last_error),
                )
                
                await asyncio.sleep(retry_delay)
        
        # All retries exhausted
        self.logger.error(
            "Step failed after all retries",
            workflow_id=workflow_id,
            step_id=step_id,
            max_retries=step.max_retries,
            error=str(last_error),
        )
        
        log_workflow_event(
            workflow_id, step_id, "step_failed",
            max_retries=step.max_retries,
            error=str(last_error)
        )
        
        if last_error:
            raise last_error
        else:
            raise RuntimeError(f"Step '{step.name}' failed after {step.max_retries + 1} attempts")
    
    async def _find_resume_point(
        self,
        steps: List[StepConfig],
        context: WorkflowContext,
    ) -> int:
        """Find the resume point from checkpoints."""
        checkpoints = await context.checkpoint_store.list_checkpoints(context.workflow_id)
        
        # Find the last completed step
        last_completed_idx = -1
        for step_idx, step in enumerate(steps):
            step_id = f"step_{step_idx}_{step.name}"
            if step_id in checkpoints:
                last_completed_idx = step_idx
        
        return last_completed_idx + 1
    
    async def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel a running workflow."""
        if workflow_id in self._running_workflows:
            task = self._running_workflows[workflow_id]
            task.cancel()
            return True
        return False
    
    async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get workflow status."""
        if workflow_id in self._running_workflows:
            task = self._running_workflows[workflow_id]
            if task.done():
                status = WorkflowStatus.COMPLETED if not task.exception() else WorkflowStatus.FAILED
            else:
                status = WorkflowStatus.RUNNING
        else:
            status = WorkflowStatus.PENDING
        
        return {
            "workflow_id": workflow_id,
            "status": status.value,
            "timestamp": datetime.utcnow().isoformat(),
        }


# Utility functions
def retryable(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
    """Decorator to mark a function as retryable on failure."""
    async def wrapper(*args, **kwargs) -> T:
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            raise RetryableError(str(e)) from e
    return wrapper


async def run_step(
    step_name: str,
    func: Callable[..., Awaitable[T]],
    context: WorkflowContext,
    previous_result: Any = None,
    **kwargs
) -> T:
    """Run a single step with observability."""
    with track_step(step_name):
        return await func(context, previous_result, **kwargs)