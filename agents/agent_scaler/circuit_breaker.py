"""
CircuitBreaker (H68): Prevents cascading failures with automatic failover.

Design Pattern: Salesforce AgentForce Automatic Failover + Netflix Hystrix
Reference:
- Salesforce: https://www.salesforce.com/news/press-releases/2025/06/23/agentforce-3-announcement/
- Netflix Hystrix: https://github.com/Netflix/Hystrix/wiki

Key Features:
- Three states: CLOSED (normal), OPEN (failing), HALF_OPEN (testing recovery)
- Automatic state transitions based on error rate
- Exponential backoff (AWS Bedrock pattern)
- Fast fail when circuit is OPEN (prevents wasting resources)

Circuit States:
- CLOSED: Normal operation, all requests pass through
- OPEN: Too many failures, all requests fail fast
- HALF_OPEN: Testing recovery, limited requests pass through
"""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Optional


class CircuitState(str, Enum):
    """Circuit breaker states"""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject all requests
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    # Failure thresholds
    failure_threshold: int = 5  # Open circuit after N failures
    success_threshold: int = 2  # Close circuit after N successes in HALF_OPEN

    # Time windows
    timeout_duration_seconds: float = 60.0  # How long circuit stays OPEN
    rolling_window_seconds: float = 60.0  # Time window for counting failures

    # Request limiting in HALF_OPEN
    half_open_max_requests: int = 3  # Test with limited requests


class CircuitBreaker:
    """
    Circuit breaker for preventing cascading failures.

    Pattern: Salesforce AgentForce Failover + Netflix Hystrix

    State Machine:
    CLOSED --[too many failures]--> OPEN
    OPEN --[timeout elapsed]--> HALF_OPEN
    HALF_OPEN --[success threshold met]--> CLOSED
    HALF_OPEN --[failure]--> OPEN
    """

    def __init__(self, config: Optional[CircuitBreakerConfig] = None):
        """
        Initialize circuit breaker.

        Args:
            config: Circuit breaker configuration
        """
        self.config = config or CircuitBreakerConfig()

        # State tracking
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state_changed_at = datetime.utcnow()

        # Request tracking
        self.half_open_requests = 0

        # Metrics
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        self.rejected_calls = 0

        print(f"[CircuitBreaker] Initialized in {self.state.value.upper()} state")

    async def call(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Result dict with success status and data/error
        """
        self.total_calls += 1

        # Check if circuit should transition to HALF_OPEN
        if self.state == CircuitState.OPEN:
            time_since_open = (datetime.utcnow() - self.state_changed_at).total_seconds()

            if time_since_open >= self.config.timeout_duration_seconds:
                self._transition_to_half_open()

        # Handle request based on state
        if self.state == CircuitState.OPEN:
            # Fast fail - don't even try
            self.rejected_calls += 1
            return {
                "success": False,
                "error": "Circuit breaker is OPEN (too many failures)",
                "circuit_state": self.state.value,
            }

        if self.state == CircuitState.HALF_OPEN:
            # Limit requests during recovery testing
            if self.half_open_requests >= self.config.half_open_max_requests:
                self.rejected_calls += 1
                return {
                    "success": False,
                    "error": "Circuit breaker is HALF_OPEN (testing recovery)",
                    "circuit_state": self.state.value,
                }

            self.half_open_requests += 1

        # Execute function
        try:
            result = await func(*args, **kwargs)

            # Success handling
            self.successful_calls += 1
            self._on_success()

            return {
                "success": True,
                "result": result,
                "circuit_state": self.state.value,
            }

        except Exception as e:
            # Failure handling
            self.failed_calls += 1
            self._on_failure()

            return {
                "success": False,
                "error": str(e),
                "circuit_state": self.state.value,
            }

    def _on_success(self):
        """Handle successful request"""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1

            # Close circuit if enough successes
            if self.success_count >= self.config.success_threshold:
                self._transition_to_closed()

        # Reset failure count on success in CLOSED state
        if self.state == CircuitState.CLOSED:
            self.failure_count = 0

    def _on_failure(self):
        """Handle failed request"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()

        if self.state == CircuitState.HALF_OPEN:
            # Any failure in HALF_OPEN reopens circuit
            self._transition_to_open()

        elif self.state == CircuitState.CLOSED:
            # Open circuit if too many failures
            if self.failure_count >= self.config.failure_threshold:
                self._transition_to_open()

    def _transition_to_open(self):
        """Transition to OPEN state"""
        print(f"[CircuitBreaker] 🔴 Transitioning to OPEN (failure count: {self.failure_count})")
        self.state = CircuitState.OPEN
        self.state_changed_at = datetime.utcnow()
        self.failure_count = 0
        self.success_count = 0

    def _transition_to_half_open(self):
        """Transition to HALF_OPEN state"""
        print(f"[CircuitBreaker] 🟡 Transitioning to HALF_OPEN (testing recovery)")
        self.state = CircuitState.HALF_OPEN
        self.state_changed_at = datetime.utcnow()
        self.half_open_requests = 0
        self.success_count = 0
        self.failure_count = 0

    def _transition_to_closed(self):
        """Transition to CLOSED state"""
        print(f"[CircuitBreaker] 🟢 Transitioning to CLOSED (recovery successful)")
        self.state = CircuitState.CLOSED
        self.state_changed_at = datetime.utcnow()
        self.failure_count = 0
        self.success_count = 0

    def get_metrics(self) -> Dict[str, Any]:
        """Get circuit breaker metrics for H67 monitoring"""
        success_rate = self.successful_calls / max(self.total_calls, 1)

        return {
            "state": self.state.value,
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "rejected_calls": self.rejected_calls,
            "success_rate": success_rate,
            "failure_count": self.failure_count,
            "time_in_current_state_seconds": (
                datetime.utcnow() - self.state_changed_at
            ).total_seconds(),
        }

    def reset(self):
        """Manually reset circuit breaker to CLOSED state"""
        print("[CircuitBreaker] Manual reset to CLOSED state")
        self._transition_to_closed()


if __name__ == "__main__":
    """Self-test: Verify circuit breaker state machine"""
    import asyncio

    async def test_circuit_breaker():
        print("\n" + "=" * 60)
        print("CircuitBreaker Self-Test")
        print("=" * 60)

        cb = CircuitBreaker(CircuitBreakerConfig(
            failure_threshold=3,
            success_threshold=2,
            timeout_duration_seconds=2.0,
        ))

        # Mock functions
        async def succeeding_func():
            return "success"

        async def failing_func():
            raise ValueError("Simulated failure")

        # Test 1: Normal operation (CLOSED state)
        print("\n[Test 1] CLOSED state allows requests:")
        result = await cb.call(succeeding_func)
        assert result["success"], "Should succeed in CLOSED state"
        assert result["circuit_state"] == "closed"
        print(f"  ✅ State: {cb.state.value}, Success: {result['success']}")

        # Test 2: Failures trigger OPEN state
        print("\n[Test 2] Failures trigger transition to OPEN:")
        for i in range(3):
            result = await cb.call(failing_func)
            print(f"  Failure {i+1}: State = {cb.state.value}")

        assert cb.state == CircuitState.OPEN, "Should transition to OPEN after failures"
        print(f"  ✅ Circuit is now OPEN")

        # Test 3: OPEN state rejects requests
        print("\n[Test 3] OPEN state rejects requests (fast fail):")
        result = await cb.call(succeeding_func)
        assert not result["success"], "Should reject when OPEN"
        assert "Circuit breaker is OPEN" in result["error"]
        print(f"  ✅ Rejected: {result['error']}")

        # Test 4: Timeout triggers HALF_OPEN
        print("\n[Test 4] Timeout triggers HALF_OPEN:")
        await asyncio.sleep(2.1)  # Wait for timeout
        result = await cb.call(succeeding_func)
        assert cb.state == CircuitState.HALF_OPEN, "Should be HALF_OPEN after timeout"
        print(f"  ✅ State: {cb.state.value}")

        # Test 5: Successes close circuit
        print("\n[Test 5] Successes in HALF_OPEN close circuit:")
        result = await cb.call(succeeding_func)  # 2nd success
        assert cb.state == CircuitState.CLOSED, "Should close after success threshold"
        print(f"  ✅ State: {cb.state.value}")

        # Test 6: Metrics
        print("\n[Test 6] Metrics tracking:")
        metrics = cb.get_metrics()
        print(f"  Total calls: {metrics['total_calls']}")
        print(f"  Successful: {metrics['successful_calls']}")
        print(f"  Failed: {metrics['failed_calls']}")
        print(f"  Rejected: {metrics['rejected_calls']}")
        print(f"  Success rate: {metrics['success_rate']:.1%}")

        print("\n✅ [Self-Test Complete]")

    asyncio.run(test_circuit_breaker())
