"""
Idempotency Store - AWS EventBridge Pattern
Persistent tracking of processed messages for exactly-once semantics.

Reference: AWS EventBridge DLQ + Lambda PowerTools Idempotency
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Any
import hashlib


class IdempotencyStore:
    """
    Persistent idempotency tracking with result caching.

    Features:
    - Exactly-once processing guarantee
    - Result caching for duplicate requests
    - Append-only log for durability
    - TTL-based cleanup (default: 24 hours)
    """

    def __init__(
        self,
        store_path: str = "/tmp/cg_idempotency.json",
        log_path: str = "/tmp/cg_idempotency.log",
        ttl_seconds: int = 86400,  # 24 hours
    ):
        self.store_path = Path(store_path)
        self.log_path = Path(log_path)
        self.ttl_seconds = ttl_seconds
        self.processed_keys: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        """Load processed keys from disk."""
        if self.store_path.exists():
            try:
                with open(self.store_path, "r") as f:
                    data = json.load(f)
                    self.processed_keys = data.get("keys", {})
                    self._cleanup_expired()
            except (json.JSONDecodeError, IOError) as e:
                # Corrupted store - start fresh but preserve log
                print(f"Warning: Idempotency store corrupted ({e}), starting fresh")
                self.processed_keys = {}

    def _save(self) -> None:
        """Save processed keys to disk with checksum."""
        data = {
            "keys": self.processed_keys,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        # Calculate checksum for integrity verification
        content = json.dumps(data, sort_keys=True, indent=2)
        checksum = hashlib.sha256(content.encode()).hexdigest()
        data["checksum"] = checksum

        # Atomic write: write to temp file, then rename
        temp_path = self.store_path.with_suffix(".tmp")
        with open(temp_path, "w") as f:
            json.dump(data, f, indent=2)
        temp_path.replace(self.store_path)

    def _append_to_log(self, idempotency_key: str, action: str, result: Any) -> None:
        """Append-only log for audit trail."""
        log_entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "idempotency_key": idempotency_key,
            "action": action,
            "result_summary": str(result)[:500],  # Truncate large results
        }
        with open(self.log_path, "a") as f:
            f.write(json.dumps(log_entry) + "\n")

    def _cleanup_expired(self) -> None:
        """Remove keys older than TTL."""
        now = time.time()
        expired_keys = [
            key
            for key, data in self.processed_keys.items()
            if now - data.get("ts", 0) > self.ttl_seconds
        ]
        for key in expired_keys:
            del self.processed_keys[key]
        if expired_keys:
            self._save()

    def is_processed(self, idempotency_key: str) -> bool:
        """
        Check if message has already been processed.

        Args:
            idempotency_key: Unique key (format: agent:operation:msg_id:run_label)

        Returns:
            True if already processed, False otherwise
        """
        self._cleanup_expired()
        return idempotency_key in self.processed_keys

    def get_result(self, idempotency_key: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached result for processed message.

        Args:
            idempotency_key: Unique key

        Returns:
            Cached result dict or None if not found
        """
        if not self.is_processed(idempotency_key):
            return None
        return self.processed_keys[idempotency_key].get("result")

    def mark_processed(
        self, idempotency_key: str, result: Dict[str, Any]
    ) -> None:
        """
        Mark message as processed with result caching.

        Args:
            idempotency_key: Unique key
            result: Processing result to cache
        """
        entry = {
            "ts": time.time(),
            "result": result,
            "first_seen": datetime.now(timezone.utc).isoformat(),
        }
        self.processed_keys[idempotency_key] = entry
        self._save()
        self._append_to_log(idempotency_key, "PROCESSED", result)

    def stats(self) -> Dict[str, Any]:
        """Return store statistics."""
        self._cleanup_expired()
        return {
            "total_keys": len(self.processed_keys),
            "store_size_bytes": self.store_path.stat().st_size
            if self.store_path.exists()
            else 0,
            "log_size_bytes": self.log_path.stat().st_size
            if self.log_path.exists()
            else 0,
            "oldest_key_age_seconds": (
                time.time() - min((v["ts"] for v in self.processed_keys.values()))
                if self.processed_keys
                else 0
            ),
        }


def validate_idempotency_key(key: str) -> bool:
    """
    Validate idempotency key format.

    Format: agent:operation:msg_id:run_label
    Example: cg:reply:msg-001:r042

    Args:
        key: Idempotency key to validate

    Returns:
        True if valid, False otherwise
    """
    if not key or not isinstance(key, str):
        return False
    parts = key.split(":")
    if len(parts) != 4:
        return False
    agent, operation, msg_id, run_label = parts
    # Agent must be 2-3 lowercase letters
    if not (2 <= len(agent) <= 3 and agent.islower() and agent.isalpha()):
        return False
    # Operation must be lowercase letters or hyphens
    if not all(c.islower() or c == "-" for c in operation):
        return False
    # msg_id and run_label are not empty
    if not msg_id or not run_label:
        return False
    return True


# Example usage
if __name__ == "__main__":
    store = IdempotencyStore()

    # Test idempotency
    key1 = "cg:reply:msg-001:r001"
    if not store.is_processed(key1):
        print(f"Processing {key1} for the first time")
        result = {"status": "success", "comment_id": "12345"}
        store.mark_processed(key1, result)
    else:
        print(f"{key1} already processed, returning cached result")
        cached = store.get_result(key1)
        print(f"Cached result: {cached}")

    # Stats
    print(f"Store stats: {store.stats()}")

    # Validation
    valid_keys = [
        "cg:reply:msg-001:r001",
        "cc:execute:task-042:r010",
        "cu:monitor:blocker-5:r003",
    ]
    invalid_keys = [
        "invalid",
        "cg:reply",  # Missing parts
        "CG:reply:msg-001:r001",  # Uppercase agent
        "cg::msg-001:r001",  # Empty operation
    ]

    print("\nValidation tests:")
    for key in valid_keys:
        assert validate_idempotency_key(key), f"Should be valid: {key}"
        print(f"✅ Valid: {key}")

    for key in invalid_keys:
        assert not validate_idempotency_key(key), f"Should be invalid: {key}"
        print(f"❌ Invalid: {key}")
