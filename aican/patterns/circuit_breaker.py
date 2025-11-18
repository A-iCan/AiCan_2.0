"""Circuit Breaker Pattern for Agent Resilience.

Implements circuit breaker pattern to prevent cascading failures
in multi-agent systems.

Based on AWS Bedrock and Google Vertex AI best practices.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Callable, Any, Optional, Dict
import asyncio
import logging

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitOpenError(Exception):
    """Raised when circuit breaker is OPEN."""

    pass


class CircuitBreaker:
    """Circuit breaker pattern for agent resilience.

    Prevents cascading failures by detecting when an agent is failing
    and temporarily blocking requests to give it time to recover.

    Based on AWS Bedrock best practices for fault tolerance.

    States:
        - CLOSED: Normal operation, requests pass through
        - OPEN: Too many failures, requests are rejected immediately
        - HALF_OPEN: Testing recovery, limited requests allowed

    State Transitions:
        CLOSED → OPEN: After reaching failure threshold
        OPEN → HALF_OPEN: After timeout period
        HALF_OPEN → CLOSED: After success threshold met
        HALF_OPEN → OPEN: If any failure occurs
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout_seconds: int = 60,
        success_threshold: int = 2,
        name: str = "circuit_breaker",
    ):
        """Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            timeout_seconds: Seconds to wait before trying half-open
            success_threshold: Successes needed in half-open to close
            name: Circuit breaker name for logging
        """
        self.failure_threshold = failure_threshold
        self.timeout = timedelta(seconds=timeout_seconds)
        self.success_threshold = success_threshold
        self.name = name

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.total_requests = 0
        self.total_failures = 0
        self.total_successes = 0

        logger.info(
            f"Circuit breaker '{name}' initialized: "
            f"failure_threshold={failure_threshold}, "
            f"timeout={timeout_seconds}s, "
            f"success_threshold={success_threshold}"
        )

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection.

        Args:
            func: Async function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result

        Raises:
            CircuitOpenError: If circuit is OPEN
            Exception: Original exception from function
        """
        self.total_requests += 1

        # Check if circuit is OPEN
        if self.state == CircuitState.OPEN:
            # Check if timeout has elapsed
            if datetime.utcnow() - self.last_failure_time > self.timeout:
                logger.info(
                    f"Circuit '{self.name}' transitioning OPEN → HALF_OPEN after timeout"
                )
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
            else:
                raise CircuitOpenError(
                    f"Circuit breaker '{self.name}' is OPEN. "
                    f"Blocking request to {func.__name__}. "
                    f"Retry after {(self.last_failure_time + self.timeout - datetime.utcnow()).total_seconds():.1f}s"
                )

        try:
            # Execute function
            result = await func(*args, **kwargs)
            self._on_success()
            return result

        except Exception as e:
            self._on_failure(e)
            raise

    def _on_success(self) -> None:
        """Handle successful call."""
        self.total_successes += 1
        self.failure_count = 0

        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            logger.info(
                f"Circuit '{self.name}' in HALF_OPEN: "
                f"{self.success_count}/{self.success_threshold} successes"
            )

            if self.success_count >= self.success_threshold:
                logger.info(
                    f"Circuit '{self.name}' transitioning HALF_OPEN → CLOSED "
                    f"after {self.success_threshold} successes"
                )
                self.state = CircuitState.CLOSED
                self.success_count = 0
                self.failure_count = 0

    def _on_failure(self, error: Exception) -> None:
        """Handle failed call.

        Args:
            error: Exception that occurred
        """
        self.total_failures += 1
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()

        logger.warning(
            f"Circuit '{self.name}' failure: {error.__class__.__name__}: {error}"
        )

        # HALF_OPEN → OPEN on any failure
        if self.state == CircuitState.HALF_OPEN:
            logger.warning(
                f"Circuit '{self.name}' transitioning HALF_OPEN → OPEN after failure"
            )
            self.state = CircuitState.OPEN
            return

        # CLOSED → OPEN if threshold exceeded
        if self.failure_count >= self.failure_threshold:
            logger.error(
                f"Circuit '{self.name}' transitioning CLOSED → OPEN "
                f"after {self.failure_count} failures (threshold={self.failure_threshold})"
            )
            self.state = CircuitState.OPEN

    def reset(self) -> None:
        """Manually reset circuit breaker to CLOSED state."""
        logger.info(f"Manually resetting circuit '{self.name}' to CLOSED")
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None

    def get_status(self) -> Dict[str, Any]:
        """Get circuit breaker status.

        Returns:
            Dict with current state, counters, statistics
        """
        success_rate = (
            self.total_successes / self.total_requests
            if self.total_requests > 0
            else 0.0
        )

        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "total_requests": self.total_requests,
            "total_successes": self.total_successes,
            "total_failures": self.total_failures,
            "success_rate": success_rate,
            "last_failure_time": self.last_failure_time.isoformat()
            if self.last_failure_time
            else None,
        }


# Integration example with supervisor agent
class ResilientAgentWrapper:
    """Wraps an agent with circuit breaker protection.

    Example:
        >>> agent = MyAgent()
        >>> resilient_agent = ResilientAgentWrapper(agent)
        >>> result = await resilient_agent.execute(task)
    """

    def __init__(
        self, agent, failure_threshold: int = 5, timeout_seconds: int = 60
    ):
        """Initialize resilient agent wrapper.

        Args:
            agent: Agent to wrap
            failure_threshold: Circuit breaker failure threshold
            timeout_seconds: Circuit breaker timeout
        """
        self.agent = agent
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            timeout_seconds=timeout_seconds,
            name=f"cb_{agent.__class__.__name__}",
        )

    async def execute(self, *args, **kwargs):
        """Execute agent with circuit breaker protection.

        Args:
            *args: Positional arguments for agent.execute()
            **kwargs: Keyword arguments for agent.execute()

        Returns:
            Agent execution result

        Raises:
            CircuitOpenError: If circuit is OPEN
        """
        return await self.circuit_breaker.call(self.agent.execute, *args, **kwargs)

    def get_status(self) -> Dict[str, Any]:
        """Get agent and circuit breaker status.

        Returns:
            Combined status dict
        """
        return {
            "agent": self.agent.__class__.__name__,
            "circuit_breaker": self.circuit_breaker.get_status(),
        }
