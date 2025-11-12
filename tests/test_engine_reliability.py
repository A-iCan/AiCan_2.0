import pytest
import asyncio
from workflows.engine import run_step, RetryableError, retryable, WorkflowEngine, StepConfig, WorkflowContext
from memory.base import InMemoryCheckpointStore

call_count = 0


@retryable
async def failing_step(context, previous_result):
    """Step that fails a few times then succeeds."""
    global call_count
    call_count += 1
    
    if call_count < 3:
        raise Exception(f"Attempt {call_count} failed")
    
    return {"result": "success", "attempts": call_count}


async def timeout_step(context, previous_result):
    """Step that takes too long."""
    await asyncio.sleep(10)  # Will timeout
    return "never reached"


async def successful_step(context, previous_result):
    """Step that always succeeds."""
    return {"step": "successful", "input": previous_result}


@pytest.fixture
def workflow_engine():
    """Create workflow engine for testing."""
    return WorkflowEngine(checkpoint_store=InMemoryCheckpointStore())


@pytest.fixture
def workflow_context():
    """Create workflow context for testing."""
    return WorkflowContext(
        workflow_id="test_workflow",
        checkpoint_store=InMemoryCheckpointStore()
    )


@pytest.mark.asyncio
async def test_retryable_step_eventually_succeeds():
    """Test that retryable steps eventually succeed."""
    global call_count
    call_count = 0
    
    context = WorkflowContext(workflow_id="test")
    
    result = await run_step("failing_step", failing_step, context)
    
    assert result["result"] == "success"
    assert result["attempts"] == 3  # Should succeed on 3rd attempt


@pytest.mark.asyncio
async def test_step_timeout():
    """Test step timeout handling."""
    engine = WorkflowEngine()
    context = WorkflowContext(workflow_id="test")
    
    step = StepConfig(
        name="timeout_step",
        func=timeout_step,
        timeout_seconds=1.0,  # Short timeout
        max_retries=0,
    )
    
    with pytest.raises(Exception) as exc_info:
        await engine._execute_step(step, "step_0", context, None)
    
    assert "timeout" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_workflow_execution(workflow_engine, workflow_context):
    """Test full workflow execution."""
    steps = [
        StepConfig(
            name="step1",
            func=successful_step,
            checkpoint_enabled=True,
        ),
        StepConfig(
            name="step2", 
            func=successful_step,
            checkpoint_enabled=True,
        ),
    ]
    
    result = await workflow_engine.execute_workflow(steps, workflow_context)
    
    assert result["step"] == "successful"


@pytest.mark.asyncio
async def test_workflow_checkpoint_resume(workflow_engine, workflow_context):
    """Test workflow resumption from checkpoints."""
    # First, run a workflow that will create checkpoints
    step1_executed = False
    step2_executed = False
    
    async def step1(context, previous_result):
        nonlocal step1_executed
        step1_executed = True
        return "step1_result"
    
    async def step2(context, previous_result):
        nonlocal step2_executed
        step2_executed = True
        return "step2_result"
    
    steps = [
        StepConfig(name="step1", func=step1, checkpoint_enabled=True),
        StepConfig(name="step2", func=step2, checkpoint_enabled=True),
    ]
    
    # Execute workflow completely
    await workflow_engine.execute_workflow(steps, workflow_context)
    
    assert step1_executed
    assert step2_executed
    
    # Reset flags
    step1_executed = False
    step2_executed = False
    
    # Run again - should resume from checkpoints
    await workflow_engine.execute_workflow(steps, workflow_context, resume_from_checkpoint=True)
    
    # Steps should not be executed again due to checkpoints
    assert not step1_executed
    assert not step2_executed


@pytest.mark.asyncio
async def test_workflow_retry_logic():
    """Test workflow step retry logic."""
    attempt_count = 0
    
    async def flaky_step(context, previous_result):
        nonlocal attempt_count
        attempt_count += 1
        
        if attempt_count < 3:
            raise RetryableError(f"Attempt {attempt_count} failed")
        
        return f"success_after_{attempt_count}_attempts"
    
    engine = WorkflowEngine()
    context = WorkflowContext(workflow_id="test")
    
    step = StepConfig(
        name="flaky_step",
        func=flaky_step,
        max_retries=3,
        retry_delay_seconds=0.1,  # Fast retries for testing
    )
    
    result = await engine._execute_step(step, "step_0", context, None)
    
    assert result == "success_after_3_attempts"
    assert attempt_count == 3


@pytest.mark.asyncio
async def test_workflow_status_tracking(workflow_engine):
    """Test workflow status tracking."""
    context = WorkflowContext(workflow_id="status_test")
    
    # Check initial status
    status = await workflow_engine.get_workflow_status("status_test")
    assert status["status"] == "pending"
    
    steps = [
        StepConfig(name="quick_step", func=successful_step),
    ]
    
    # Execute workflow
    await workflow_engine.execute_workflow(steps, context)
    
    # Status should be completed (since workflow finished)
    status = await workflow_engine.get_workflow_status("status_test")
    assert status["workflow_id"] == "status_test"


@pytest.mark.asyncio
async def test_checkpoint_store_operations():
    """Test checkpoint store operations."""
    store = InMemoryCheckpointStore()
    
    # Save checkpoint
    await store.save_checkpoint("workflow1", "step1", {"data": "test"})
    
    # Load checkpoint
    data = await store.load_checkpoint("workflow1", "step1")
    assert data == {"data": "test"}
    
    # List checkpoints
    checkpoints = await store.list_checkpoints("workflow1")
    assert "step1" in checkpoints
    
    # Delete specific checkpoint
    await store.delete_checkpoint("workflow1", "step1")
    data = await store.load_checkpoint("workflow1", "step1")
    assert data is None
    
    # Test non-existent workflow
    data = await store.load_checkpoint("nonexistent", "step1")
    assert data is None


@pytest.mark.asyncio
async def test_workflow_error_handling(workflow_engine, workflow_context):
    """Test workflow error handling."""
    async def failing_step(context, previous_result):
        raise Exception("This step always fails")
    
    steps = [
        StepConfig(
            name="failing_step",
            func=failing_step,
            max_retries=1,
        ),
    ]
    
    with pytest.raises(Exception) as exc_info:
        await workflow_engine.execute_workflow(steps, workflow_context)
    
    assert "always fails" in str(exc_info.value)


@pytest.mark.asyncio
async def test_retryable_decorator():
    """Test the retryable decorator."""
    call_count = 0
    
    @retryable
    async def decorated_function():
        nonlocal call_count
        call_count += 1
        raise Exception("Always fails")
    
    with pytest.raises(RetryableError):
        await decorated_function()
    
    assert call_count == 1


@pytest.mark.asyncio
async def test_workflow_cancellation(workflow_engine):
    """Test workflow cancellation."""
    async def long_running_step(context, previous_result):
        await asyncio.sleep(5)
        return "completed"
    
    context = WorkflowContext(workflow_id="cancel_test")
    steps = [
        StepConfig(name="long_step", func=long_running_step),
    ]
    
    # Start workflow in background
    task = asyncio.create_task(
        workflow_engine.execute_workflow(steps, context)
    )
    
    # Cancel after short delay
    await asyncio.sleep(0.1)
    cancelled = await workflow_engine.cancel_workflow("cancel_test")
    
    # Should have been able to cancel
    assert cancelled is True or task.done()  # Either cancelled or completed quickly


@pytest.mark.asyncio
async def test_idempotent_step_handling():
    """Test idempotent step handling with checkpoints."""
    execution_count = 0
    
    async def idempotent_step(context, previous_result):
        nonlocal execution_count
        execution_count += 1
        return {"executed": execution_count}
    
    engine = WorkflowEngine()
    context = WorkflowContext(workflow_id="idempotent_test")
    
    step = StepConfig(
        name="idempotent_step",
        func=idempotent_step,
        idempotent=True,
        checkpoint_enabled=True,
    )
    
    # Execute once
    result1 = await engine._execute_step(step, "step_0", context, None)
    assert result1["executed"] == 1
    assert execution_count == 1
    
    # Execute again - should use checkpoint and not re-execute
    result2 = await engine._execute_step(step, "step_0", context, None)
    assert result2["executed"] == 1  # Same result from checkpoint
    assert execution_count == 1  # Should not have executed again