"""Tests for Circuit Breaker Pattern.

Tests Priority 3 implementation from ENTERPRISE_AI_ASSESSMENT_2025.md.
"""

import pytest
import asyncio
from aican.patterns.circuit_breaker import (
    CircuitBreaker,
    CircuitState,
    CircuitOpenError,
    ResilientAgentWrapper,
)


@pytest.mark.asyncio
async def test_circuit_breaker_closed_state():
    """Test circuit breaker in CLOSED state allows requests."""
    breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=1)

    async def successful_func():
        return "success"

    result = await breaker.call(successful_func)

    assert result == "success"
    assert breaker.state == CircuitState.CLOSED
    assert breaker.failure_count == 0


@pytest.mark.asyncio
async def test_circuit_breaker_opens_after_failures():
    """Test circuit transitions to OPEN after threshold failures."""
    breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=1)

    async def failing_func():
        raise ValueError("Simulated failure")

    # Trigger failures
    for i in range(3):
        with pytest.raises(ValueError):
            await breaker.call(failing_func)

    # Circuit should be OPEN
    assert breaker.state == CircuitState.OPEN
    assert breaker.failure_count == 3

    # Next call should be rejected immediately
    with pytest.raises(CircuitOpenError) as excinfo:
        await breaker.call(failing_func)

    assert "Circuit breaker" in str(excinfo.value)
    assert "OPEN" in str(excinfo.value)


@pytest.mark.asyncio
async def test_circuit_breaker_half_open_transition():
    """Test circuit transitions to HALF_OPEN after timeout."""
    breaker = CircuitBreaker(failure_threshold=2, timeout_seconds=1)

    async def failing_func():
        raise ValueError("Fail")

    # Open the circuit
    for i in range(2):
        with pytest.raises(ValueError):
            await breaker.call(failing_func)

    assert breaker.state == CircuitState.OPEN

    # Wait for timeout
    await asyncio.sleep(1.1)

    async def successful_func():
        return "success"

    # Next call should transition to HALF_OPEN
    result = await breaker.call(successful_func)

    assert breaker.state == CircuitState.HALF_OPEN
    assert result == "success"


@pytest.mark.asyncio
async def test_circuit_breaker_half_open_to_closed():
    """Test circuit transitions from HALF_OPEN to CLOSED after successes."""
    breaker = CircuitBreaker(
        failure_threshold=2, timeout_seconds=1, success_threshold=2
    )

    async def failing_func():
        raise ValueError("Fail")

    # Open the circuit
    for i in range(2):
        with pytest.raises(ValueError):
            await breaker.call(failing_func)

    assert breaker.state == CircuitState.OPEN

    # Wait for timeout
    await asyncio.sleep(1.1)

    async def successful_func():
        return "success"

    # Execute success_threshold successful calls
    result1 = await breaker.call(successful_func)
    assert breaker.state == CircuitState.HALF_OPEN

    result2 = await breaker.call(successful_func)
    assert breaker.state == CircuitState.CLOSED  # Should transition to CLOSED

    assert breaker.failure_count == 0


@pytest.mark.asyncio
async def test_circuit_breaker_half_open_to_open_on_failure():
    """Test circuit transitions from HALF_OPEN back to OPEN on failure."""
    breaker = CircuitBreaker(failure_threshold=2, timeout_seconds=1)

    async def failing_func():
        raise ValueError("Fail")

    # Open the circuit
    for i in range(2):
        with pytest.raises(ValueError):
            await breaker.call(failing_func)

    assert breaker.state == CircuitState.OPEN

    # Wait for timeout
    await asyncio.sleep(1.1)

    # Next call should fail and reopen circuit
    with pytest.raises(ValueError):
        await breaker.call(failing_func)

    assert breaker.state == CircuitState.OPEN


def test_circuit_breaker_reset():
    """Test manual reset of circuit breaker."""
    breaker = CircuitBreaker(failure_threshold=2)

    # Simulate some failures
    breaker.failure_count = 5
    breaker.state = CircuitState.OPEN

    # Reset
    breaker.reset()

    assert breaker.state == CircuitState.CLOSED
    assert breaker.failure_count == 0
    assert breaker.success_count == 0


def test_circuit_breaker_get_status():
    """Test circuit breaker status reporting."""
    breaker = CircuitBreaker(failure_threshold=5, timeout_seconds=60, name="test_cb")

    status = breaker.get_status()

    assert status["name"] == "test_cb"
    assert status["state"] == CircuitState.CLOSED.value
    assert status["failure_count"] == 0
    assert status["total_requests"] == 0
    assert status["success_rate"] == 0.0


@pytest.mark.asyncio
async def test_circuit_breaker_tracks_statistics():
    """Test circuit breaker tracks request statistics."""
    breaker = CircuitBreaker(failure_threshold=3)

    async def successful_func():
        return "success"

    async def failing_func():
        raise ValueError("Fail")

    # Execute mix of successes and failures
    await breaker.call(successful_func)
    await breaker.call(successful_func)

    with pytest.raises(ValueError):
        await breaker.call(failing_func)

    status = breaker.get_status()

    assert status["total_requests"] == 3
    assert status["total_successes"] == 2
    assert status["total_failures"] == 1
    assert abs(status["success_rate"] - 0.666) < 0.01


@pytest.mark.asyncio
async def test_resilient_agent_wrapper():
    """Test ResilientAgentWrapper integration."""

    class MockAgent:
        def __init__(self):
            self.call_count = 0

        async def execute(self, task):
            self.call_count += 1
            if self.call_count <= 2:
                raise ValueError("Simulated agent failure")
            return f"Processed: {task}"

    agent = MockAgent()
    resilient_agent = ResilientAgentWrapper(agent, failure_threshold=2)

    # First two calls should fail
    with pytest.raises(ValueError):
        await resilient_agent.execute("task1")

    with pytest.raises(ValueError):
        await resilient_agent.execute("task2")

    # Circuit should be OPEN
    with pytest.raises(CircuitOpenError):
        await resilient_agent.execute("task3")

    # Check status
    status = resilient_agent.get_status()
    assert status["agent"] == "MockAgent"
    assert status["circuit_breaker"]["state"] == CircuitState.OPEN.value


@pytest.mark.asyncio
async def test_circuit_breaker_with_async_exceptions():
    """Test circuit breaker handles various async exceptions."""
    breaker = CircuitBreaker(failure_threshold=2)

    async def timeout_func():
        await asyncio.sleep(0.1)
        raise asyncio.TimeoutError("Timeout")

    async def generic_func():
        raise RuntimeError("Generic error")

    # Test different exception types
    with pytest.raises(asyncio.TimeoutError):
        await breaker.call(timeout_func)

    with pytest.raises(RuntimeError):
        await breaker.call(generic_func)

    # Circuit should be OPEN after 2 failures
    assert breaker.state == CircuitState.OPEN


@pytest.mark.asyncio
async def test_circuit_breaker_concurrent_requests():
    """Test circuit breaker with concurrent requests."""
    breaker = CircuitBreaker(failure_threshold=5)

    request_count = 0

    async def concurrent_func(delay: float):
        nonlocal request_count
        request_count += 1
        await asyncio.sleep(delay)
        return f"Request {request_count}"

    # Execute concurrent requests
    results = await asyncio.gather(
        breaker.call(concurrent_func, 0.1),
        breaker.call(concurrent_func, 0.05),
        breaker.call(concurrent_func, 0.02),
        return_exceptions=False,
    )

    assert len(results) == 3
    assert breaker.total_successes == 3
    assert breaker.state == CircuitState.CLOSED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
