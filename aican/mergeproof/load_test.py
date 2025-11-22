"""
MergeProof SaaS Load Testing Framework

Purpose: Validate system performance under realistic load
Measures: Latency (P50/P95/P99), throughput, error rate
Framework: Locust (Python-based load testing)

Usage:
  # Start load test with locust UI
  locust -f aican/mergeproof/load_test.py --host=http://localhost:8000

  # Or run headless
  locust -f aican/mergeproof/load_test.py --host=http://localhost:8000 \
    --users=50 --spawn-rate=5 --run-time=5m --headless
"""

import random
import string
from locust import HttpUser, task, between, events
import json
import time
import threading

# Shared state for multi-tenant registration with serialization lock
# Each thread registers unique tenant; lock serializes to prevent race conditions
API_KEYS = {}  # Dict mapping thread_id -> api_key
_registration_lock = threading.Lock()
_thread_id_counter = 0


class MergeProofUser(HttpUser):
    """Simulated user interacting with MergeProof SaaS API."""

    wait_time = between(1, 3)  # Wait 1-3 seconds between requests

    def on_start(self):
        """Setup: Create tenant and get API key (serialized per-thread registration)."""
        # Assign unique ID to this thread and register unique tenant
        global _thread_id_counter

        with _registration_lock:
            thread_id = _thread_id_counter
            _thread_id_counter += 1

            # Register a unique test tenant for this thread
            response = self.client.post(
                "/v1/mergeproof/register-repo",
                json={
                    "name": f"load-test-thread-{thread_id}/repo",
                    "description": f"Load test tenant for thread {thread_id}",
                    "contact_email": f"loadtest-{thread_id}@example.com"
                }
            )

            if response.status_code == 200:
                tenant = response.json()
                self.api_key = tenant['api_key']
                API_KEYS[thread_id] = self.api_key
                print(f"✅ Thread {thread_id}: Created tenant with API key: {self.api_key[:20]}...")
            else:
                # Log failure but don't raise exception - allow test to continue
                print(f"⚠️ Thread {thread_id}: Failed to register tenant: {response.status_code}")
                # Try again immediately
                response = self.client.post(
                    "/v1/mergeproof/register-repo",
                    json={
                        "name": f"load-test-thread-{thread_id}-retry/repo",
                        "description": f"Load test tenant for thread {thread_id} (retry)",
                        "contact_email": f"loadtest-{thread_id}-retry@example.com"
                    }
                )
                if response.status_code == 200:
                    tenant = response.json()
                    self.api_key = tenant['api_key']
                    API_KEYS[thread_id] = self.api_key
                    print(f"✅ Thread {thread_id}: Created tenant (retry) with API key: {self.api_key[:20]}...")
                else:
                    print(f"⚠️ Thread {thread_id}: Tenant registration retry also failed: {response.status_code}")
                    # Use a placeholder API key to allow test to continue
                    self.api_key = f"error-thread-{thread_id}"
                    API_KEYS[thread_id] = self.api_key
    
    @task(3)
    def health_check(self):
        """Health check endpoint (30% of requests)."""
        self.client.get(
            "/v1/mergeproof/health",
            name="/v1/mergeproof/health"
        )
    
    @task(7)
    def evaluate_ci_pass(self):
        """CI evaluation with passing tests (70% of requests)."""
        # Simulate various test pass rates
        test_count = random.choice([10, 20, 50, 100])
        test_passed = int(test_count * random.choice([0.8, 0.9, 0.95]))
        test_failed = test_count - test_passed
        test_skipped = random.randint(0, 5)

        payload = {
            "repo_name": f"test-repo-{random.randint(1, 100)}",
            "commit_sha": ''.join(random.choices(string.hexdigits[:16], k=40)),
            "branch": random.choice(["main", "develop", "feature/test"]),
            "pull_request_number": random.randint(1, 1000),
            "test_count": test_count,
            "test_passed": test_passed,
            "test_failed": test_failed,
            "test_skipped": test_skipped,
            "duration_seconds": random.uniform(30, 300),
            "flake_score": random.uniform(0.0, 0.3),
            "coverage_percent": random.uniform(60, 95),
            "files_changed": random.randint(1, 50),
            "lines_changed": random.randint(10, 1000),
        }

        # Use thread-local API key
        headers = {"Authorization": f"Bearer {_thread_local.api_key}"}

        self.client.post(
            "/v1/mergeproof/evaluate-ci",
            json=payload,
            headers=headers,
            name="/v1/mergeproof/evaluate-ci [pass]"
        )
    
    @task(2)
    def evaluate_ci_fail(self):
        """CI evaluation with failing tests (20% of requests)."""
        test_count = random.choice([10, 20, 50])
        test_passed = int(test_count * random.choice([0.3, 0.5, 0.7]))
        test_failed = test_count - test_passed
        test_skipped = random.randint(0, 5)

        payload = {
            "repo_name": f"test-repo-{random.randint(1, 100)}",
            "commit_sha": ''.join(random.choices(string.hexdigits[:16], k=40)),
            "branch": random.choice(["main", "develop", "feature/test"]),
            "pull_request_number": random.randint(1, 1000),
            "test_count": test_count,
            "test_passed": test_passed,
            "test_failed": test_failed,
            "test_skipped": test_skipped,
            "duration_seconds": random.uniform(30, 300),
            "flake_score": random.uniform(0.5, 1.0),
            "coverage_percent": random.uniform(30, 60),
            "files_changed": random.randint(1, 50),
            "lines_changed": random.randint(10, 1000),
        }

        # Use thread-local API key
        headers = {"Authorization": f"Bearer {_thread_local.api_key}"}

        self.client.post(
            "/v1/mergeproof/evaluate-ci",
            json=payload,
            headers=headers,
            name="/v1/mergeproof/evaluate-ci [fail]"
        )


# Event handlers for reporting
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Print test start info."""
    print("\n" + "=" * 80)
    print("MERGEPROOF SAAS LOAD TEST STARTED")
    print("=" * 80)
    print(f"Target: {environment.host}")
    # Handle both old and new Locust API versions
    user_count = getattr(environment, 'user_count', None)
    if user_count is None and hasattr(environment, 'runner'):
        user_count = environment.runner.target_user_count
    print(f"Users: {user_count}")
    spawn_rate = getattr(environment, 'spawn_rate', 'unknown')
    print(f"Spawn rate: {spawn_rate} users/sec")
    print("=" * 80 + "\n")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Print test results summary."""
    print("\n" + "=" * 80)
    print("MERGEPROOF SAAS LOAD TEST RESULTS")
    print("=" * 80)
    
    stats = environment.stats
    
    # Calculate metrics
    print("\nREQUEST STATISTICS:")
    print(f"  Total requests: {stats.total.num_requests}")
    print(f"  Total failures: {stats.total.num_failures}")
    print(f"  Error rate: {(stats.total.num_failures / stats.total.num_requests * 100):.2f}%")
    print(f"  Success rate: {((stats.total.num_requests - stats.total.num_failures) / stats.total.num_requests * 100):.2f}%")
    
    print("\nLATENCY METRICS (milliseconds):")
    print(f"  Min: {stats.total.min_response_time:.0f}ms")
    print(f"  Avg: {stats.total.avg_response_time:.0f}ms")
    print(f"  Max: {stats.total.max_response_time:.0f}ms")
    print(f"  P50: {stats.total.get_response_time_percentile(0.5):.0f}ms")
    print(f"  P95: {stats.total.get_response_time_percentile(0.95):.0f}ms")
    print(f"  P99: {stats.total.get_response_time_percentile(0.99):.0f}ms")
    
    print(f"\nTHROUGHPUT:")
    print(f"  RPS: {stats.total.total_rps:.1f} requests/second")
    
    print("\nENDPOINT BREAKDOWN:")
    for name, stat in stats.entries.items():
        if stat.num_requests > 0:
            error_rate = (stat.num_failures / stat.num_requests * 100) if stat.num_requests > 0 else 0
            print(f"  {name}")
            print(f"    Requests: {stat.num_requests}")
            print(f"    Avg latency: {stat.avg_response_time:.0f}ms")
            print(f"    P95: {stat.get_response_time_percentile(0.95):.0f}ms")
            print(f"    Error rate: {error_rate:.2f}%")
    
    # Pass/fail criteria
    print("\n" + "=" * 80)
    print("PERFORMANCE CRITERIA:")
    print("=" * 80)
    
    p95_latency = stats.total.get_response_time_percentile(0.95)
    success_rate = ((stats.total.num_requests - stats.total.num_failures) / stats.total.num_requests * 100)
    
    criteria = [
        ("P95 latency < 5000ms", p95_latency < 5000, p95_latency),
        ("P99 latency < 10000ms", stats.total.get_response_time_percentile(0.99) < 10000, stats.total.get_response_time_percentile(0.99)),
        ("Success rate > 99%", success_rate > 99, success_rate),
        ("Error rate < 1%", (stats.total.num_failures / stats.total.num_requests * 100) < 1, (stats.total.num_failures / stats.total.num_requests * 100))
    ]
    
    all_passed = True
    for criterion, passed, value in criteria:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {criterion} ({value:.2f})")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 80)
    if all_passed:
        print("VERDICT: ✅ SYSTEM READY FOR PRODUCTION")
    else:
        print("VERDICT: ❌ NEEDS OPTIMIZATION BEFORE PRODUCTION")
    print("=" * 80 + "\n")
