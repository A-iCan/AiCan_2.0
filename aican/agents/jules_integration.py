#!/usr/bin/env python3
"""
Jules API Integration Module

Provides Jules API client for CORE SUBAGENTS (GemmieAgent, TU, PCA).
Event-driven architecture to respect 300 tasks/day limit.

Based on working implementation from:
/Users/nguythe/DevAge/blackjack-multiplayer-ais/dispatch_jules_correct.py

SOP v23.0 Compliance:
- Event-driven (NOT polling)
- Capacity tracking (300 daily task limit)
- Strategic coordination only
"""

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import requests
from pydantic import BaseModel, Field


class JulesSessionResult(BaseModel):
    """Result from Jules API session creation."""

    status: str  # "success" or "error"
    session_id: Optional[str] = None
    state: Optional[str] = None  # PLANNING, IN_PROGRESS, AWAITING_USER_FEEDBACK, COMPLETED
    http_status: Optional[int] = None
    error: Optional[str] = None
    monitor_url: str = "https://jules.google.com"
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class JulesClient:
    """
    Jules API Client for event-driven task dispatch.

    Usage:
        client = JulesClient()
        result = client.dispatch_task(
            prompt="Create comprehensive tests...",
            title="Test Generation"
        )

        if result.status == "success":
            print(f"Session: {result.session_id}")
            print(f"Monitor: {result.monitor_url}")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        source_repo: str = "sources/github/teano-uTTu-9788/AiCan_2.0",
        starting_branch: str = "main",
        daily_task_limit: int = 300,
        default_automation_mode: str = "AUTO_CREATE_PR"
    ):
        """
        Initialize Jules API client.

        Args:
            api_key: Jules API key (defaults to JULES_API_KEY env var)
            source_repo: GitHub repo in format sources/github/owner/repo
            starting_branch: Git branch to work from
            daily_task_limit: Maximum tasks per day (Jules Ultra = 300)
            default_automation_mode: Default automation mode for PRs ("AUTO_CREATE_PR" or None)
        """
        self.api_key = api_key or os.getenv("JULES_API_KEY")
        self.api_endpoint = "https://jules.googleapis.com/v1alpha/sessions"
        self.source_repo = source_repo
        self.starting_branch = starting_branch
        self.daily_task_limit = daily_task_limit
        self.default_automation_mode = default_automation_mode

        # Capacity tracking
        self.daily_task_count = 0
        self.task_count_reset_time = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        # Session history
        self.session_history: list[JulesSessionResult] = []

    def _reset_daily_count_if_needed(self):
        """Reset daily task count at midnight UTC."""
        now = datetime.now(timezone.utc)
        if now.date() > self.task_count_reset_time.date():
            self.daily_task_count = 0
            self.task_count_reset_time = now.replace(
                hour=0, minute=0, second=0, microsecond=0
            )

    def check_capacity(self) -> tuple[bool, int, int]:
        """
        Check Jules API capacity.

        Returns:
            Tuple of (has_capacity, used_count, remaining_count)
        """
        self._reset_daily_count_if_needed()
        has_capacity = self.daily_task_count < self.daily_task_limit
        remaining = self.daily_task_limit - self.daily_task_count
        return (has_capacity, self.daily_task_count, remaining)

    def dispatch_task(
        self,
        prompt: str,
        title: str,
        automation_mode: Optional[str] = None,
        timeout: int = 30
    ) -> JulesSessionResult:
        """
        Dispatch task to Jules API.

        Args:
            prompt: Detailed task instructions
            title: Short description (max 80 chars)
            automation_mode: "AUTO_CREATE_PR" to auto-create PRs (default), or None to disable
            timeout: Request timeout in seconds

        Returns:
            JulesSessionResult with session ID or error
        """

        # Check capacity
        has_capacity, used, remaining = self.check_capacity()
        if not has_capacity:
            return JulesSessionResult(
                status="error",
                error=f"Daily Jules capacity exceeded: {used}/{self.daily_task_limit} (0 remaining)"
            )

        # Check API key
        if not self.api_key:
            return JulesSessionResult(
                status="error",
                error="JULES_API_KEY not configured (set env var or pass to __init__)"
            )

        # Build payload with automationMode support
        sourceContext = {
            "source": self.source_repo,
            "githubRepoContext": {
                "startingBranch": self.starting_branch
            }
        }
        
        # Add automationMode (defaults to instance default, typically "AUTO_CREATE_PR")
        # User can override per-task by passing automation_mode parameter
        mode = automation_mode if automation_mode is not None else self.default_automation_mode
        if mode:
            sourceContext["automationMode"] = mode
        
        payload = {
            "prompt": prompt,
            "title": title[:80],  # Enforce 80 char limit
            "sourceContext": sourceContext
        }

        try:
            # Make request with X-Goog-Api-Key header (Google API Key auth)
            response = requests.post(
                self.api_endpoint,
                headers={
                    "Content-Type": "application/json",
                    "X-Goog-Api-Key": self.api_key
                },
                json=payload,
                timeout=timeout
            )

            if response.status_code == 200:
                data = response.json()
                session_id = data.get("name", "").replace("sessions/", "")
                state = data.get("state")

                # Increment usage counter
                self.daily_task_count += 1

                result = JulesSessionResult(
                    status="success",
                    session_id=session_id,
                    state=state,
                    http_status=200
                )

                # Track history
                self.session_history.append(result)

                return result

            else:
                # Parse error
                error_data = response.json() if response.text else {}
                error_msg = error_data.get("error", {}).get("message", response.text[:200])

                return JulesSessionResult(
                    status="error",
                    http_status=response.status_code,
                    error=error_msg
                )

        except requests.exceptions.Timeout:
            return JulesSessionResult(
                status="error",
                error=f"Request timeout after {timeout}s"
            )

        except Exception as e:
            return JulesSessionResult(
                status="error",
                error=f"Exception: {str(e)[:200]}"
            )

    def get_session_status(self, session_id: str, timeout: int = 10) -> Optional[Dict[str, Any]]:
        """
        Get status of Jules session.

        Args:
            session_id: Jules session ID
            timeout: Request timeout

        Returns:
            Session data dict or None if error
        """

        if not self.api_key:
            return None

        try:
            response = requests.get(
                f"{self.api_endpoint}/{session_id}",
                headers={"X-Goog-Api-Key": self.api_key},
                timeout=timeout
            )

            if response.status_code == 200:
                return response.json()
            else:
                return None

        except Exception:
            return None

    def get_capacity_status(self) -> Dict[str, Any]:
        """
        Get current capacity status.

        Returns:
            Dict with capacity metrics
        """
        has_capacity, used, remaining = self.check_capacity()

        return {
            "has_capacity": has_capacity,
            "daily_limit": self.daily_task_limit,
            "used_today": used,
            "remaining_today": remaining,
            "usage_percent": (used / self.daily_task_limit * 100) if self.daily_task_limit > 0 else 0,
            "reset_time": self.task_count_reset_time.isoformat(),
            "total_sessions": len(self.session_history)
        }


# Convenience function for quick testing
def test_jules_client():
    """Test Jules API client."""

    print("=== Jules API Client Test ===\n")

    # Initialize client
    client = JulesClient()

    # Check capacity
    capacity = client.get_capacity_status()
    print(f"Capacity Status:")
    print(json.dumps(capacity, indent=2))
    print()

    # Test dispatch
    result = client.dispatch_task(
        prompt="""
        Test Jules API integration from GemmieAgent.

        Task: Create a simple test file that verifies Jules API connectivity.

        Steps:
        1. Create tests/jules_api_test.py
        2. Import requests library
        3. Write test function that verifies Jules endpoint is reachable
        4. Add success message

        Expected output: Working test file in tests/ directory
        """,
        title="Jules API Integration Test"
    )

    print(f"Dispatch Result:")
    print(json.dumps(result.model_dump(), indent=2))
    print()

    if result.status == "success":
        print(f"✅ Success! Session ID: {result.session_id}")
        print(f"Monitor at: {result.monitor_url}")
    else:
        print(f"❌ Error: {result.error}")

    # Updated capacity
    capacity_after = client.get_capacity_status()
    print(f"\nCapacity After Dispatch:")
    print(json.dumps(capacity_after, indent=2))


if __name__ == "__main__":
    test_jules_client()
