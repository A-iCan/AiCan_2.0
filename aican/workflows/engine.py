from __future__ import annotations

import asyncio
import signal
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union
from functools import wraps
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


class RetryableError(Exception):
    """Base exception for errors that should trigger a retry."""
    pass


class NonRetryableError(Exception):
    """Base exception for errors that should not trigger a retry."""
    pass


class TimeoutError(Exception):
    """Raised when an operation times out."""
    pass


class CancellationError(Exception):
    """Raised when an operation is cancelled."""
    pass


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_backoff: bool = True
    jitter: bool = True


@dataclass
class StepConfig:
    """Configuration for a workflow step."""
    timeout: Optional[float] = None
    retry_config: Optional[RetryConfig] = None
    idempotent: bool = True
    checkpoint_key: Optional[str] = None


class WorkflowContext:
    """Context for workflow execution."""
    
    def __init__(self, workflow_id: str):
        self.workflow_id = workflow_id
        self.variables: Dict[str, Any] = {}
        self.cancelled = False
        self._signal_handlers_installed = False
    
    def set_variable(self, key: str, value: Any) -> None:
        """Set a context variable."""
        self.variables[key] = value
    
    def get_variable(self, key: str, default: Any = None) -> Any:
        """Get a context variable."""
        return self.variables.get(key, default)
    
    def cancel(self) -> None:
        """Cancel the workflow."""
        self.cancelled = True
    
    def check_cancelled(self) -> None:
        """Check if workflow is cancelled and raise exception if so."""
        if self.cancelled:
            raise CancellationError("Workflow was cancelled")
    
    def install_signal_handlers(self) -> None:
        """Install signal handlers for graceful cancellation."""
        if self._signal_handlers_installed:
            return
        
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, cancelling workflow {self.workflow_id}")
            self.cancel()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        self._signal_handlers_installed = True


def retryable(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_backoff: bool = True,
    jitter: bool = True
):
    """Decorator to make a function retryable."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                exponential_backoff=exponential_backoff,
                jitter=jitter
            )
            return await _retry_with_config(func, config, *args, **kwargs)
        return wrapper
    return decorator


async def _retry_with_config(func: Callable, config: RetryConfig, *args, **kwargs) -> Any:
    """Execute a function with retry logic."""
    import random
    
    last_exception = None
    
    for attempt in range(config.max_attempts):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except NonRetryableError:
            # Don't retry non-retryable errors
            raise
        except Exception as e:
            last_exception = e
            
            if attempt == config.max_attempts - 1:
                # Last attempt, re-raise the exception
                break
            
            # Calculate delay
            delay = config.base_delay
            if config.exponential_backoff:
                delay = config.base_delay * (2 ** attempt)
            
            delay = min(delay, config.max_delay)
            
            if config.jitter:
                delay = delay * (0.5 + random.random() * 0.5)
            
            logger.warning(
                f"Attempt {attempt + 1}/{config.max_attempts} failed: {e}. "
                f"Retrying in {delay:.2f}s"
            )
            
            await asyncio.sleep(delay)
    
    # If we get here, all attempts failed
    raise last_exception


async def run_step(
    step_func: Callable[..., T],
    context: WorkflowContext,
    config: StepConfig,
    *args,
    **kwargs
) -> T:
    """Run a single workflow step with timeout, retry, and checkpoint support."""
    context.check_cancelled()
    
    step_id = config.checkpoint_key or f"step_{id(step_func)}"
    
    # Check if we have a checkpoint for this step and it's idempotent
    checkpoint_store = kwargs.pop('checkpoint_store', None)
    if config.idempotent and checkpoint_store:
        checkpoint = await checkpoint_store.load_checkpoint(step_id)
        if checkpoint is not None:
            logger.info(f"Resuming from checkpoint for step {step_id}")
            return checkpoint
    
    # Execute the step with optional timeout
    async def execute_step():
        if config.retry_config:
            return await _retry_with_config(step_func, config.retry_config, *args, **kwargs)
        else:
            if asyncio.iscoroutinefunction(step_func):
                return await step_func(*args, **kwargs)
            else:
                return step_func(*args, **kwargs)
    
    try:
        if config.timeout:
            result = await asyncio.wait_for(execute_step(), timeout=config.timeout)
        else:
            result = await execute_step()
        
        # Save checkpoint if configured
        if config.idempotent and checkpoint_store:
            await checkpoint_store.save_checkpoint(step_id, result)
        
        return result
        
    except asyncio.TimeoutError:
        raise TimeoutError(f"Step {step_id} timed out after {config.timeout}s")


class WorkflowEngine:
    """Engine for executing workflows with reliability features."""
    
    def __init__(self, checkpoint_store=None):
        self.checkpoint_store = checkpoint_store
        self.active_workflows: Dict[str, WorkflowContext] = {}
    
    async def execute_workflow(
        self,
        workflow_id: str,
        steps: List[tuple[Callable, StepConfig]],
        context_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a workflow with the given steps."""
        context = WorkflowContext(workflow_id)
        context.install_signal_handlers()
        
        if context_data:
            context.variables.update(context_data)
        
        self.active_workflows[workflow_id] = context
        
        try:
            results = {}
            
            for i, (step_func, step_config) in enumerate(steps):
                step_name = step_config.checkpoint_key or f"step_{i}"
                
                logger.info(f"Executing step {step_name} in workflow {workflow_id}")
                
                try:
                    result = await run_step(
                        step_func,
                        context,
                        step_config,
                        checkpoint_store=self.checkpoint_store
                    )
                    results[step_name] = result
                    context.set_variable(f"result_{step_name}", result)
                    
                except Exception as e:
                    logger.error(f"Step {step_name} failed in workflow {workflow_id}: {e}")
                    raise
            
            logger.info(f"Workflow {workflow_id} completed successfully")
            return results
            
        finally:
            if workflow_id in self.active_workflows:
                del self.active_workflows[workflow_id]
    
    async def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel a running workflow."""
        if workflow_id in self.active_workflows:
            self.active_workflows[workflow_id].cancel()
            return True
        return False
    
    def get_active_workflows(self) -> List[str]:
        """Get list of active workflow IDs."""
        return list(self.active_workflows.keys())


# Example usage functions for testing

async def example_flaky_step() -> str:
    """Example step that sometimes fails."""
    import random
    if random.random() < 0.7:  # 70% chance of failure
        raise RetryableError("Simulated transient failure")
    return "success"


async def example_slow_step() -> str:
    """Example step that takes some time."""
    await asyncio.sleep(2)
    return "completed"


async def example_timeout_step() -> str:
    """Example step that times out."""
    await asyncio.sleep(10)  # This will timeout if timeout < 10s
    return "too slow"