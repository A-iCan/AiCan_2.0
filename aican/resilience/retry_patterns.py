"""
Retry patterns with exponential backoff

Industry standards applied:
- Google: 2s, 4s, 8s, 16s exponential backoff (from git operations best practices)
- AWS: Exponential backoff with jitter to prevent thundering herd
- Microsoft: Retry budgets to prevent infinite retry loops

Reference: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
"""

import asyncio
import random
import time
import structlog
from dataclasses import dataclass
from typing import Callable, Any, TypeVar, Optional, List, Type
from functools import wraps

log = structlog.get_logger()

T = TypeVar('T')


@dataclass
class RetryConfig:
    """Configuration for retry behavior"""
    max_attempts: int = 4  # Google standard: try 4 times
    base_delay: float = 2.0  # Start with 2 seconds
    max_delay: float = 16.0  # Cap at 16 seconds
    exponential_base: float = 2.0  # Double each time
    jitter: bool = True  # Add randomness (AWS best practice)
    retryable_exceptions: List[Type[Exception]] = None  # Exceptions to retry

    def __post_init__(self):
        if self.retryable_exceptions is None:
            # Default retryable exceptions (transient errors)
            self.retryable_exceptions = [
                ConnectionError,
                TimeoutError,
                OSError
            ]

            # Try to import anthropic exceptions if available
            try:
                import anthropic
                self.retryable_exceptions.extend([
                    anthropic.RateLimitError,
                    anthropic.APIConnectionError,
                    anthropic.APITimeoutError
                ])
            except ImportError:
                pass


class ExponentialBackoff:
    """
    Exponential backoff calculator with jitter

    Implements AWS best practice: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
    """

    def __init__(self, config: RetryConfig):
        self.config = config

    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for given attempt number

        Formula: min(max_delay, base_delay * (exponential_base ** attempt))
        With optional jitter: delay * random(0.5, 1.0)
        """
        # Calculate exponential delay
        delay = self.config.base_delay * (self.config.exponential_base ** attempt)

        # Cap at max_delay
        delay = min(delay, self.config.max_delay)

        # Add jitter if enabled (AWS recommendation)
        if self.config.jitter:
            # Random between 50% and 100% of calculated delay
            delay = delay * random.uniform(0.5, 1.0)

        return delay


async def call_with_retry(
    func: Callable[..., T],
    *args,
    config: Optional[RetryConfig] = None,
    **kwargs
) -> T:
    """
    Call async function with retry logic

    Usage:
        result = await call_with_retry(
            client.messages.create,
            model="claude-3-5-sonnet-20241022",
            max_tokens=1000,
            messages=[...],
            config=RetryConfig(max_attempts=4)
        )

    Args:
        func: Async function to call
        *args: Positional arguments for func
        config: Retry configuration (uses defaults if None)
        **kwargs: Keyword arguments for func

    Returns:
        Result from successful function call

    Raises:
        Last exception if all retries exhausted
    """
    if config is None:
        config = RetryConfig()

    backoff = ExponentialBackoff(config)
    last_exception = None

    for attempt in range(config.max_attempts):
        try:
            # Execute the function
            result = await func(*args, **kwargs)

            # Success! Log and return
            if attempt > 0:
                log.info(
                    "retry_succeeded",
                    attempt=attempt + 1,
                    total_attempts=config.max_attempts
                )

            return result

        except Exception as e:
            last_exception = e

            # Check if this exception is retryable
            is_retryable = any(
                isinstance(e, exc_type)
                for exc_type in config.retryable_exceptions
            )

            if not is_retryable:
                log.error(
                    "non_retryable_error",
                    error_type=type(e).__name__,
                    error=str(e)
                )
                raise

            # Check if we have more attempts
            if attempt >= config.max_attempts - 1:
                log.error(
                    "retry_exhausted",
                    attempts=config.max_attempts,
                    error_type=type(e).__name__,
                    error=str(e)
                )
                raise

            # Calculate backoff delay
            delay = backoff.calculate_delay(attempt)

            log.warning(
                "retrying_after_error",
                attempt=attempt + 1,
                max_attempts=config.max_attempts,
                error_type=type(e).__name__,
                error=str(e),
                retry_delay_seconds=delay
            )

            # Wait before retrying
            await asyncio.sleep(delay)

    # Should never reach here, but just in case
    if last_exception:
        raise last_exception


def retry(config: Optional[RetryConfig] = None):
    """
    Decorator for automatic retry with exponential backoff

    Usage:
        @retry(config=RetryConfig(max_attempts=4, base_delay=2.0))
        async def call_claude_api(self, prompt):
            response = await self.client.messages.create(...)
            return response
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await call_with_retry(func, *args, config=config, **kwargs)
        return wrapper
    return decorator


def with_retry(max_retries: int = 4, base_delay: float = 2.0, **kwargs):
    """
    Decorator for retry with simplified API (backward compatibility)
    
    Usage:
        @with_retry(max_retries=2, base_delay=1.0)
        async def my_function():
            ...
    """
    config = RetryConfig(
        max_attempts=max_retries,
        base_delay=base_delay,
        **{k: v for k, v in kwargs.items() if k in ['max_delay', 'exponential_base', 'jitter']}
    )
    return retry(config=config)


# ============================================================================
# RETRY BUDGET PATTERN (Microsoft best practice)
# ============================================================================

class RetryBudget:
    """
    Retry budget to prevent infinite retry loops

    Based on Microsoft patterns: Limit total retry time to prevent
    cascading failures in distributed systems.

    Example:
        budget = RetryBudget(max_total_time=60.0)  # 60 second budget

        while budget.can_retry():
            try:
                result = await call_api()
                break
            except Exception:
                await asyncio.sleep(2)
    """

    def __init__(self, max_total_time: float):
        self.max_total_time = max_total_time
        self.start_time = time.time()

    def can_retry(self) -> bool:
        """Check if retry budget is not exhausted"""
        elapsed = time.time() - self.start_time
        return elapsed < self.max_total_time

    def remaining(self) -> float:
        """Get remaining retry budget in seconds"""
        elapsed = time.time() - self.start_time
        return max(0, self.max_total_time - elapsed)


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == '__main__':
    async def example_usage():
        """Example of retry patterns"""

        # Example 1: Direct function call with retry
        async def flaky_api_call():
            """Simulates an API that fails sometimes"""
            if random.random() < 0.7:  # 70% failure rate
                raise ConnectionError("Connection failed")
            return {"status": "success"}

        try:
            result = await call_with_retry(
                flaky_api_call,
                config=RetryConfig(max_attempts=4, base_delay=1.0)
            )
            print(f"✅ Success: {result}")
        except Exception as e:
            print(f"❌ Failed after all retries: {e}")

        # Example 2: Using decorator
        @retry(config=RetryConfig(max_attempts=3))
        async def decorated_function():
            """Function with automatic retry"""
            if random.random() < 0.5:
                raise TimeoutError("Timeout!")
            return "Success!"

        try:
            result = await decorated_function()
            print(f"✅ Decorated function result: {result}")
        except Exception as e:
            print(f"❌ Decorated function failed: {e}")

        # Example 3: Retry budget
        budget = RetryBudget(max_total_time=10.0)
        attempts = 0

        while budget.can_retry():
            attempts += 1
            try:
                # Simulate work
                await asyncio.sleep(1)
                if random.random() < 0.3:
                    break  # Success
            except Exception:
                pass

        print(f"✅ Retry budget: {attempts} attempts, {budget.remaining():.2f}s remaining")

    # Run example
    asyncio.run(example_usage())
