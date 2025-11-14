"""
Rate Limiter - GitHub API Protection
Token bucket algorithm for respecting GitHub API limits.

GitHub Limits:
- Authenticated: 5000 requests/hour
- Search API: 30 requests/minute
- GraphQL: 5000 points/hour

Reference: Google Borg admission control pattern
"""

import time
from datetime import datetime, timezone
from typing import Optional


class RateLimiter:
    """
    Token bucket rate limiter with exponential backoff.

    Algorithm:
    1. Bucket starts with max_requests tokens
    2. Each request consumes 1 token
    3. Tokens refill at rate: max_requests / window_seconds
    4. If bucket empty, wait until next token available
    """

    def __init__(
        self,
        max_requests: int = 4500,  # 90% of GitHub's 5000 limit
        window_seconds: int = 3600,  # 1 hour
        burst_size: Optional[int] = None,
    ):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum requests per window
            window_seconds: Time window in seconds
            burst_size: Allow bursts up to this size (default: max_requests)
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.burst_size = burst_size or max_requests
        self.tokens = float(self.burst_size)
        self.last_refill = time.time()
        self.refill_rate = max_requests / window_seconds  # tokens per second

        # Statistics
        self.total_requests = 0
        self.total_waits = 0
        self.total_wait_seconds = 0.0

    def _refill_tokens(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self.last_refill
        new_tokens = elapsed * self.refill_rate
        self.tokens = min(self.burst_size, self.tokens + new_tokens)
        self.last_refill = now

    def wait_if_needed(self, tokens_needed: int = 1) -> float:
        """
        Wait if rate limit exceeded, return wait time.

        Args:
            tokens_needed: Number of tokens to consume

        Returns:
            Wait time in seconds (0 if no wait needed)
        """
        self._refill_tokens()

        if self.tokens >= tokens_needed:
            self.tokens -= tokens_needed
            self.total_requests += 1
            return 0.0

        # Calculate wait time for next token
        tokens_deficit = tokens_needed - self.tokens
        wait_seconds = tokens_deficit / self.refill_rate

        print(
            f"Rate limit: waiting {wait_seconds:.2f}s "
            f"(tokens: {self.tokens:.2f}/{self.burst_size})"
        )
        time.sleep(wait_seconds)

        # Refill after wait
        self._refill_tokens()
        self.tokens -= tokens_needed
        self.total_requests += 1
        self.total_waits += 1
        self.total_wait_seconds += wait_seconds

        return wait_seconds

    def check_remaining(self) -> float:
        """
        Check remaining tokens without consuming.

        Returns:
            Number of tokens available
        """
        self._refill_tokens()
        return self.tokens

    def reset(self) -> None:
        """Reset rate limiter (useful for testing)."""
        self.tokens = float(self.burst_size)
        self.last_refill = time.time()

    def stats(self) -> dict:
        """
        Return rate limiter statistics.

        Returns:
            Dict with total_requests, total_waits, avg_wait_seconds, etc.
        """
        return {
            "total_requests": self.total_requests,
            "total_waits": self.total_waits,
            "total_wait_seconds": round(self.total_wait_seconds, 2),
            "avg_wait_seconds": (
                round(self.total_wait_seconds / self.total_waits, 2)
                if self.total_waits > 0
                else 0
            ),
            "current_tokens": round(self.tokens, 2),
            "max_requests_per_hour": self.max_requests,
            "efficiency": (
                round((self.total_requests - self.total_waits) / self.total_requests, 2)
                if self.total_requests > 0
                else 1.0
            ),
        }


class GitHubRateLimiter:
    """
    GitHub-specific rate limiter with multiple limits.

    Handles:
    - Core API: 5000 req/hour
    - Search API: 30 req/minute
    - GraphQL: 5000 points/hour
    """

    def __init__(self):
        self.core_limiter = RateLimiter(max_requests=4500, window_seconds=3600)
        self.search_limiter = RateLimiter(max_requests=27, window_seconds=60)
        self.graphql_limiter = RateLimiter(max_requests=4500, window_seconds=3600)

    def wait_for_core(self, requests: int = 1) -> float:
        """Wait if needed for Core API limit."""
        return self.core_limiter.wait_if_needed(requests)

    def wait_for_search(self, requests: int = 1) -> float:
        """Wait if needed for Search API limit."""
        return self.search_limiter.wait_if_needed(requests)

    def wait_for_graphql(self, points: int) -> float:
        """Wait if needed for GraphQL API limit."""
        return self.graphql_limiter.wait_if_needed(points)

    def stats(self) -> dict:
        """Return statistics for all limiters."""
        return {
            "core_api": self.core_limiter.stats(),
            "search_api": self.search_limiter.stats(),
            "graphql_api": self.graphql_limiter.stats(),
        }


# Example usage
if __name__ == "__main__":
    limiter = RateLimiter(max_requests=10, window_seconds=60)

    print("Testing rate limiter with 10 req/60s limit...")
    for i in range(15):
        start = time.time()
        wait_time = limiter.wait_if_needed()
        elapsed = time.time() - start
        print(
            f"Request {i+1}: waited {wait_time:.2f}s, "
            f"tokens remaining: {limiter.check_remaining():.2f}"
        )

    print(f"\nFinal stats: {limiter.stats()}")

    # GitHub-specific example
    print("\n" + "=" * 50)
    print("GitHub Rate Limiter Example")
    print("=" * 50)

    gh_limiter = GitHubRateLimiter()
    print("Simulating 10 Core API calls...")
    for i in range(10):
        gh_limiter.wait_for_core()
        print(f"Core API call {i+1} completed")

    print(f"\nGitHub limiter stats:\n{gh_limiter.stats()}")
