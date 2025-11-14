"""
GitHub API Retry Handler with Error Categorization

Implements exponential backoff with jitter and circuit breaker patterns
specifically for GitHub API operations (both gh CLI and HTTP requests).

Features:
- Transient vs permanent error classification
- Exponential backoff with jitter (2s, 4s, 8s, 16s)
- Circuit breaker for persistent failures
- Comprehensive metrics and logging
- Support for rate limit detection and handling

Correlation: github-retry-backoff-jitter-013SwH94UbKCwAQU2AnnTMAz
SOP: v22.2.3
"""

import json
import logging
import random
import re
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar, Union

import requests

# Use standard logging instead of structlog for better compatibility
logger = logging.getLogger(__name__)
T = TypeVar('T')


class GitHubErrorType(Enum):
    """Classification of GitHub API errors"""

    # Transient errors (retry with backoff)
    RATE_LIMIT_PRIMARY = "rate_limit_primary"  # Standard rate limit (403)
    RATE_LIMIT_SECONDARY = "rate_limit_secondary"  # Secondary rate limit (403)
    SERVER_ERROR = "server_error"  # 502, 503, 504
    TIMEOUT = "timeout"  # Connection timeout
    NETWORK_ERROR = "network_error"  # Connection failed

    # Permanent errors (do not retry)
    AUTHENTICATION_ERROR = "authentication_error"  # 401
    AUTHORIZATION_ERROR = "authorization_error"  # 403 (non-rate-limit)
    NOT_FOUND = "not_found"  # 404
    VALIDATION_ERROR = "validation_error"  # 422

    # Unknown (treat as transient with limited retries)
    UNKNOWN = "unknown"


@dataclass
class GitHubError:
    """Structured GitHub error information"""

    error_type: GitHubErrorType
    status_code: Optional[int] = None
    message: str = ""
    retry_after: Optional[int] = None  # Seconds to wait before retry
    is_retryable: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        retry_info = f" (retry after {self.retry_after}s)" if self.retry_after else ""
        return f"{self.error_type.value}: {self.message}{retry_info}"


@dataclass
class RetryMetrics:
    """Metrics for GitHub retry operations"""

    operation_name: str
    total_attempts: int = 0
    successful_retries: int = 0
    failed_retries: int = 0
    circuit_breaker_trips: int = 0
    rate_limit_hits: int = 0
    total_wait_time: float = 0.0
    error_counts: Dict[str, int] = field(default_factory=dict)

    def record_attempt(self, success: bool, error_type: Optional[GitHubErrorType] = None, wait_time: float = 0):
        """Record a retry attempt"""
        self.total_attempts += 1
        self.total_wait_time += wait_time

        if success:
            self.successful_retries += 1
        else:
            self.failed_retries += 1
            if error_type:
                error_key = error_type.value
                self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1

                if error_type in (GitHubErrorType.RATE_LIMIT_PRIMARY, GitHubErrorType.RATE_LIMIT_SECONDARY):
                    self.rate_limit_hits += 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary"""
        return {
            "operation": self.operation_name,
            "total_attempts": self.total_attempts,
            "successful_retries": self.successful_retries,
            "failed_retries": self.failed_retries,
            "circuit_breaker_trips": self.circuit_breaker_trips,
            "rate_limit_hits": self.rate_limit_hits,
            "total_wait_time_seconds": round(self.total_wait_time, 2),
            "error_counts": self.error_counts
        }


class GitHubCircuitBreaker:
    """
    Circuit breaker for GitHub operations

    Prevents hot loops on persistent failures by opening the circuit
    after a threshold of consecutive failures.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        half_open_max_calls: int = 3
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls

        self.consecutive_failures = 0
        self.last_failure_time: Optional[float] = None
        self.state = "closed"  # closed, open, half_open
        self.half_open_calls = 0

    def should_allow_request(self) -> Tuple[bool, str]:
        """
        Check if request should be allowed

        Returns:
            (allowed, reason) tuple
        """
        if self.state == "closed":
            return True, "circuit_closed"

        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half_open"
                self.half_open_calls = 0
                logger.info(f"Circuit breaker half-open (threshold={self.failure_threshold})")
                return True, "circuit_half_open"
            return False, "circuit_open"

        if self.state == "half_open":
            if self.half_open_calls < self.half_open_max_calls:
                self.half_open_calls += 1
                return True, "circuit_half_open_testing"
            return False, "circuit_half_open_max_calls"

        return False, "unknown_state"

    def record_success(self):
        """Record successful request"""
        if self.state == "half_open":
            # Successful calls in half-open state close the circuit
            self.state = "closed"
            self.consecutive_failures = 0
            logger.info("Circuit breaker closed (reason=success_in_half_open)")
        else:
            self.consecutive_failures = 0

    def record_failure(self):
        """Record failed request"""
        self.consecutive_failures += 1
        self.last_failure_time = time.time()

        if self.consecutive_failures >= self.failure_threshold:
            if self.state != "open":
                self.state = "open"
                logger.warning(
                    f"Circuit breaker opened (consecutive_failures={self.consecutive_failures}, "
                    f"threshold={self.failure_threshold}, recovery_timeout={self.recovery_timeout})"
                )

        if self.state == "half_open":
            # Failure in half-open state reopens the circuit
            self.state = "open"
            self.last_failure_time = time.time()
            logger.warning("Circuit breaker reopened (reason=failure_in_half_open)")

    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset"""
        if self.last_failure_time is None:
            return True

        elapsed = time.time() - self.last_failure_time
        return elapsed >= self.recovery_timeout

    def get_state(self) -> Dict[str, Any]:
        """Get current circuit breaker state"""
        return {
            "state": self.state,
            "consecutive_failures": self.consecutive_failures,
            "last_failure_time": self.last_failure_time,
            "recovery_timeout": self.recovery_timeout
        }


class GitHubErrorClassifier:
    """Classifies GitHub API errors as transient or permanent"""

    # Secondary rate limit indicators
    SECONDARY_RATE_LIMIT_PATTERNS = [
        r"secondary rate limit",
        r"abuse detection",
        r"too many requests",
        r"rate limit exceeded"
    ]

    @classmethod
    def classify_http_error(cls, status_code: int, response_text: str = "", headers: Optional[Dict] = None) -> GitHubError:
        """
        Classify HTTP error from GitHub API

        Args:
            status_code: HTTP status code
            response_text: Response body text
            headers: Response headers

        Returns:
            GitHubError with classification
        """
        headers = headers or {}

        # 401: Authentication error (permanent)
        if status_code == 401:
            return GitHubError(
                error_type=GitHubErrorType.AUTHENTICATION_ERROR,
                status_code=status_code,
                message="GitHub authentication failed",
                is_retryable=False
            )

        # 403: Could be rate limit or authorization
        if status_code == 403:
            # Check for rate limit headers
            if 'x-ratelimit-remaining' in headers:
                remaining = int(headers.get('x-ratelimit-remaining', 1))
                reset_time = int(headers.get('x-ratelimit-reset', time.time()))

                if remaining == 0:
                    retry_after = max(1, reset_time - int(time.time()))
                    return GitHubError(
                        error_type=GitHubErrorType.RATE_LIMIT_PRIMARY,
                        status_code=status_code,
                        message="GitHub primary rate limit exceeded",
                        retry_after=retry_after,
                        is_retryable=True,
                        metadata={"reset_time": reset_time, "remaining": remaining}
                    )

            # Check for secondary rate limit patterns
            response_lower = response_text.lower()
            if any(re.search(pattern, response_lower) for pattern in cls.SECONDARY_RATE_LIMIT_PATTERNS):
                # Secondary rate limits don't have a specific retry-after
                # Use exponential backoff starting with 60s
                return GitHubError(
                    error_type=GitHubErrorType.RATE_LIMIT_SECONDARY,
                    status_code=status_code,
                    message="GitHub secondary rate limit exceeded",
                    retry_after=60,
                    is_retryable=True,
                    metadata={"pattern_matched": True}
                )

            # Not a rate limit - authorization error (permanent)
            return GitHubError(
                error_type=GitHubErrorType.AUTHORIZATION_ERROR,
                status_code=status_code,
                message="GitHub authorization failed",
                is_retryable=False
            )

        # 404: Not found (permanent)
        if status_code == 404:
            return GitHubError(
                error_type=GitHubErrorType.NOT_FOUND,
                status_code=status_code,
                message="GitHub resource not found",
                is_retryable=False
            )

        # 422: Validation error (permanent)
        if status_code == 422:
            return GitHubError(
                error_type=GitHubErrorType.VALIDATION_ERROR,
                status_code=status_code,
                message="GitHub validation error",
                is_retryable=False
            )

        # 502, 503, 504: Server errors (transient)
        if status_code in (502, 503, 504):
            return GitHubError(
                error_type=GitHubErrorType.SERVER_ERROR,
                status_code=status_code,
                message=f"GitHub server error ({status_code})",
                retry_after=2,
                is_retryable=True
            )

        # Unknown status code - treat as transient with caution
        return GitHubError(
            error_type=GitHubErrorType.UNKNOWN,
            status_code=status_code,
            message=f"Unknown GitHub error ({status_code})",
            retry_after=2,
            is_retryable=True
        )

    @classmethod
    def classify_cli_error(cls, returncode: int, stderr: str = "") -> GitHubError:
        """
        Classify error from gh CLI command

        Args:
            returncode: Command return code
            stderr: Standard error output

        Returns:
            GitHubError with classification
        """
        stderr_lower = stderr.lower()

        # Check for authentication errors
        if 'authentication' in stderr_lower or 'unauthorized' in stderr_lower:
            return GitHubError(
                error_type=GitHubErrorType.AUTHENTICATION_ERROR,
                message="GitHub CLI authentication failed",
                is_retryable=False,
                metadata={"stderr": stderr[:200]}
            )

        # Check for rate limit
        if 'rate limit' in stderr_lower or 'api rate limit exceeded' in stderr_lower:
            # Try to parse retry-after from error message
            retry_match = re.search(r'try again in (\d+)', stderr_lower)
            retry_after = int(retry_match.group(1)) if retry_match else 60

            return GitHubError(
                error_type=GitHubErrorType.RATE_LIMIT_PRIMARY,
                message="GitHub CLI rate limit exceeded",
                retry_after=retry_after,
                is_retryable=True,
                metadata={"stderr": stderr[:200]}
            )

        # Check for network errors
        if 'connection' in stderr_lower or 'network' in stderr_lower or 'timeout' in stderr_lower:
            return GitHubError(
                error_type=GitHubErrorType.NETWORK_ERROR,
                message="GitHub CLI network error",
                retry_after=2,
                is_retryable=True,
                metadata={"stderr": stderr[:200]}
            )

        # Check for not found
        if 'not found' in stderr_lower or '404' in stderr:
            return GitHubError(
                error_type=GitHubErrorType.NOT_FOUND,
                message="GitHub resource not found",
                is_retryable=False,
                metadata={"stderr": stderr[:200]}
            )

        # Unknown error - treat as transient with limited retries
        return GitHubError(
            error_type=GitHubErrorType.UNKNOWN,
            message=f"Unknown GitHub CLI error (code {returncode})",
            retry_after=2,
            is_retryable=True,
            metadata={"returncode": returncode, "stderr": stderr[:200]}
        )


class GitHubRetryHandler:
    """
    Retry handler for GitHub operations with exponential backoff and jitter

    Implements:
    - Exponential backoff: 2s, 4s, 8s, 16s (Google standard)
    - Jitter: Random 0.5-1.0x multiplier (AWS recommendation)
    - Circuit breaker: Prevent hot loops on persistent failures
    - Metrics: Track retry attempts, failures, and timing
    """

    def __init__(
        self,
        max_attempts: int = 4,
        base_delay: float = 2.0,
        max_delay: float = 16.0,
        jitter: bool = True,
        enable_circuit_breaker: bool = True,
        circuit_breaker_threshold: int = 5
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter

        # Circuit breakers per operation
        self.circuit_breakers: Dict[str, GitHubCircuitBreaker] = {}
        self.enable_circuit_breaker = enable_circuit_breaker
        self.circuit_breaker_threshold = circuit_breaker_threshold

        # Metrics
        self.metrics: Dict[str, RetryMetrics] = {}

    def _get_circuit_breaker(self, operation_name: str) -> GitHubCircuitBreaker:
        """Get or create circuit breaker for operation"""
        if operation_name not in self.circuit_breakers:
            self.circuit_breakers[operation_name] = GitHubCircuitBreaker(
                failure_threshold=self.circuit_breaker_threshold,
                recovery_timeout=60.0
            )
        return self.circuit_breakers[operation_name]

    def _get_metrics(self, operation_name: str) -> RetryMetrics:
        """Get or create metrics for operation"""
        if operation_name not in self.metrics:
            self.metrics[operation_name] = RetryMetrics(operation_name=operation_name)
        return self.metrics[operation_name]

    def _calculate_delay(self, attempt: int, suggested_delay: Optional[int] = None) -> float:
        """
        Calculate delay with exponential backoff and jitter

        Args:
            attempt: Current attempt number (0-indexed)
            suggested_delay: Suggested delay from rate limit header

        Returns:
            Delay in seconds
        """
        if suggested_delay:
            # Use suggested delay from GitHub (e.g., rate limit reset)
            delay = float(suggested_delay)
        else:
            # Exponential backoff: base_delay * (2 ** attempt)
            delay = self.base_delay * (2 ** attempt)

        # Cap at max_delay
        delay = min(delay, self.max_delay)

        # Add jitter if enabled (AWS recommendation to prevent thundering herd)
        if self.jitter:
            delay = delay * random.uniform(0.5, 1.0)

        return delay

    def execute_with_retry(
        self,
        func: Callable[[], T],
        operation_name: str,
        error_classifier: Callable[[Exception], GitHubError] = None
    ) -> T:
        """
        Execute function with retry logic

        Args:
            func: Function to execute
            operation_name: Name for logging/metrics
            error_classifier: Optional custom error classifier

        Returns:
            Result from successful function call

        Raises:
            Exception from last failed attempt
        """
        metrics = self._get_metrics(operation_name)
        circuit = self._get_circuit_breaker(operation_name) if self.enable_circuit_breaker else None

        last_error: Optional[Exception] = None

        for attempt in range(self.max_attempts):
            # Check circuit breaker
            if circuit:
                allowed, reason = circuit.should_allow_request()
                if not allowed:
                    metrics.circuit_breaker_trips += 1
                    logger.warning(
                        f"GitHub request blocked (operation={operation_name}, reason={reason}, "
                        f"circuit_state={circuit.get_state()})"
                    )
                    raise Exception(f"Circuit breaker {reason} for {operation_name}")

            try:
                # Execute the function
                result = func()

                # Success!
                if circuit:
                    circuit.record_success()

                metrics.record_attempt(success=True)

                if attempt > 0:
                    logger.info(
                        f"GitHub retry succeeded (operation={operation_name}, "
                        f"attempt={attempt + 1}, total_attempts={self.max_attempts})"
                    )

                return result

            except Exception as e:
                last_error = e

                # Classify the error
                if error_classifier:
                    github_error = error_classifier(e)
                else:
                    # Default classification for requests exceptions
                    if isinstance(e, requests.exceptions.RequestException):
                        if hasattr(e, 'response') and e.response is not None:
                            github_error = GitHubErrorClassifier.classify_http_error(
                                e.response.status_code,
                                e.response.text,
                                dict(e.response.headers)
                            )
                        else:
                            github_error = GitHubError(
                                error_type=GitHubErrorType.NETWORK_ERROR,
                                message=str(e),
                                is_retryable=True
                            )
                    else:
                        github_error = GitHubError(
                            error_type=GitHubErrorType.UNKNOWN,
                            message=str(e),
                            is_retryable=True
                        )

                # Log the error
                logger.warning(
                    f"GitHub request failed (operation={operation_name}, "
                    f"attempt={attempt + 1}, max_attempts={self.max_attempts}, "
                    f"error_type={github_error.error_type.value}, "
                    f"error_message={str(github_error)}, is_retryable={github_error.is_retryable})"
                )

                # Check if we should retry
                if not github_error.is_retryable:
                    logger.error(
                        f"GitHub permanent error (operation={operation_name}, "
                        f"error_type={github_error.error_type.value}, "
                        f"error_message={str(github_error)})"
                    )
                    if circuit:
                        circuit.record_failure()
                    metrics.record_attempt(success=False, error_type=github_error.error_type)
                    raise

                # Check if we have more attempts
                if attempt >= self.max_attempts - 1:
                    logger.error(
                        f"GitHub retry exhausted (operation={operation_name}, "
                        f"attempts={self.max_attempts}, error_type={github_error.error_type.value}, "
                        f"final_error={str(github_error)})"
                    )
                    if circuit:
                        circuit.record_failure()
                    metrics.record_attempt(success=False, error_type=github_error.error_type)
                    raise

                # Calculate backoff delay
                delay = self._calculate_delay(attempt, github_error.retry_after)

                logger.info(
                    f"GitHub retrying (operation={operation_name}, "
                    f"attempt={attempt + 1}, max_attempts={self.max_attempts}, "
                    f"retry_delay_seconds={round(delay, 2)}, error_type={github_error.error_type.value})"
                )

                # Record metrics before sleeping
                metrics.record_attempt(success=False, error_type=github_error.error_type, wait_time=delay)

                # Wait before retrying
                time.sleep(delay)

        # Should never reach here, but just in case
        if last_error:
            raise last_error

    def execute_gh_command(
        self,
        command: List[str],
        operation_name: str,
        **subprocess_kwargs
    ) -> subprocess.CompletedProcess:
        """
        Execute gh CLI command with retry logic

        Args:
            command: Command as list (e.g., ['gh', 'issue', 'view', '123'])
            operation_name: Name for logging/metrics
            **subprocess_kwargs: Additional kwargs for subprocess.run

        Returns:
            CompletedProcess result

        Raises:
            subprocess.CalledProcessError on final failure
        """
        def run_command():
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True,
                **subprocess_kwargs
            )
            return result

        def classify_error(e: Exception) -> GitHubError:
            if isinstance(e, subprocess.CalledProcessError):
                return GitHubErrorClassifier.classify_cli_error(
                    e.returncode,
                    e.stderr
                )
            return GitHubError(
                error_type=GitHubErrorType.UNKNOWN,
                message=str(e),
                is_retryable=True
            )

        return self.execute_with_retry(run_command, operation_name, classify_error)

    def execute_http_request(
        self,
        method: str,
        url: str,
        operation_name: str,
        **request_kwargs
    ) -> requests.Response:
        """
        Execute HTTP request to GitHub API with retry logic

        Args:
            method: HTTP method (GET, POST, etc.)
            url: Request URL
            operation_name: Name for logging/metrics
            **request_kwargs: Additional kwargs for requests.request

        Returns:
            Response object

        Raises:
            requests.RequestException on final failure
        """
        def make_request():
            response = requests.request(method, url, **request_kwargs)
            response.raise_for_status()
            return response

        return self.execute_with_retry(make_request, operation_name)

    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all retry metrics"""
        return {
            "operations": {name: metrics.to_dict() for name, metrics in self.metrics.items()},
            "circuit_breakers": {
                name: cb.get_state() for name, cb in self.circuit_breakers.items()
            }
        }

    def reset_circuit_breaker(self, operation_name: str):
        """Manually reset circuit breaker for operation"""
        if operation_name in self.circuit_breakers:
            cb = self.circuit_breakers[operation_name]
            cb.state = "closed"
            cb.consecutive_failures = 0
            logger.info(f"Circuit breaker manually reset (operation={operation_name})")


# Global retry handler instance
_default_retry_handler: Optional[GitHubRetryHandler] = None


def get_default_retry_handler() -> GitHubRetryHandler:
    """Get or create the default retry handler"""
    global _default_retry_handler
    if _default_retry_handler is None:
        _default_retry_handler = GitHubRetryHandler()
    return _default_retry_handler


# Convenience functions

def retry_gh_command(command: List[str], operation_name: str, **kwargs) -> subprocess.CompletedProcess:
    """
    Execute gh CLI command with automatic retry

    Example:
        result = retry_gh_command(
            ['gh', 'issue', 'view', '216', '-R', 'owner/repo'],
            operation_name="view_issue_216"
        )
    """
    handler = get_default_retry_handler()
    return handler.execute_gh_command(command, operation_name, **kwargs)


def retry_http_request(method: str, url: str, operation_name: str, **kwargs) -> requests.Response:
    """
    Execute HTTP request to GitHub with automatic retry

    Example:
        response = retry_http_request(
            'GET',
            'https://api.github.com/repos/owner/repo/issues/216',
            operation_name="get_issue_216",
            headers={'Authorization': 'token xyz'}
        )
    """
    handler = get_default_retry_handler()
    return handler.execute_http_request(method, url, operation_name, **kwargs)
