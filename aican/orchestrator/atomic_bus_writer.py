"""
Atomic Bus Writer - Thread-safe and process-safe JSONL append operations

Provides atomic write operations for the message bus with:
- Advisory file locking (fcntl.LOCK_EX) to prevent write interleaving
- O_APPEND mode for atomic append operations at the OS level
- fsync() for durability guarantees
- Proper error handling and timeout mechanisms

This module ensures that concurrent writers (threads or processes) do not
interleave JSON lines, preventing corruption of the JSONL bus file.

Usage:
    from aican.orchestrator.atomic_bus_writer import atomic_append_message

    message = {"from": "CC", "to": "ALL", ...}
    success = atomic_append_message("/path/to/bus.jsonl", message)

Design Decisions:
    - Advisory locks (not mandatory): Cooperative locking between processes
    - fsync enabled by default: Durability at cost of ~2-5ms latency
    - Timeout mechanism: Prevent deadlocks from stale locks
    - Context manager pattern: Guarantee lock release even on exceptions
"""

import fcntl
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Generator, Optional

import structlog

logger = structlog.get_logger()


class BusWriteError(Exception):
    """Exception raised when bus write operation fails."""
    pass


class BusLockTimeout(BusWriteError):
    """Exception raised when lock acquisition times out."""
    pass


@contextmanager
def exclusive_file_lock(
    file_descriptor: int,
    timeout: float = 10.0,
    poll_interval: float = 0.01
) -> Generator[None, None, None]:
    """
    Acquire exclusive advisory lock on file descriptor with timeout.

    Args:
        file_descriptor: Open file descriptor to lock
        timeout: Maximum seconds to wait for lock (default: 10.0)
        poll_interval: Seconds between lock attempts (default: 0.01)

    Yields:
        None (lock is held during context)

    Raises:
        BusLockTimeout: If lock cannot be acquired within timeout

    Notes:
        - Uses fcntl.LOCK_EX (exclusive lock) with LOCK_NB (non-blocking)
        - Polls with exponential backoff up to poll_interval
        - Always releases lock on context exit (LOCK_UN)
    """
    start_time = time.monotonic()
    acquired = False

    try:
        # Try to acquire lock with polling
        while time.monotonic() - start_time < timeout:
            try:
                fcntl.flock(file_descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                logger.debug(
                    "bus_lock_acquired",
                    fd=file_descriptor,
                    elapsed_ms=(time.monotonic() - start_time) * 1000
                )
                break
            except (IOError, OSError):
                # Lock held by another process, wait and retry
                time.sleep(poll_interval)
                continue

        if not acquired:
            elapsed = time.monotonic() - start_time
            raise BusLockTimeout(
                f"Failed to acquire file lock after {elapsed:.2f}s (timeout: {timeout}s)"
            )

        # Lock acquired, yield control
        yield

    finally:
        # Always release lock
        if acquired:
            fcntl.flock(file_descriptor, fcntl.LOCK_UN)
            logger.debug("bus_lock_released", fd=file_descriptor)


def atomic_append_message(
    bus_path: Path | str,
    message: Dict[str, Any],
    use_fsync: bool = True,
    lock_timeout: float = 10.0
) -> bool:
    """
    Atomically append a JSON message to the bus file.

    This function provides the following guarantees:
    1. **Atomicity**: Complete JSON line written or none (no partial writes)
    2. **Isolation**: Exclusive lock prevents concurrent write interleaving
    3. **Durability**: fsync ensures data persisted to disk (if enabled)

    Args:
        bus_path: Path to JSONL bus file
        message: Dictionary to serialize as JSON
        use_fsync: Call fsync() for durability (default: True)
        lock_timeout: Maximum seconds to wait for file lock (default: 10.0)

    Returns:
        bool: True if write succeeded, False otherwise

    Raises:
        BusWriteError: On serialization or I/O errors
        BusLockTimeout: If lock cannot be acquired within timeout

    Performance:
        - Without fsync: ~0.1-0.5ms per write
        - With fsync: ~2-5ms per write (depends on disk)
        - Lock contention: Linear backoff with timeout

    Example:
        >>> message = {"from": "CC", "to": "ALL", "type": "STATUS"}
        >>> success = atomic_append_message("/tmp/bus.jsonl", message)
        >>> assert success
    """
    bus_path = Path(bus_path)

    try:
        # Ensure parent directory exists
        bus_path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize message to JSON (fail fast if not serializable)
        try:
            json_line = json.dumps(message, separators=(',', ':')) + '\n'
        except (TypeError, ValueError) as e:
            raise BusWriteError(f"Failed to serialize message to JSON: {e}") from e

        # Open file in append mode (O_APPEND ensures atomic writes at syscall level)
        # Mode 'a' = O_WRONLY | O_CREAT | O_APPEND
        with open(bus_path, 'a', encoding='utf-8') as f:
            fd = f.fileno()

            # Acquire exclusive lock (prevents concurrent write interleaving)
            with exclusive_file_lock(fd, timeout=lock_timeout):
                # Write JSON line (O_APPEND makes this atomic at OS level)
                f.write(json_line)

                # Flush Python buffers to OS
                f.flush()

                # Optionally sync to physical disk for durability
                if use_fsync:
                    os.fsync(fd)

        logger.debug(
            "bus_message_written",
            bus_path=str(bus_path),
            message_size=len(json_line),
            fsync=use_fsync
        )

        return True

    except BusLockTimeout:
        logger.error(
            "bus_write_lock_timeout",
            bus_path=str(bus_path),
            timeout=lock_timeout
        )
        raise

    except Exception as e:
        logger.error(
            "bus_write_failed",
            bus_path=str(bus_path),
            error=str(e),
            error_type=type(e).__name__
        )
        raise BusWriteError(f"Failed to write to bus: {e}") from e


def atomic_append_message_safe(
    bus_path: Path | str,
    message: Dict[str, Any],
    use_fsync: bool = True,
    lock_timeout: float = 10.0
) -> bool:
    """
    Safe wrapper around atomic_append_message that catches all exceptions.

    This is a convenience function for callers that prefer bool returns
    over exception handling.

    Args:
        bus_path: Path to JSONL bus file
        message: Dictionary to serialize as JSON
        use_fsync: Call fsync() for durability (default: True)
        lock_timeout: Maximum seconds to wait for file lock (default: 10.0)

    Returns:
        bool: True if write succeeded, False on any error

    Example:
        >>> message = {"from": "CC", "to": "ALL"}
        >>> if not atomic_append_message_safe("/tmp/bus.jsonl", message):
        ...     print("Write failed, but we can continue")
    """
    try:
        return atomic_append_message(bus_path, message, use_fsync, lock_timeout)
    except Exception:
        return False


# Performance notes and trade-offs:
#
# 1. **fsync Impact**:
#    - Disabled: ~0.1-0.5ms latency, risk of data loss on crash
#    - Enabled: ~2-5ms latency, guaranteed durability
#    - Recommendation: Enable for production, disable for high-throughput testing
#
# 2. **Lock Granularity**:
#    - File-level locking: Simple, works across processes
#    - Alternative: Region locking (fcntl.lockf) for higher concurrency
#    - Current choice: File-level for simplicity and correctness
#
# 3. **Advisory vs Mandatory Locks**:
#    - Advisory (fcntl.flock): Cooperative, standard on Unix
#    - Mandatory: Not portable, requires mount options
#    - Current choice: Advisory (portable, sufficient for cooperative processes)
#
# 4. **Error Recovery**:
#    - Lock timeout: Prevents deadlocks from crashed processes
#    - No retry logic: Caller decides retry strategy
#    - Fail-fast: Immediate error reporting for monitoring
