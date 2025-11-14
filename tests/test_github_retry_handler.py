"""
Unit tests for GitHub retry handler

Tests error categorization, retry logic, circuit breaker, and metrics.

Correlation: github-retry-backoff-jitter-013SwH94UbKCwAQU2AnnTMAz
SOP: v22.2.3
"""

import subprocess
import time
from unittest.mock import MagicMock, Mock, patch

import pytest
import requests

from aican.github.retry_handler import (
    GitHubCircuitBreaker,
    GitHubError,
    GitHubErrorClassifier,
    GitHubErrorType,
    GitHubRetryHandler,
    RetryMetrics,
)


class TestGitHubErrorClassifier:
    """Test error classification logic"""

    def test_classify_401_authentication_error(self):
        """Test 401 is classified as non-retryable authentication error"""
        error = GitHubErrorClassifier.classify_http_error(401, "Unauthorized")

        assert error.error_type == GitHubErrorType.AUTHENTICATION_ERROR
        assert error.is_retryable is False
        assert error.status_code == 401

    def test_classify_403_primary_rate_limit(self):
        """Test 403 with rate limit headers is classified as primary rate limit"""
        headers = {
            'x-ratelimit-remaining': '0',
            'x-ratelimit-reset': str(int(time.time()) + 60)
        }
        error = GitHubErrorClassifier.classify_http_error(403, "Rate limit exceeded", headers)

        assert error.error_type == GitHubErrorType.RATE_LIMIT_PRIMARY
        assert error.is_retryable is True
        assert error.retry_after is not None
        assert error.retry_after > 0

    def test_classify_403_secondary_rate_limit(self):
        """Test 403 with secondary rate limit message"""
        response_text = "You have exceeded a secondary rate limit"
        error = GitHubErrorClassifier.classify_http_error(403, response_text)

        assert error.error_type == GitHubErrorType.RATE_LIMIT_SECONDARY
        assert error.is_retryable is True
        assert error.retry_after == 60  # Default for secondary

    def test_classify_403_authorization_error(self):
        """Test 403 without rate limit indicators is authorization error"""
        error = GitHubErrorClassifier.classify_http_error(403, "Forbidden")

        assert error.error_type == GitHubErrorType.AUTHORIZATION_ERROR
        assert error.is_retryable is False

    def test_classify_404_not_found(self):
        """Test 404 is classified as non-retryable not found"""
        error = GitHubErrorClassifier.classify_http_error(404, "Not Found")

        assert error.error_type == GitHubErrorType.NOT_FOUND
        assert error.is_retryable is False

    def test_classify_422_validation_error(self):
        """Test 422 is classified as non-retryable validation error"""
        error = GitHubErrorClassifier.classify_http_error(422, "Validation Failed")

        assert error.error_type == GitHubErrorType.VALIDATION_ERROR
        assert error.is_retryable is False

    def test_classify_502_server_error(self):
        """Test 502 is classified as retryable server error"""
        error = GitHubErrorClassifier.classify_http_error(502, "Bad Gateway")

        assert error.error_type == GitHubErrorType.SERVER_ERROR
        assert error.is_retryable is True
        assert error.retry_after == 2

    def test_classify_503_server_error(self):
        """Test 503 is classified as retryable server error"""
        error = GitHubErrorClassifier.classify_http_error(503, "Service Unavailable")

        assert error.error_type == GitHubErrorType.SERVER_ERROR
        assert error.is_retryable is True

    def test_classify_cli_authentication_error(self):
        """Test gh CLI authentication error"""
        error = GitHubErrorClassifier.classify_cli_error(1, "authentication required")

        assert error.error_type == GitHubErrorType.AUTHENTICATION_ERROR
        assert error.is_retryable is False

    def test_classify_cli_rate_limit(self):
        """Test gh CLI rate limit error"""
        stderr = "API rate limit exceeded. Try again in 60 seconds."
        error = GitHubErrorClassifier.classify_cli_error(1, stderr)

        assert error.error_type == GitHubErrorType.RATE_LIMIT_PRIMARY
        assert error.is_retryable is True
        assert error.retry_after == 60

    def test_classify_cli_network_error(self):
        """Test gh CLI network error"""
        error = GitHubErrorClassifier.classify_cli_error(1, "connection timeout")

        assert error.error_type == GitHubErrorType.NETWORK_ERROR
        assert error.is_retryable is True


class TestGitHubCircuitBreaker:
    """Test circuit breaker logic"""

    def test_initial_state_closed(self):
        """Test circuit breaker starts in closed state"""
        cb = GitHubCircuitBreaker(failure_threshold=3)

        allowed, reason = cb.should_allow_request()
        assert allowed is True
        assert reason == "circuit_closed"
        assert cb.state == "closed"

    def test_circuit_opens_after_threshold_failures(self):
        """Test circuit opens after threshold consecutive failures"""
        cb = GitHubCircuitBreaker(failure_threshold=3)

        # Record failures
        for _ in range(3):
            cb.record_failure()

        # Circuit should be open
        assert cb.state == "open"
        allowed, reason = cb.should_allow_request()
        assert allowed is False
        assert reason == "circuit_open"

    def test_circuit_stays_closed_with_success(self):
        """Test circuit stays closed when interspersed with successes"""
        cb = GitHubCircuitBreaker(failure_threshold=3)

        cb.record_failure()
        cb.record_failure()
        cb.record_success()  # Reset consecutive failures
        cb.record_failure()

        # Should still be closed
        assert cb.state == "closed"

    def test_circuit_transitions_to_half_open_after_timeout(self):
        """Test circuit transitions to half-open after recovery timeout"""
        cb = GitHubCircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

        # Open the circuit
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "open"

        # Wait for recovery timeout
        time.sleep(0.15)

        # Should transition to half-open
        allowed, reason = cb.should_allow_request()
        assert allowed is True
        assert reason == "circuit_half_open"
        assert cb.state == "half_open"

    def test_half_open_closes_on_success(self):
        """Test circuit closes from half-open after success"""
        cb = GitHubCircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

        # Open the circuit
        cb.record_failure()
        cb.record_failure()

        # Wait and transition to half-open
        time.sleep(0.15)
        cb.should_allow_request()

        # Record success - should close
        cb.record_success()
        assert cb.state == "closed"

    def test_half_open_reopens_on_failure(self):
        """Test circuit reopens from half-open on failure"""
        cb = GitHubCircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

        # Open the circuit
        cb.record_failure()
        cb.record_failure()

        # Wait and transition to half-open
        time.sleep(0.15)
        cb.should_allow_request()

        # Record failure - should reopen
        cb.record_failure()
        assert cb.state == "open"


class TestRetryMetrics:
    """Test metrics tracking"""

    def test_metrics_initialization(self):
        """Test metrics are initialized correctly"""
        metrics = RetryMetrics(operation_name="test_operation")

        assert metrics.operation_name == "test_operation"
        assert metrics.total_attempts == 0
        assert metrics.successful_retries == 0
        assert metrics.failed_retries == 0

    def test_record_successful_attempt(self):
        """Test recording successful attempt"""
        metrics = RetryMetrics(operation_name="test_op")
        metrics.record_attempt(success=True)

        assert metrics.total_attempts == 1
        assert metrics.successful_retries == 1
        assert metrics.failed_retries == 0

    def test_record_failed_attempt_with_error_type(self):
        """Test recording failed attempt with error type"""
        metrics = RetryMetrics(operation_name="test_op")
        metrics.record_attempt(
            success=False,
            error_type=GitHubErrorType.RATE_LIMIT_SECONDARY,
            wait_time=2.5
        )

        assert metrics.total_attempts == 1
        assert metrics.successful_retries == 0
        assert metrics.failed_retries == 1
        assert metrics.rate_limit_hits == 1
        assert metrics.total_wait_time == 2.5
        assert metrics.error_counts[GitHubErrorType.RATE_LIMIT_SECONDARY.value] == 1

    def test_metrics_to_dict(self):
        """Test converting metrics to dictionary"""
        metrics = RetryMetrics(operation_name="test_op")
        metrics.record_attempt(success=False, error_type=GitHubErrorType.NETWORK_ERROR, wait_time=1.5)
        metrics.record_attempt(success=True)

        data = metrics.to_dict()

        assert data["operation"] == "test_op"
        assert data["total_attempts"] == 2
        assert data["successful_retries"] == 1
        assert data["failed_retries"] == 1
        assert data["total_wait_time_seconds"] == 1.5


class TestGitHubRetryHandler:
    """Test retry handler logic"""

    def test_successful_first_attempt(self):
        """Test function succeeds on first attempt (no retries needed)"""
        handler = GitHubRetryHandler(max_attempts=4)

        mock_func = Mock(return_value="success")
        result = handler.execute_with_retry(mock_func, "test_operation")

        assert result == "success"
        assert mock_func.call_count == 1

        # Check metrics
        metrics = handler._get_metrics("test_operation")
        assert metrics.total_attempts == 1
        assert metrics.successful_retries == 1

    def test_retry_on_transient_error(self):
        """Test retry on transient error (network error)"""
        handler = GitHubRetryHandler(max_attempts=3, base_delay=0.01, jitter=False)

        # Mock function that fails twice then succeeds
        mock_func = Mock(side_effect=[
            requests.exceptions.ConnectionError("Network error"),
            requests.exceptions.ConnectionError("Network error"),
            "success"
        ])

        result = handler.execute_with_retry(mock_func, "test_operation")

        assert result == "success"
        assert mock_func.call_count == 3

        # Check metrics
        metrics = handler._get_metrics("test_operation")
        assert metrics.total_attempts == 3
        assert metrics.successful_retries == 1
        assert metrics.failed_retries == 2

    def test_no_retry_on_permanent_error(self):
        """Test no retry on permanent error (404)"""
        handler = GitHubRetryHandler(max_attempts=4)

        # Create a mock response for 404
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_response.headers = {}

        error = requests.exceptions.HTTPError()
        error.response = mock_response

        mock_func = Mock(side_effect=error)

        with pytest.raises(requests.exceptions.HTTPError):
            handler.execute_with_retry(mock_func, "test_operation")

        # Should only try once (no retries for permanent errors)
        assert mock_func.call_count == 1

    def test_secondary_rate_limit_recovery(self):
        """
        CRITICAL TEST: Test recovery from 403 secondary rate limit

        This simulates the scenario described in the requirements:
        - Hit secondary rate limit (403)
        - Classify as transient error
        - Retry with exponential backoff
        - Eventually succeed
        """
        handler = GitHubRetryHandler(max_attempts=4, base_delay=0.01, jitter=False)

        # Create mock responses for secondary rate limit
        mock_response_403 = Mock()
        mock_response_403.status_code = 403
        mock_response_403.text = "You have exceeded a secondary rate limit"
        mock_response_403.headers = {}

        # Fail with secondary rate limit 2 times, then succeed
        error_403 = requests.exceptions.HTTPError()
        error_403.response = mock_response_403

        mock_func = Mock(side_effect=[
            error_403,
            error_403,
            "success"
        ])

        result = handler.execute_with_retry(mock_func, "test_secondary_rate_limit")

        # Should succeed after retries
        assert result == "success"
        assert mock_func.call_count == 3

        # Check metrics
        metrics = handler._get_metrics("test_secondary_rate_limit")
        assert metrics.total_attempts == 3
        assert metrics.rate_limit_hits == 2  # Two rate limit hits
        assert metrics.successful_retries == 1
        assert metrics.failed_retries == 2

    def test_exponential_backoff_timing(self):
        """Test exponential backoff timing (2s, 4s, 8s, 16s)"""
        handler = GitHubRetryHandler(
            max_attempts=4,
            base_delay=2.0,
            max_delay=16.0,
            jitter=False  # Disable jitter for predictable testing
        )

        # Test delay calculation for each attempt
        assert handler._calculate_delay(0) == 2.0  # 2 * (2^0) = 2
        assert handler._calculate_delay(1) == 4.0  # 2 * (2^1) = 4
        assert handler._calculate_delay(2) == 8.0  # 2 * (2^2) = 8
        assert handler._calculate_delay(3) == 16.0  # 2 * (2^3) = 16
        assert handler._calculate_delay(4) == 16.0  # Capped at max_delay

    def test_jitter_reduces_delay(self):
        """Test jitter reduces delay by 50-100%"""
        handler = GitHubRetryHandler(base_delay=10.0, jitter=True)

        delays = [handler._calculate_delay(0) for _ in range(100)]

        # All delays should be between 5.0 and 10.0 (50-100% of 10.0)
        assert all(5.0 <= d <= 10.0 for d in delays)
        # Should have some variation (not all the same)
        assert len(set(delays)) > 10

    def test_circuit_breaker_prevents_hot_loops(self):
        """
        CRITICAL TEST: Test circuit breaker prevents hot loops

        This ensures that persistent failures don't cause infinite retries
        """
        handler = GitHubRetryHandler(
            max_attempts=10,  # High attempt count
            enable_circuit_breaker=True,
            circuit_breaker_threshold=3  # Open after 3 failures
        )

        # Always fail
        mock_func = Mock(side_effect=requests.exceptions.ConnectionError("Network error"))

        # First set of attempts - should exhaust retries and open circuit
        with pytest.raises(requests.exceptions.ConnectionError):
            handler.execute_with_retry(mock_func, "test_circuit")

        # Circuit should be open now
        circuit = handler._get_circuit_breaker("test_circuit")
        assert circuit.state == "open"

        # Next attempt should fail immediately due to circuit breaker
        with pytest.raises(Exception, match="Circuit breaker"):
            handler.execute_with_retry(mock_func, "test_circuit")

        # Check metrics
        metrics = handler._get_metrics("test_circuit")
        assert metrics.circuit_breaker_trips >= 1

    def test_execute_gh_command_success(self):
        """Test executing gh command successfully"""
        handler = GitHubRetryHandler()

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = subprocess.CompletedProcess(
                args=['gh', 'issue', 'view', '123'],
                returncode=0,
                stdout="Issue #123",
                stderr=""
            )

            result = handler.execute_gh_command(
                ['gh', 'issue', 'view', '123'],
                operation_name="view_issue"
            )

            assert result.returncode == 0
            assert result.stdout == "Issue #123"

    def test_execute_gh_command_retry_on_rate_limit(self):
        """Test gh command retries on rate limit"""
        handler = GitHubRetryHandler(max_attempts=3, base_delay=0.01)

        with patch('subprocess.run') as mock_run:
            # Fail with rate limit twice, then succeed
            mock_run.side_effect = [
                subprocess.CalledProcessError(
                    1,
                    ['gh', 'issue', 'view', '123'],
                    stderr="API rate limit exceeded. Try again in 60 seconds."
                ),
                subprocess.CalledProcessError(
                    1,
                    ['gh', 'issue', 'view', '123'],
                    stderr="API rate limit exceeded. Try again in 60 seconds."
                ),
                subprocess.CompletedProcess(
                    args=['gh', 'issue', 'view', '123'],
                    returncode=0,
                    stdout="Issue #123",
                    stderr=""
                )
            ]

            result = handler.execute_gh_command(
                ['gh', 'issue', 'view', '123'],
                operation_name="view_issue"
            )

            assert result.returncode == 0
            assert mock_run.call_count == 3

    def test_metrics_summary(self):
        """Test getting metrics summary"""
        handler = GitHubRetryHandler()

        # Execute some operations
        mock_func = Mock(return_value="success")
        handler.execute_with_retry(mock_func, "op1")
        handler.execute_with_retry(mock_func, "op2")

        summary = handler.get_metrics_summary()

        assert "operations" in summary
        assert "circuit_breakers" in summary
        assert "op1" in summary["operations"]
        assert "op2" in summary["operations"]

    def test_manual_circuit_breaker_reset(self):
        """Test manually resetting circuit breaker"""
        handler = GitHubRetryHandler(circuit_breaker_threshold=2)

        # Open the circuit
        circuit = handler._get_circuit_breaker("test_op")
        circuit.record_failure()
        circuit.record_failure()
        assert circuit.state == "open"

        # Reset manually
        handler.reset_circuit_breaker("test_op")
        assert circuit.state == "closed"
        assert circuit.consecutive_failures == 0


class TestEdgeCases:
    """Test edge cases and error conditions"""

    def test_zero_max_attempts_raises_error(self):
        """Test that zero max_attempts is handled"""
        handler = GitHubRetryHandler(max_attempts=0)
        mock_func = Mock(return_value="success")

        # Should not execute at all
        with pytest.raises(Exception):
            handler.execute_with_retry(mock_func, "test_op")

    def test_negative_delay_handled(self):
        """Test negative delay from retry_after is handled"""
        # Create error with past reset time (negative delay)
        headers = {
            'x-ratelimit-remaining': '0',
            'x-ratelimit-reset': str(int(time.time()) - 60)  # 60 seconds ago
        }
        error = GitHubErrorClassifier.classify_http_error(403, "Rate limit", headers)

        # Delay should be at least 1 second
        assert error.retry_after >= 1

    def test_missing_headers_handled(self):
        """Test missing rate limit headers are handled gracefully"""
        error = GitHubErrorClassifier.classify_http_error(
            403,
            "Rate limit exceeded",
            headers=None
        )

        # Should still classify correctly
        assert error.error_type == GitHubErrorType.RATE_LIMIT_SECONDARY
        assert error.is_retryable is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
