import pytest
import asyncio
import time
from aican.workflows.engine import (
    run_step, 
    RetryableError, 
    NonRetryableError,
    TimeoutError,
    CancellationError,
    WorkflowContext,
    WorkflowEngine,
    RetryConfig,
    StepConfig,
    retryable
)
from aican.memory.base import InMemoryCheckpointStore


# Test variables for tracking function calls
call_count = 0


@pytest.fixture
def reset_call_count():
    """Reset the global call count before each test."""
    global call_count
    call_count = 0


@pytest.fixture
def checkpoint_store():
    """Create an in-memory checkpoint store for testing."""
    return InMemoryCheckpointStore()


@pytest.fixture
def workflow_context():
    """Create a workflow context for testing."""
    return WorkflowContext("test-workflow")


async def flaky_function():
    """Function that fails the first few times."""
    global call_count
    call_count += 1
    if call_count < 3:
        raise RetryableError(f"Attempt {call_count} failed")
    return "success"


async def non_retryable_function():
    """Function that raises non-retryable error."""
    raise NonRetryableError("This should not be retried")


async def timeout_function():
    """Function that takes too long."""
    await asyncio.sleep(5)
    return "completed"


async def slow_function():
    """Function that takes some time but completes."""
    await asyncio.sleep(0.1)
    return "slow_result"


async def checkpoint_function(value: str) -> str:
    """Function that can be checkpointed."""
    await asyncio.sleep(0.05)  # Simulate some work
    return f"processed_{value}"


@pytest.mark.asyncio
async def test_retry_success(reset_call_count):
    """Test successful retry after failures."""
    global call_count
    
    @retryable(max_attempts=3, base_delay=0.01)
    async def test_func():
        return await flaky_function()
    
    result = await test_func()
    assert result == "success"
    assert call_count == 3


@pytest.mark.asyncio
async def test_retry_exhausted(reset_call_count):
    """Test retry exhaustion."""
    global call_count
    
    @retryable(max_attempts=2, base_delay=0.01)
    async def test_func():
        return await flaky_function()
    
    with pytest.raises(RetryableError):
        await test_func()
    assert call_count == 2


@pytest.mark.asyncio
async def test_non_retryable_error():
    """Test that non-retryable errors are not retried."""
    @retryable(max_attempts=3, base_delay=0.01)
    async def test_func():
        return await non_retryable_function()
    
    with pytest.raises(NonRetryableError):
        await test_func()


@pytest.mark.asyncio
async def test_step_timeout(workflow_context):
    """Test step timeout functionality."""
    config = StepConfig(timeout=0.1)
    
    with pytest.raises(TimeoutError):
        await run_step(timeout_function, workflow_context, config)


@pytest.mark.asyncio
async def test_step_success(workflow_context):
    """Test successful step execution."""
    config = StepConfig(timeout=1.0)
    
    result = await run_step(slow_function, workflow_context, config)
    assert result == "slow_result"


@pytest.mark.asyncio
async def test_step_with_retry(workflow_context, reset_call_count):
    """Test step execution with retry configuration."""
    retry_config = RetryConfig(max_attempts=3, base_delay=0.01)
    config = StepConfig(retry_config=retry_config)
    
    result = await run_step(flaky_function, workflow_context, config)
    assert result == "success"


@pytest.mark.asyncio
async def test_checkpoint_save_load(workflow_context, checkpoint_store):
    """Test checkpoint saving and loading."""
    config = StepConfig(idempotent=True, checkpoint_key="test_checkpoint")
    
    # First execution - should run and save checkpoint
    result1 = await run_step(
        checkpoint_function, 
        workflow_context, 
        config, 
        "input1",
        checkpoint_store=checkpoint_store
    )
    assert result1 == "processed_input1"
    
    # Second execution - should load from checkpoint
    result2 = await run_step(
        checkpoint_function,
        workflow_context,
        config,
        "input2",  # Different input, but should get cached result
        checkpoint_store=checkpoint_store
    )
    assert result2 == "processed_input1"  # Should get cached result


@pytest.mark.asyncio
async def test_workflow_context():
    """Test workflow context functionality."""
    context = WorkflowContext("test-workflow")
    
    # Test variable management
    context.set_variable("key1", "value1")
    assert context.get_variable("key1") == "value1"
    assert context.get_variable("nonexistent") is None
    assert context.get_variable("nonexistent", "default") == "default"
    
    # Test cancellation
    assert not context.cancelled
    context.cancel()
    assert context.cancelled
    
    with pytest.raises(CancellationError):
        context.check_cancelled()


@pytest.mark.asyncio
async def test_workflow_engine(checkpoint_store):
    """Test complete workflow execution."""
    engine = WorkflowEngine(checkpoint_store)
    
    # Define workflow steps
    async def step1() -> str:
        await asyncio.sleep(0.01)
        return "step1_result"
    
    async def step2() -> str:
        await asyncio.sleep(0.01)
        return "step2_result"
    
    steps = [
        (step1, StepConfig(checkpoint_key="step1")),
        (step2, StepConfig(checkpoint_key="step2"))
    ]
    
    # Execute workflow
    results = await engine.execute_workflow("test-workflow", steps)
    
    assert results["step1"] == "step1_result"
    assert results["step2"] == "step2_result"


@pytest.mark.asyncio
async def test_workflow_cancellation(checkpoint_store):
    """Test workflow cancellation."""
    engine = WorkflowEngine(checkpoint_store)
    
    async def long_step():
        await asyncio.sleep(1.0)
        return "completed"
    
    steps = [(long_step, StepConfig())]
    
    # Start workflow in the background
    task = asyncio.create_task(
        engine.execute_workflow("cancellable-workflow", steps)
    )
    
    # Give it a moment to start
    await asyncio.sleep(0.01)
    
    # Cancel the workflow
    cancelled = await engine.cancel_workflow("cancellable-workflow")
    assert cancelled is True
    
    # The task should complete with cancellation error
    with pytest.raises(CancellationError):
        await task


@pytest.mark.asyncio
async def test_workflow_engine_active_tracking(checkpoint_store):
    """Test active workflow tracking."""
    engine = WorkflowEngine(checkpoint_store)
    
    assert len(engine.get_active_workflows()) == 0
    
    async def quick_step():
        await asyncio.sleep(0.01)
        return "done"
    
    steps = [(quick_step, StepConfig())]
    
    # Start workflow
    task = asyncio.create_task(
        engine.execute_workflow("tracked-workflow", steps)
    )
    
    # Give it a moment to start
    await asyncio.sleep(0.005)
    
    # Should be tracked as active
    active = engine.get_active_workflows()
    assert "tracked-workflow" in active
    
    # Wait for completion
    await task
    
    # Should no longer be active
    assert len(engine.get_active_workflows()) == 0


@pytest.mark.asyncio
async def test_exponential_backoff():
    """Test exponential backoff in retry logic."""
    attempt_times = []
    
    async def time_tracking_function():
        attempt_times.append(time.time())
        if len(attempt_times) < 3:
            raise RetryableError("Not yet")
        return "success"
    
    @retryable(max_attempts=3, base_delay=0.1, exponential_backoff=True, jitter=False)
    async def test_func():
        return await time_tracking_function()
    
    result = await test_func()
    assert result == "success"
    assert len(attempt_times) == 3
    
    # Check that delays roughly follow exponential backoff
    if len(attempt_times) >= 2:
        delay1 = attempt_times[1] - attempt_times[0]
        assert delay1 >= 0.09  # Should be around 0.1s (base_delay)
    
    if len(attempt_times) >= 3:
        delay2 = attempt_times[2] - attempt_times[1]
        assert delay2 >= 0.18  # Should be around 0.2s (base_delay * 2)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])