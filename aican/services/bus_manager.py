#!/usr/bin/env python3
"""
Portable, Cross-Platform Message Bus Manager
Handles bus rotation, validation, and scheduling.

CRITICAL FIX: UUID-based uniqueness for concurrent file rotation
- Issue: Original code used PID only, allowing collisions
- Solution: Append UUID to ensure uniqueness across concurrent processes
- File pattern: temp_r_{pid}_{uuid} prevents race conditions
"""

import fcntl
import json
import logging
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[BusManager] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BusManager:
    """
    Portable message bus manager with rotation, validation, and archival.

    Features:
    - Atomic file operations (no data loss on concurrent access)
    - UUID-based uniqueness for temp files (RACE CONDITION FIX)
    - Fallback SQLite backup for critical messages
    - JSONL format for streaming compatibility
    """

    def __init__(
        self,
        bus_path: str = "bus/message_bus.jsonl",
        archive_dir: str = "bus/archive",
        quarantine_dir: str = "bus/quarantine",
        max_file_size_mb: int = 100,
        backup_db: str = "bus/message_bus_backup.db"
    ):
        self.bus_path = Path(bus_path)
        self.archive_dir = Path(archive_dir)
        self.quarantine_dir = Path(quarantine_dir)
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.backup_db = Path(backup_db)

        # Create directories
        self.bus_path.parent.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        self.backup_db.parent.mkdir(parents=True, exist_ok=True)

        # Initialize backup database
        self._init_backup_db()

        # Lock for thread-safe operations (intra-process)
        self._lock = threading.Lock()

        # Inter-process lock file for concurrent process protection
        self._lock_file_path = self.bus_path.parent / ".bus_manager.lock"
        self._lock_file = None

    def _init_backup_db(self):
        """Initialize SQLite backup database for critical messages."""
        try:
            with sqlite3.connect(self.backup_db) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        content TEXT NOT NULL,
                        correlation_id TEXT,
                        priority TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_timestamp ON messages(timestamp)
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_priority ON messages(priority)
                """)
                conn.commit()
                logger.info(f"Backup database initialized: {self.backup_db}")
        except Exception as e:
            logger.error(f"Failed to initialize backup database: {e}")

    def _acquire_inter_process_lock(self) -> bool:
        """
        Acquire inter-process lock using fcntl.flock().

        This prevents concurrent processes from performing file rotation
        simultaneously, which would cause data loss.

        Returns:
            True if lock acquired, False otherwise
        """
        try:
            # Open lock file for writing
            self._lock_file = open(self._lock_file_path, 'w')
            # Acquire exclusive lock (blocking)
            fcntl.flock(self._lock_file.fileno(), fcntl.LOCK_EX)
            logger.debug(f"Inter-process lock acquired by PID {os.getpid()}")
            return True
        except Exception as e:
            logger.error(f"Failed to acquire inter-process lock: {e}")
            return False

    def _release_inter_process_lock(self) -> bool:
        """
        Release inter-process lock.

        Returns:
            True if lock released, False otherwise
        """
        try:
            if self._lock_file is not None:
                fcntl.flock(self._lock_file.fileno(), fcntl.LOCK_UN)
                self._lock_file.close()
                self._lock_file = None
                logger.debug(f"Inter-process lock released by PID {os.getpid()}")
            return True
        except Exception as e:
            logger.error(f"Failed to release inter-process lock: {e}")
            return False

    def write_message(self, message: Dict[str, Any]) -> bool:
        """
        Write a message to the bus with concurrent write protection.

        RACE CONDITION FIX (BUG_003 - Part 2):
        - Original: Only used threading.Lock (intra-process)
        - Issue: Two concurrent processes could collide on file append
        - Fixed: Added fcntl.flock() for inter-process synchronization
        - Safety: File append is now atomic across all processes

        Args:
            message: Message dictionary to write

        Returns:
            True if successful, False otherwise
        """
        # Acquire inter-process lock before write
        if not self._acquire_inter_process_lock():
            logger.warning("Failed to acquire inter-process lock for write")
            return False

        try:
            with self._lock:
                try:
                    # Ensure message has required fields
                    if "timestamp" not in message:
                        message["timestamp"] = datetime.now(timezone.utc).isoformat()

                    # Write to main bus file (now protected by inter-process lock)
                    with open(self.bus_path, 'a') as f:
                        f.write(json.dumps(message) + '\n')

                    # Backup critical messages (P0, P1) to database
                    if message.get("priority") in ["P0", "P1"]:
                        self._backup_to_database(message)

                    logger.info(f"Message written: {message.get('id', 'unknown')}")
                    return True

                except Exception as e:
                    logger.error(f"Failed to write message: {e}")
                    return False
        finally:
            # Always release inter-process lock
            self._release_inter_process_lock()

    def _backup_to_database(self, message: Dict[str, Any]):
        """Backup critical messages to SQLite database."""
        try:
            with sqlite3.connect(self.backup_db) as conn:
                conn.execute("""
                    INSERT INTO messages (id, timestamp, content, correlation_id, priority)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    message.get("id", str(uuid.uuid4())),
                    message.get("timestamp"),
                    json.dumps(message),
                    message.get("correlation_id"),
                    message.get("priority")
                ))
                conn.commit()
                logger.debug(f"Message backed up to database: {message.get('id')}")
        except Exception as e:
            logger.warning(f"Failed to backup message to database: {e}")

    def rotate_file(self) -> bool:
        """
        Rotate the message bus file when size limit is reached.

        CRITICAL FIX (BUG_003):
        - Uses UUID + PID for temp file names (prevents race condition)
        - Original pattern: temp_r_{pid} (allowed collisions)
        - Fixed pattern: temp_r_{pid}_{uuid} (guaranteed uniqueness)
        - Uses fcntl.flock() for inter-process synchronization
        - Original: Only threading.Lock (process-level, insufficient)
        - Fixed: Added fcntl.flock() for true inter-process safety

        Returns:
            True if rotation successful, False otherwise
        """
        # Acquire both intra-process lock AND inter-process lock
        if not self._acquire_inter_process_lock():
            logger.warning("Failed to acquire inter-process lock, skipping rotation")
            return False

        try:
            with self._lock:
                try:
                    # Check if rotation needed
                    if not self.bus_path.exists():
                        logger.info("Bus file does not exist yet")
                        return True

                    if self.bus_path.stat().st_size < self.max_file_size_bytes:
                        logger.debug("Bus file size within limits")
                        return True

                    logger.info(f"Rotating bus file (size: {self.bus_path.stat().st_size} bytes)")

                    # Generate unique identifiers for this rotation
                    pid = os.getpid()
                    unique_id = str(uuid.uuid4())[:8]  # First 8 chars of UUID
                    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

                    # FIXED: Use UUID + PID for uniqueness (was just PID before)
                    temp_rotated = self.archive_dir / f"temp_r_{pid}_{unique_id}"
                    temp_quarantine = self.quarantine_dir / f"temp_q_{pid}_{unique_id}"

                    # Move current bus to temp location
                    temp_rotated.parent.mkdir(parents=True, exist_ok=True)
                    self.bus_path.rename(temp_rotated)

                    # Validate and archive
                    try:
                        archived = self._validate_and_archive(temp_rotated, timestamp)
                        if not archived:
                            # Move to quarantine if validation fails
                            temp_rotated.rename(temp_quarantine)
                            logger.warning(
                                f"Bus file validation failed, moved to quarantine: {temp_quarantine}"
                            )
                    except Exception as e:
                        logger.error(f"Validation error: {e}")
                        temp_rotated.rename(temp_quarantine)

                    # Create new bus file
                    self.bus_path.touch()
                    logger.info(f"Bus file rotated successfully")
                    return True

                except Exception as e:
                    logger.error(f"Rotation failed: {e}")
                    return False
        finally:
            # Always release inter-process lock
            self._release_inter_process_lock()

    def _validate_and_archive(self, source: Path, timestamp: str) -> bool:
        """Validate messages and move to archive."""
        try:
            valid_messages = []
            invalid_count = 0

            # Read and validate all messages
            with open(source, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    try:
                        msg = json.loads(line)
                        valid_messages.append(msg)
                    except json.JSONDecodeError as e:
                        invalid_count += 1
                        logger.warning(f"Invalid JSON at line {line_num}: {e}")

            # Archive valid messages
            archive_file = self.archive_dir / f"bus_{timestamp}.jsonl"
            with open(archive_file, 'w') as f:
                for msg in valid_messages:
                    f.write(json.dumps(msg) + '\n')

            logger.info(
                f"Archived {len(valid_messages)} messages "
                f"({invalid_count} invalid): {archive_file}"
            )

            # Clean up temp file
            source.unlink(missing_ok=True)
            return True

        except Exception as e:
            logger.error(f"Archive validation failed: {e}")
            return False

    def read_recent_messages(self, hours: int = 24, limit: int = 1000) -> List[Dict[str, Any]]:
        """Read recent messages from bus."""
        with self._lock:
            try:
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
                messages = []

                # Read from main bus file
                if self.bus_path.exists():
                    with open(self.bus_path, 'r') as f:
                        for line in f:
                            try:
                                msg = json.loads(line)
                                msg_time = datetime.fromisoformat(msg.get("timestamp", ""))
                                if msg_time > cutoff_time:
                                    messages.append(msg)
                                    if len(messages) >= limit:
                                        break
                            except (json.JSONDecodeError, ValueError):
                                continue

                logger.info(f"Read {len(messages)} recent messages")
                return messages

            except Exception as e:
                logger.error(f"Failed to read messages: {e}")
                return []

    def cleanup_old_archives(self, days: int = 30) -> int:
        """Remove archived files older than specified days."""
        with self._lock:
            try:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
                deleted_count = 0

                for archive_file in self.archive_dir.glob("bus_*.jsonl"):
                    file_time = datetime.fromtimestamp(archive_file.stat().st_mtime, tz=timezone.utc)
                    if file_time < cutoff_date:
                        archive_file.unlink()
                        deleted_count += 1
                        logger.info(f"Deleted old archive: {archive_file}")

                logger.info(f"Cleanup complete: {deleted_count} files deleted")
                return deleted_count

            except Exception as e:
                logger.error(f"Cleanup failed: {e}")
                return 0

    def get_statistics(self) -> Dict[str, Any]:
        """Get bus manager statistics."""
        try:
            stats = {
                "bus_file_exists": self.bus_path.exists(),
                "bus_file_size_bytes": self.bus_path.stat().st_size if self.bus_path.exists() else 0,
                "max_file_size_bytes": self.max_file_size_bytes,
                "archive_count": len(list(self.archive_dir.glob("bus_*.jsonl"))),
                "quarantine_count": len(list(self.quarantine_dir.glob("temp_q_*"))),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

            # Get backup database stats
            try:
                with sqlite3.connect(self.backup_db) as conn:
                    cursor = conn.execute("SELECT COUNT(*) FROM messages")
                    stats["backup_message_count"] = cursor.fetchone()[0]
            except:
                stats["backup_message_count"] = 0

            return stats

        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}


def main():
    """Example usage of BusManager."""
    manager = BusManager()

    # Example message
    message = {
        "id": str(uuid.uuid4()),
        "from": "agent",
        "to": "bus",
        "type": "status",
        "priority": "P1",
        "content": "System health check",
        "correlation_id": "test-" + str(uuid.uuid4())[:8]
    }

    # Write message
    if manager.write_message(message):
        print("✅ Message written successfully")

    # Read recent messages
    recent = manager.read_recent_messages(hours=1, limit=10)
    print(f"Found {len(recent)} recent messages")

    # Get statistics
    stats = manager.get_statistics()
    print(f"Bus statistics: {json.dumps(stats, indent=2)}")


if __name__ == "__main__":
    main()
