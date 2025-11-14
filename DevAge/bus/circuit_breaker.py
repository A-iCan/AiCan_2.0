"""
Circuit Breaker - Meta TAO Availability Pattern
Fail-fast when external service (GitHub API) is down.

States:
- CLOSED: Normal operation, all requests pass through
- OPEN: Service down, all requests fail immediately
- HALF_OPEN: Testing if service recovered

Reference: Meta TAO availability over consistency pattern
"""

import time
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Any, Optional


class CircuitState(Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Service down, fail fast
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreakerError(Exception):
    """Raised when circuit is open."""

    pass


class CircuitBreaker:
    """
    Circuit breaker with exponential backoff recovery.

    Algorithm:
    1. Start in CLOSED state
    2. Count consecutive failures
    3. If failures >= threshold, open circuit
    4. After timeout, transition to HALF_OPEN
    5. If next request succeeds, close circuit
    6. If next request fails, reopen circuit
    """

    def __init__(
        self,
        failure_threshold: int = 3,
        timeout_seconds: int = 60,
        half_open_max_attempts: int = 1,
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Open circuit after this many consecutive failures
            timeout_seconds: Time to wait before attempting recovery
            half_open_max_attempts: Max attempts in HALF_OPEN before reopening
        """
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.half_open_max_attempts = half_open_max_attempts

        self.state = CircuitState.CLOSED
        self.consecutive_failures = 0
        self.last_failure_time: Optional[float] = None
        self.half_open_attempts = 0

        # Statistics
        self.total_calls = 0
        self.total_successes = 0
        self.total_failures = 0
        self.total_circuit_opens = 0

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function through circuit breaker.

        Args:
            func: Function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func

        Returns:
            Function result

        Raises:
            CircuitBreakerError: If circuit is open
        """
        self.total_calls += 1

        if self.state == CircuitState.OPEN:
            # Check if timeout elapsed
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            else:
                raise CircuitBreakerError(
                    f"Circuit breaker is OPEN. "
                    f"Service unavailable. "
                    f"Retry after {self._time_until_recovery():.0f}s"
                )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e

    def _should_attempt_recovery(self) -> bool:
        """Check if timeout has elapsed since last failure."""
        if self.last_failure_time is None:
            return False
        elapsed = time.time() - self.last_failure_time
        return elapsed >= self.timeout_seconds

    def _time_until_recovery(self) -> float:
        """Calculate seconds until recovery attempt."""
        if self.last_failure_time is None:
            return 0.0
        elapsed = time.time() - self.last_failure_time
        remaining = max(0.0, self.timeout_seconds - elapsed)
        return remaining

    def _transition_to_half_open(self) -> None:
        """Transition from OPEN to HALF_OPEN."""
        print(
            f"Circuit breaker: OPEN → HALF_OPEN "
            f"(testing recovery after {self.timeout_seconds}s timeout)"
        )
        self.state = CircuitState.HALF_OPEN
        self.half_open_attempts = 0

    def _on_success(self) -> None:
        """Handle successful call."""
        self.total_successes += 1
        self.consecutive_failures = 0

        if self.state == CircuitState.HALF_OPEN:
            print("Circuit breaker: HALF_OPEN → CLOSED (recovery successful)")
            self.state = CircuitState.CLOSED
            self.half_open_attempts = 0

    def _on_failure(self) -> None:
        """Handle failed call."""
        self.total_failures += 1
        self.consecutive_failures += 1
        self.last_failure_time = time.time()

        if self.state == CircuitState.HALF_OPEN:
            self.half_open_attempts += 1
            if self.half_open_attempts >= self.half_open_max_attempts:
                print("Circuit breaker: HALF_OPEN → OPEN (recovery failed)")
                self.state = CircuitState.OPEN
                self.total_circuit_opens += 1
        elif self.state == CircuitState.CLOSED:
            if self.consecutive_failures >= self.failure_threshold:
                print(
                    f"Circuit breaker: CLOSED → OPEN "
                    f"({self.consecutive_failures} consecutive failures)"
                )
                self.state = CircuitState.OPEN
                self.total_circuit_opens += 1

    def reset(self) -> None:
        """Manually reset circuit breaker to CLOSED state."""
        print("Circuit breaker: Manual reset to CLOSED")
        self.state = CircuitState.CLOSED
        self.consecutive_failures = 0
        self.last_failure_time = None
        self.half_open_attempts = 0

    def stats(self) -> dict:
        """Return circuit breaker statistics."""
        return {
            "state": self.state.value,
            "total_calls": self.total_calls,
            "total_successes": self.total_successes,
            "total_failures": self.total_failures,
            "consecutive_failures": self.consecutive_failures,
            "total_circuit_opens": self.total_circuit_opens,
            "success_rate": (
                round(self.total_successes / self.total_calls, 2)
                if self.total_calls > 0
                else 0.0
            ),
            "time_until_recovery_seconds": (
                round(self._time_until_recovery(), 1)
                if self.state == CircuitState.OPEN
                else 0.0
            ),
        }


# Example usage
if __name__ == "__main__":
    import random

    breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=5)

    def flaky_api_call():
        """Simulate flaky GitHub API."""
        if random.random() < 0.3:  # 30% failure rate
            raise RuntimeError("API Error: Timeout")
        return {"status": "success"}

    print("Testing circuit breaker with flaky API (30% failure rate)...")
    for i in range(20):
        try:
            result = breaker.call(flaky_api_call)
            print(f"Call {i+1}: SUCCESS - {result}")
        except CircuitBreakerError as e:
            print(f"Call {i+1}: CIRCUIT OPEN - {e}")
        except RuntimeError as e:
            print(f"Call {i+1}: API FAILURE - {e}")

        time.sleep(0.5)  # Small delay between calls

    print(f"\nFinal stats: {breaker.stats()}")

    # Test manual reset
    print("\n" + "=" * 50)
    print("Testing manual reset...")
    breaker.reset()
    print(f"After reset: {breaker.stats()}")
