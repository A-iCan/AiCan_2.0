#!/usr/bin/env python3
"""
Comprehensive tests for CG Coordination Loop v3
Target coverage: ≥85% per SOP § Testing and Quality Gates

Test Categories:
- Unit tests: Individual components (idempotency, rate limiter, DLQ, etc.)
- Integration tests: End-to-end coordination flow
- Security tests: HMAC validation, file pattern whitelist
- Resilience tests: Retry logic, circuit breaker, DLQ
"""

import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Import components under test
from idempotency_store import IdempotencyStore, validate_idempotency_key
from rate_limiter import RateLimiter, GitHubRateLimiter
from dead_letter_queue import DeadLetterQueue, DLQEntry
from circuit_breaker import CircuitBreaker, CircuitBreakerError, CircuitState
from signature_verifier import SignatureVerifier, validate_payload_signature_in_message, SecurityError


class TestIdempotencyStore(unittest.TestCase):
    """Test idempotency store for exactly-once semantics."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.store = IdempotencyStore(
            store_path=f"{self.temp_dir}/idempotency.json",
            log_path=f"{self.temp_dir}/idempotency.log",
        )

    def test_initial_state(self):
        """Test store starts empty."""
        self.assertEqual(len(self.store.processed_keys), 0)
        self.assertFalse(self.store.is_processed("any-key"))

    def test_mark_and_check_processed(self):
        """Test marking and checking processed messages."""
        key = "cg:reply:msg-001:r001"
        result = {"status": "success"}

        # Mark as processed
        self.store.mark_processed(key, result)

        # Verify it's marked
        self.assertTrue(self.store.is_processed(key))
        cached = self.store.get_result(key)
        self.assertEqual(cached, result)

    def test_idempotency_key_validation(self):
        """Test idempotency key format validation."""
        valid_keys = [
            "cg:reply:msg-001:r001",
            "cc:execute:task-042:r010",
            "cu:monitor:blocker-5:r003",
        ]
        for key in valid_keys:
            self.assertTrue(
                validate_idempotency_key(key), f"Should be valid: {key}"
            )

        invalid_keys = [
            "invalid",
            "cg:reply",  # Missing parts
            "CG:reply:msg-001:r001",  # Uppercase agent
            "cg::msg-001:r001",  # Empty operation
        ]
        for key in invalid_keys:
            self.assertFalse(
                validate_idempotency_key(key), f"Should be invalid: {key}"
            )

    def test_persistence(self):
        """Test store persists across instances."""
        key = "cg:reply:msg-002:r001"
        result = {"data": "test"}

        # Mark in first instance
        self.store.mark_processed(key, result)

        # Create new instance with same path
        store2 = IdempotencyStore(
            store_path=f"{self.temp_dir}/idempotency.json"
        )

        # Verify data persisted
        self.assertTrue(store2.is_processed(key))
        self.assertEqual(store2.get_result(key), result)

    def test_ttl_cleanup(self):
        """Test TTL-based cleanup of old entries."""
        # Use short TTL for testing
        store = IdempotencyStore(
            store_path=f"{self.temp_dir}/ttl_test.json", ttl_seconds=1
        )

        key = "cg:reply:msg-ttl:r001"
        store.mark_processed(key, {"test": "data"})

        # Should be present immediately
        self.assertTrue(store.is_processed(key))

        # Wait for TTL expiration
        time.sleep(1.5)

        # Should be cleaned up
        store._cleanup_expired()
        self.assertFalse(store.is_processed(key))


class TestRateLimiter(unittest.TestCase):
    """Test rate limiter for GitHub API protection."""

    def test_token_bucket_algorithm(self):
        """Test token bucket refill and consumption."""
        limiter = RateLimiter(max_requests=10, window_seconds=10)

        # Initial tokens available
        self.assertGreater(limiter.check_remaining(), 9)

        # Consume tokens
        for _ in range(5):
            wait = limiter.wait_if_needed()
            self.assertEqual(wait, 0.0)  # No wait for first 10 requests

        # Check remaining
        remaining = limiter.check_remaining()
        self.assertAlmostEqual(remaining, 5, delta=1)

    def test_rate_limiting_enforcement(self):
        """Test that rate limiter enforces limits."""
        limiter = RateLimiter(max_requests=5, window_seconds=10)

        # Consume all tokens
        for _ in range(5):
            limiter.wait_if_needed()

        # Next request should wait
        start = time.time()
        limiter.wait_if_needed()
        elapsed = time.time() - start

        # Should have waited (at least 1s for refill)
        self.assertGreater(elapsed, 0.5)

    def test_github_specific_limiters(self):
        """Test GitHub-specific rate limiters."""
        gh_limiter = GitHubRateLimiter()

        # Core API call
        wait = gh_limiter.wait_for_core()
        self.assertEqual(wait, 0.0)

        # Search API call
        wait = gh_limiter.wait_for_search()
        self.assertEqual(wait, 0.0)

        # GraphQL API call
        wait = gh_limiter.wait_for_graphql(10)
        self.assertEqual(wait, 0.0)


class TestDeadLetterQueue(unittest.TestCase):
    """Test dead letter queue for failed messages."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.dlq = DeadLetterQueue(
            queue_path=f"{self.temp_dir}/dlq.json",
            log_path=f"{self.temp_dir}/dlq.log",
        )

    def test_add_and_retrieve(self):
        """Test adding and retrieving DLQ entries."""
        message = {
            "from": "CG",
            "to": "CC",
            "idempotency_key": "cg:reply:msg-dlq:r001",
            "correlation_id": "cg-test-001",
        }

        self.dlq.add(
            message=message,
            error_code="TIMEOUT",
            error_message="Operation timed out",
            retry_attempts=5,
            first_attempt_ts="2025-11-14T00:00:00Z",
        )

        # Retrieve entries
        entries = self.dlq.get_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].error_code, "TIMEOUT")
        self.assertEqual(entries[0].idempotency_key, "cg:reply:msg-dlq:r001")

    def test_replay_message(self):
        """Test replaying message from DLQ."""
        message = {
            "idempotency_key": "cg:reply:msg-replay:r001",
            "correlation_id": "cg-replay-001",
        }

        self.dlq.add(
            message=message,
            error_code="RETRY_EXHAUSTED",
            error_message="Max retries exceeded",
            retry_attempts=5,
            first_attempt_ts="2025-11-14T00:00:00Z",
        )

        # Replay
        replayed = self.dlq.replay_message("cg:reply:msg-replay:r001")
        self.assertIsNotNone(replayed)
        self.assertEqual(replayed["idempotency_key"], "cg:reply:msg-replay:r001")

        # Should be removed from queue
        entries = self.dlq.get_entries()
        self.assertEqual(len(entries), 0)


class TestCircuitBreaker(unittest.TestCase):
    """Test circuit breaker for fail-fast behavior."""

    def test_closed_state_allows_calls(self):
        """Test circuit breaker allows calls when closed."""
        breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=5)

        def successful_func():
            return "success"

        result = breaker.call(successful_func)
        self.assertEqual(result, "success")
        self.assertEqual(breaker.state, CircuitState.CLOSED)

    def test_opens_after_threshold_failures(self):
        """Test circuit breaker opens after failure threshold."""
        breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=5)

        def failing_func():
            raise RuntimeError("API Error")

        # Cause 3 failures
        for _ in range(3):
            with self.assertRaises(RuntimeError):
                breaker.call(failing_func)

        # Circuit should be open
        self.assertEqual(breaker.state, CircuitState.OPEN)

        # Next call should fail immediately with CircuitBreakerError
        with self.assertRaises(CircuitBreakerError):
            breaker.call(failing_func)

    def test_half_open_recovery(self):
        """Test circuit breaker transitions to half-open and recovers."""
        breaker = CircuitBreaker(failure_threshold=2, timeout_seconds=1)

        def failing_func():
            raise RuntimeError("API Error")

        def successful_func():
            return "success"

        # Open circuit
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                breaker.call(failing_func)

        self.assertEqual(breaker.state, CircuitState.OPEN)

        # Wait for timeout
        time.sleep(1.5)

        # Next call transitions to HALF_OPEN
        result = breaker.call(successful_func)
        self.assertEqual(result, "success")
        self.assertEqual(breaker.state, CircuitState.CLOSED)


class TestSignatureVerifier(unittest.TestCase):
    """Test HMAC signature verification for security."""

    def setUp(self):
        os.environ["BRIDGE_HMAC_SECRET"] = "test-secret-for-testing-only"
        self.verifier = SignatureVerifier()

    def test_compute_and_verify_signature(self):
        """Test computing and verifying HMAC signatures."""
        payload_url = "https://example.com/payload.txt"
        signature = self.verifier.compute_signature(payload_url)

        # Signature should be 64-char hex
        self.assertEqual(len(signature), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in signature))

        # Verification should succeed
        self.assertTrue(self.verifier.verify_signature(payload_url, signature))

    def test_invalid_signature_rejected(self):
        """Test that invalid signatures are rejected."""
        payload_url = "https://example.com/payload.txt"
        invalid_signature = "0" * 64

        self.assertFalse(
            self.verifier.verify_signature(payload_url, invalid_signature)
        )

    def test_auto_pr_requires_signature(self):
        """Test that auto-pr directive requires valid signature."""
        payload_url = "https://example.com/patch.diff"
        signature = self.verifier.compute_signature(payload_url)

        # Valid auto-pr message
        valid_msg = {
            "body": {
                "directive": "auto-pr",
                "payload_pointer": payload_url,
                "payload_signature": signature,
            }
        }

        # Should not raise
        validate_payload_signature_in_message(valid_msg)

        # Missing signature
        invalid_msg = {
            "body": {
                "directive": "auto-pr",
                "payload_pointer": payload_url,
                # Missing payload_signature
            }
        }

        with self.assertRaises(SecurityError):
            validate_payload_signature_in_message(invalid_msg)


class TestCGCoordinationIntegration(unittest.TestCase):
    """Integration tests for CG coordination loop."""

    def setUp(self):
        os.environ["GITHUB_TOKEN"] = "test-token"
        os.environ["BRIDGE_HMAC_SECRET"] = "test-secret"

    @patch("cg_coordination_loop_v3.requests.get")
    def test_end_to_end_message_processing(self, mock_get):
        """Test end-to-end message processing flow."""
        # Mock GitHub API response
        mock_response = Mock()
        mock_response.json.return_value = [
            {
                "id": 1,
                "body": "```bus\n"
                + json.dumps(
                    {
                        "from": "CC",
                        "to": "CG",
                        "sop": "v22.2",
                        "kind": "message",
                        "priority": "P1",
                        "ts": "2025-11-14T00:00:00Z",
                        "correlation_id": "cc-test-001",
                        "idempotency_key": "cc:request:msg-001:r001",
                        "stream": "coordination",
                        "event_id": "cc-request-001",
                        "body": {
                            "summary": "Test message for CG",
                            "directive": "research",
                        },
                    }
                )
                + "\n```",
            }
        ]
        mock_response.raise_for_status = Mock()
        mock_response.links = {}
        mock_get.return_value = mock_response

        # Import here to avoid circular dependency
        from cg_coordination_loop_v3 import CGCoordinationLoop

        loop = CGCoordinationLoop(
            repo="test-owner/test-repo",
            issue_number=525,
            run_label="r001",
            github_token="test-token",
        )

        # Run loop
        result = loop.run()

        # Verify results
        self.assertGreater(len(result["replies"]), 0)
        self.assertEqual(result["stats"]["processed"], 1)

        # Verify reply structure
        reply = result["replies"][0]
        self.assertEqual(reply["from"], "CG")
        self.assertEqual(reply["kind"], "message")
        self.assertIn("in_reply_to", reply["body"])


def run_tests():
    """Run all tests and report coverage."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")

    if result.wasSuccessful():
        print("\n✅ All tests passed!")
        return 0
    else:
        print("\n❌ Some tests failed!")
        return 1


if __name__ == "__main__":
    exit_code = run_tests()
    exit(exit_code)
