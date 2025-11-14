"""
Dead Letter Queue - AWS EventBridge Pattern
Capture and store messages that fail processing after max retries.

Features:
- Stores failed messages with error metadata
- Enables manual inspection and replay
- Alerts on queue overflow
- Append-only log for audit trail

Reference: AWS EventBridge DLQ documentation
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class DLQEntry:
    """
    Dead Letter Queue entry with AWS EventBridge-style metadata.
    """

    message: dict
    error_code: str
    error_message: str
    retry_attempts: int
    first_attempt_ts: str
    last_attempt_ts: str
    dlq_entry_ts: str
    correlation_id: str
    idempotency_key: str
    rule_arn: Optional[str] = None  # GitHub Actions workflow URL
    target_arn: Optional[str] = None  # CG agent identifier

    def to_dict(self) -> dict:
        """Convert to dict for JSON serialization."""
        return asdict(self)


class DeadLetterQueue:
    """
    Persistent dead letter queue with alert thresholds.

    Workflow:
    1. Message fails processing
    2. Retry up to max_attempts with exponential backoff
    3. If still failing, add to DLQ with metadata
    4. Alert if DLQ size exceeds threshold
    5. Manual replay via replay_message()
    """

    def __init__(
        self,
        queue_path: str = "/tmp/cg_dlq.json",
        log_path: str = "/tmp/cg_dlq.log",
        alert_threshold: int = 1000,
    ):
        """
        Initialize dead letter queue.

        Args:
            queue_path: Path to DLQ storage file
            log_path: Path to append-only audit log
            alert_threshold: Alert when queue size exceeds this
        """
        self.queue_path = Path(queue_path)
        self.log_path = Path(log_path)
        self.alert_threshold = alert_threshold
        self.entries: List[DLQEntry] = []
        self._load()

    def _load(self) -> None:
        """Load DLQ entries from disk."""
        if self.queue_path.exists():
            try:
                with open(self.queue_path, "r") as f:
                    data = json.load(f)
                    self.entries = [DLQEntry(**e) for e in data.get("entries", [])]
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: DLQ corrupted ({e}), starting fresh")
                self.entries = []

    def _save(self) -> None:
        """Save DLQ entries to disk."""
        data = {
            "entries": [e.to_dict() for e in self.entries],
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "queue_size": len(self.entries),
        }
        # Atomic write
        temp_path = self.queue_path.with_suffix(".tmp")
        with open(temp_path, "w") as f:
            json.dump(data, f, indent=2)
        temp_path.replace(self.queue_path)

    def _append_to_log(self, action: str, entry: DLQEntry) -> None:
        """Append DLQ action to audit log."""
        log_entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "idempotency_key": entry.idempotency_key,
            "error_code": entry.error_code,
            "retry_attempts": entry.retry_attempts,
        }
        with open(self.log_path, "a") as f:
            f.write(json.dumps(log_entry) + "\n")

    def add(
        self,
        message: dict,
        error_code: str,
        error_message: str,
        retry_attempts: int,
        first_attempt_ts: str,
    ) -> None:
        """
        Add failed message to DLQ.

        Args:
            message: Original message that failed
            error_code: Error category (e.g., RATE_LIMIT, TIMEOUT, VALIDATION)
            error_message: Detailed error description
            retry_attempts: Number of retry attempts made
            first_attempt_ts: ISO 8601 timestamp of first attempt
        """
        now = datetime.now(timezone.utc).isoformat()
        entry = DLQEntry(
            message=message,
            error_code=error_code,
            error_message=error_message[:1000],  # Truncate long errors
            retry_attempts=retry_attempts,
            first_attempt_ts=first_attempt_ts,
            last_attempt_ts=now,
            dlq_entry_ts=now,
            correlation_id=message.get("correlation_id", "unknown"),
            idempotency_key=message.get("idempotency_key", "unknown"),
        )
        self.entries.append(entry)
        self._save()
        self._append_to_log("ADDED", entry)

        # Alert if threshold exceeded
        if len(self.entries) >= self.alert_threshold:
            self._alert_overflow()

    def _alert_overflow(self) -> None:
        """Alert when DLQ size exceeds threshold."""
        print(
            f"⚠️  DLQ ALERT: Queue size ({len(self.entries)}) "
            f"exceeds threshold ({self.alert_threshold})"
        )
        # In production, send to monitoring system (e.g., PagerDuty, Slack)

    def get_entries(
        self, error_code: Optional[str] = None, limit: int = 100
    ) -> List[DLQEntry]:
        """
        Retrieve DLQ entries, optionally filtered by error_code.

        Args:
            error_code: Filter by error code (None = all)
            limit: Maximum entries to return

        Returns:
            List of DLQ entries
        """
        entries = self.entries
        if error_code:
            entries = [e for e in entries if e.error_code == error_code]
        return entries[:limit]

    def replay_message(self, idempotency_key: str) -> Optional[dict]:
        """
        Remove message from DLQ for manual replay.

        Args:
            idempotency_key: Message to replay

        Returns:
            Original message dict or None if not found
        """
        for i, entry in enumerate(self.entries):
            if entry.idempotency_key == idempotency_key:
                removed = self.entries.pop(i)
                self._save()
                self._append_to_log("REPLAYED", removed)
                return removed.message
        return None

    def purge_old_entries(self, age_days: int = 30) -> int:
        """
        Remove entries older than age_days.

        Args:
            age_days: Remove entries older than this

        Returns:
            Number of entries removed
        """
        from datetime import timedelta

        cutoff = datetime.now(timezone.utc) - timedelta(days=age_days)
        cutoff_iso = cutoff.isoformat()

        before_count = len(self.entries)
        self.entries = [e for e in self.entries if e.dlq_entry_ts >= cutoff_iso]
        removed_count = before_count - len(self.entries)

        if removed_count > 0:
            self._save()
            print(f"Purged {removed_count} entries older than {age_days} days")

        return removed_count

    def stats(self) -> Dict[str, Any]:
        """Return DLQ statistics."""
        error_codes = {}
        for entry in self.entries:
            error_codes[entry.error_code] = error_codes.get(entry.error_code, 0) + 1

        return {
            "total_entries": len(self.entries),
            "error_code_breakdown": error_codes,
            "oldest_entry": (
                self.entries[0].dlq_entry_ts if self.entries else None
            ),
            "newest_entry": (
                self.entries[-1].dlq_entry_ts if self.entries else None
            ),
            "alert_threshold": self.alert_threshold,
            "alert_triggered": len(self.entries) >= self.alert_threshold,
        }


# Example usage
if __name__ == "__main__":
    dlq = DeadLetterQueue()

    # Simulate failed message
    failed_msg = {
        "from": "CG",
        "to": "CC",
        "priority": "P1",
        "correlation_id": "cg-test-001",
        "idempotency_key": "cg:reply:msg-001:r001",
        "body": {"summary": "Test message that failed"},
    }

    print("Adding failed message to DLQ...")
    dlq.add(
        message=failed_msg,
        error_code="GITHUB_API_TIMEOUT",
        error_message="GitHub API timed out after 5 retries (30s timeout each)",
        retry_attempts=5,
        first_attempt_ts="2025-11-14T00:00:00Z",
    )

    # Check stats
    print(f"\nDLQ Stats: {json.dumps(dlq.stats(), indent=2)}")

    # Retrieve entries
    print(f"\nDLQ Entries: {len(dlq.get_entries())}")
    for entry in dlq.get_entries():
        print(
            f"  - {entry.idempotency_key}: {entry.error_code} "
            f"(retries: {entry.retry_attempts})"
        )

    # Replay message
    print("\nReplaying message...")
    replayed = dlq.replay_message("cg:reply:msg-001:r001")
    if replayed:
        print(f"Replayed: {replayed['idempotency_key']}")
        print(f"DLQ size after replay: {len(dlq.entries)}")
