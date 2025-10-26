"""
Minimal outbox writer for safe local agent-to-bus communication.

This module provides an append-only JSONL primitive for agents to post messages
to the outbox without requiring user relay. The cgcu-bridge daemon will then
forward these messages to the main message bus.

Security:
- Append-only operations (no read/modify)
- File permissions validated by bridge daemon
- No secrets written to outbox
- Messages require HMAC or JWT validation before bus ingestion
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import fcntl


# Default outbox path - can be overridden via env var
DEFAULT_OUTBOX_PATH = "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"


def write_to_outbox(
    message_type: str,
    content: Dict[str, Any],
    agent_id: str,
    correlation_id: Optional[str] = None,
    outbox_path: Optional[str] = None,
) -> bool:
    """
    Write a message to the outbox for bridge processing.

    Args:
        message_type: Type of message (e.g., "COORDINATION", "STATUS", "TELEMETRY")
        content: Message payload (will be JSON-serialized)
        agent_id: Identifier of the sending agent
        correlation_id: Optional correlation ID for related messages
        outbox_path: Optional custom outbox path (defaults to env var or DEFAULT_OUTBOX_PATH)

    Returns:
        True if write succeeded, False otherwise

    Example:
        >>> write_to_outbox(
        ...     message_type="STATUS",
        ...     content={"status": "completed", "task": "deployment"},
        ...     agent_id="deploy_agent_v1",
        ...     correlation_id="deploy-12345"
        ... )
        True
    """
    # Determine outbox path
    if outbox_path is None:
        outbox_path = os.environ.get("AICAN_OUTBOX_PATH", DEFAULT_OUTBOX_PATH)

    # Create outbox directory if it doesn't exist
    outbox_dir = Path(outbox_path).parent
    try:
        outbox_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        print(f"[outbox_writer] ERROR: Failed to create outbox directory: {e}")
        return False

    # Build envelope
    envelope = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message_type": message_type,
        "agent_id": agent_id,
        "content": content,
    }

    if correlation_id:
        envelope["correlation_id"] = correlation_id

    # Write to outbox with file locking for concurrent safety
    try:
        with open(outbox_path, "a") as f:
            # Acquire exclusive lock
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.write(json.dumps(envelope) + "\n")
                f.flush()
                os.fsync(f.fileno())
            finally:
                # Release lock
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return True
    except Exception as e:
        print(f"[outbox_writer] ERROR: Failed to write to outbox: {e}")
        return False


def outbox_smoke_test() -> bool:
    """
    Smoke test to verify outbox writer is functional.

    Returns:
        True if smoke test passes, False otherwise
    """
    test_message = {
        "test": True,
        "message": "Outbox writer smoke test",
    }

    success = write_to_outbox(
        message_type="SMOKE_TEST",
        content=test_message,
        agent_id="outbox_writer_smoke_test",
        correlation_id="smoke-test-init",
    )

    if success:
        print("[outbox_writer] Smoke test PASSED")
    else:
        print("[outbox_writer] Smoke test FAILED")

    return success


if __name__ == "__main__":
    # Run smoke test when executed directly
    import sys

    result = outbox_smoke_test()
    sys.exit(0 if result else 1)
