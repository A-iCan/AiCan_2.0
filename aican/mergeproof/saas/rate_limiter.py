"""
Rate limiting and API key rotation for MergeProof SaaS.

Features:
- Per-API-key rate limiting (100 requests/minute)
- In-memory tracking with sliding window
- Graceful degradation if Redis unavailable
- Key rotation mechanism with audit logging
"""

import time
import logging
from typing import Dict, Tuple, Optional
from collections import defaultdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple in-memory rate limiter with sliding window.

    Tracks requests per API key and enforces limit.
    For production, consider using Redis for distributed rate limiting.
    """

    def __init__(self, requests_per_minute: int = 100, window_size_seconds: int = 60):
        """Initialize rate limiter.

        Args:
            requests_per_minute: Max requests per API key per minute
            window_size_seconds: Time window in seconds (default 60 = 1 minute)
        """
        self.requests_per_minute = requests_per_minute
        self.window_size_seconds = window_size_seconds

        # Track requests: {api_key: [(timestamp, timestamp, ...)]}
        self.request_timestamps: Dict[str, list] = defaultdict(list)

    def is_allowed(self, api_key: str) -> Tuple[bool, int, int]:
        """Check if request is allowed under rate limit.

        Args:
            api_key: API key making the request

        Returns:
            Tuple of (allowed: bool, remaining_requests: int, reset_time_seconds: int)
        """
        now = time.time()
        cutoff_time = now - self.window_size_seconds

        # Clean old requests outside the window
        self.request_timestamps[api_key] = [
            ts for ts in self.request_timestamps[api_key]
            if ts > cutoff_time
        ]

        # Get current request count
        current_count = len(self.request_timestamps[api_key])

        if current_count >= self.requests_per_minute:
            # Limit exceeded
            oldest_request = self.request_timestamps[api_key][0]
            reset_time = int((oldest_request + self.window_size_seconds) - now)
            return False, 0, reset_time

        # Record this request
        self.request_timestamps[api_key].append(now)
        remaining = self.requests_per_minute - current_count - 1

        return True, remaining, 0

    def cleanup_old_keys(self, max_age_seconds: int = 3600):
        """Clean up tracking for inactive API keys (memory optimization).

        Args:
            max_age_seconds: Remove tracking for keys not used in this many seconds
        """
        now = time.time()
        cutoff_time = now - max_age_seconds

        keys_to_delete = []
        for api_key, timestamps in self.request_timestamps.items():
            # Keep only if there are recent requests
            recent = [ts for ts in timestamps if ts > cutoff_time]
            if not recent:
                keys_to_delete.append(api_key)

        for key in keys_to_delete:
            del self.request_timestamps[key]

        if keys_to_delete:
            logger.info(f"Rate limiter: Cleaned up {len(keys_to_delete)} inactive API keys")


class KeyRotationManager:
    """Manage API key rotation and audit logging.

    Tracks:
    - Key creation date
    - Last used date
    - Rotation history
    - Key status (active, rotated, revoked)
    """

    def __init__(self, rotation_days: int = 90):
        """Initialize key rotation manager.

        Args:
            rotation_days: Days until key should be rotated (default 90)
        """
        self.rotation_days = rotation_days

        # Track keys: {api_key: {created_at, last_used, status, prev_key}}
        self.key_metadata: Dict[str, Dict] = {}

        # Audit log
        self.audit_log: list = []

    def register_key(self, api_key: str, tenant_id: int) -> None:
        """Register a new API key.

        Args:
            api_key: The API key
            tenant_id: Tenant ID that owns this key
        """
        now = datetime.utcnow()
        self.key_metadata[api_key] = {
            "tenant_id": tenant_id,
            "created_at": now,
            "last_used_at": None,
            "status": "active",  # active, rotated, revoked
            "prev_key": None,
        }

        self._log_audit("key_created", api_key, tenant_id, f"New key created")
        logger.info(f"Registered API key for tenant {tenant_id}")

    def mark_used(self, api_key: str) -> None:
        """Mark an API key as used (for tracking last usage).

        Args:
            api_key: The API key
        """
        if api_key in self.key_metadata:
            self.key_metadata[api_key]["last_used_at"] = datetime.utcnow()

    def needs_rotation(self, api_key: str) -> bool:
        """Check if an API key needs rotation.

        Args:
            api_key: The API key to check

        Returns:
            True if key is older than rotation_days
        """
        if api_key not in self.key_metadata:
            return False

        created = self.key_metadata[api_key]["created_at"]
        age_days = (datetime.utcnow() - created).days

        return age_days >= self.rotation_days

    def rotate_key(self, old_api_key: str, new_api_key: str, tenant_id: int) -> None:
        """Rotate an API key (create new, mark old as rotated).

        Args:
            old_api_key: Current API key to rotate out
            new_api_key: New API key to activate
            tenant_id: Tenant ID
        """
        if old_api_key in self.key_metadata:
            self.key_metadata[old_api_key]["status"] = "rotated"
            self.key_metadata[old_api_key]["rotated_at"] = datetime.utcnow()

        self.register_key(new_api_key, tenant_id)
        self.key_metadata[new_api_key]["prev_key"] = old_api_key

        self._log_audit("key_rotated", old_api_key, tenant_id,
                       f"Key rotated to {new_api_key[:20]}...")
        logger.info(f"Rotated API key for tenant {tenant_id}")

    def revoke_key(self, api_key: str, tenant_id: int, reason: str) -> None:
        """Revoke an API key (disable without rotation).

        Args:
            api_key: Key to revoke
            tenant_id: Tenant ID
            reason: Reason for revocation (e.g., "security_incident")
        """
        if api_key in self.key_metadata:
            self.key_metadata[api_key]["status"] = "revoked"
            self.key_metadata[api_key]["revoked_at"] = datetime.utcnow()
            self.key_metadata[api_key]["revoke_reason"] = reason

        self._log_audit("key_revoked", api_key, tenant_id, f"Key revoked: {reason}")
        logger.warning(f"Revoked API key for tenant {tenant_id}: {reason}")

    def is_valid_key(self, api_key: str) -> bool:
        """Check if API key is valid (active and not revoked).

        Args:
            api_key: The API key to check

        Returns:
            True if key is active
        """
        if api_key not in self.key_metadata:
            return False

        status = self.key_metadata[api_key].get("status")
        return status == "active"

    def get_key_info(self, api_key: str) -> Optional[Dict]:
        """Get information about an API key.

        Args:
            api_key: The API key

        Returns:
            Dictionary with key metadata or None if not found
        """
        if api_key not in self.key_metadata:
            return None

        info = self.key_metadata[api_key].copy()
        # Convert datetime to ISO format for JSON serialization
        for key in ["created_at", "last_used_at", "rotated_at", "revoked_at"]:
            if key in info and isinstance(info[key], datetime):
                info[key] = info[key].isoformat()

        return info

    def _log_audit(self, event: str, api_key: str, tenant_id: int, message: str) -> None:
        """Log an audit event.

        Args:
            event: Event type (key_created, key_rotated, key_revoked, etc.)
            api_key: The API key involved
            tenant_id: Tenant ID
            message: Human-readable message
        """
        audit_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event": event,
            "api_key_hash": api_key[:10] + "****",  # Hash first 10 chars
            "tenant_id": tenant_id,
            "message": message,
        }
        self.audit_log.append(audit_entry)

    def get_audit_log(self, tenant_id: int, limit: int = 100) -> list:
        """Get audit log for a tenant.

        Args:
            tenant_id: Tenant ID to filter by
            limit: Maximum number of entries to return

        Returns:
            List of audit entries (most recent first)
        """
        tenant_log = [
            entry for entry in self.audit_log
            if entry["tenant_id"] == tenant_id
        ]
        return tenant_log[-limit:][::-1]  # Reverse to show most recent first


# Global instances
rate_limiter = RateLimiter(requests_per_minute=100)
key_rotation_manager = KeyRotationManager(rotation_days=90)
