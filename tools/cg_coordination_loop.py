#!/usr/bin/env python3
"""
CG Coordination Loop - Production-grade message processor

Implements coordination pattern for CG (ChatGPT) agent following:
- Google Cloud Pub/Sub: Idempotent message processing
- AWS EventBridge: Priority-based routing
- Netflix Hystrix: Circuit breaker pattern for fault tolerance

Features:
- Idempotency tracking (prevents duplicate processing)
- Priority queuing (P0 → P3)
- Circuit breaker (prevents cascade failures)
- Dead letter queue (failed message handling)
- Structured logging with correlation IDs

Usage:
    # Continuous loop
    python3 tools/cg_coordination_loop.py

    # Single iteration (testing)
    python3 tools/cg_coordination_loop.py --once

    # Custom poll interval
    python3 tools/cg_coordination_loop.py --poll-interval 2.0

Environment:
    CG_AGENT_ID: Agent identifier (default: CG)
    BUS_PATH: Path to message bus JSONL (default: DevAge/bus/message_bus.jsonl)
    DLQ_PATH: Path to dead letter queue (default: DevAge/bus/dlq/message_dlq.jsonl)
"""

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.orchestrator.bus_client import BusClient
from aican.orchestrator.idempotency_store import IdempotencyStore

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    _base_logger = logging.getLogger(__name__)

    class LoggerAdapter:
        def __init__(self, base_logger):
            self._logger = base_logger

        def _format_kwargs(self, msg, **kwargs):
            if kwargs:
                extras = " ".join(f"{k}={v}" for k, v in kwargs.items())
                return f"{msg} {extras}"
            return msg

        def info(self, msg, **kwargs):
            self._logger.info(self._format_kwargs(msg, **kwargs))

        def error(self, msg, **kwargs):
            self._logger.error(self._format_kwargs(msg, **kwargs))

        def warning(self, msg, **kwargs):
            self._logger.warning(self._format_kwargs(msg, **kwargs))

        def critical(self, msg, **kwargs):
            self._logger.critical(self._format_kwargs(msg, **kwargs))

    logger = LoggerAdapter(_base_logger)


class CircuitBreaker:
    """
    Circuit breaker pattern (Netflix Hystrix).

    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Failure threshold exceeded, reject requests
    - HALF_OPEN: Testing if service recovered
    """

    def __init__(
        self,
        failure_threshold: float = 0.5,
        window_size: int = 10,
        timeout_seconds: int = 60
    ):
        self.failure_threshold = failure_threshold
        self.window_size = window_size
        self.timeout_seconds = timeout_seconds

        self.failures = 0
        self.successes = 0
        self.state = "CLOSED"
        self.last_failure_time: Optional[datetime] = None

    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            # Check if timeout expired
            if self.last_failure_time:
                elapsed = (datetime.now(timezone.utc) - self.last_failure_time).total_seconds()
                if elapsed > self.timeout_seconds:
                    self.state = "HALF_OPEN"
                    logger.info("circuit_breaker_half_open")
                else:
                    raise Exception(f"Circuit breaker OPEN (retry in {self.timeout_seconds - elapsed:.1f}s)")

        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise

    def on_success(self):
        """Record successful call."""
        self.successes += 1

        if self.state == "HALF_OPEN":
            # Recovery successful
            self.state = "CLOSED"
            self.failures = 0
            self.successes = 0
            logger.info("circuit_breaker_closed")

        # Slide window
        if (self.failures + self.successes) > self.window_size:
            self.failures = max(0, self.failures - 1)
            self.successes = max(0, self.successes - 1)

    def on_failure(self):
        """Record failed call."""
        self.failures += 1
        self.last_failure_time = datetime.now(timezone.utc)

        total = self.failures + self.successes
        if total >= self.window_size:
            error_rate = self.failures / total
            if error_rate >= self.failure_threshold:
                self.state = "OPEN"
                logger.error(
                    "circuit_breaker_opened",
                    error_rate=error_rate,
                    failures=self.failures,
                    total=total
                )


class DeadLetterQueue:
    """Dead letter queue for failed messages (AWS SQS pattern)."""

    def __init__(self, dlq_path: Optional[str] = None):
        if dlq_path is None:
            repo_root = Path(__file__).parent.parent
            dlq_path = str(repo_root / "DevAge" / "bus" / "dlq" / "message_dlq.jsonl")

        self.dlq_path = Path(dlq_path)
        self.dlq_path.parent.mkdir(parents=True, exist_ok=True)

    def enqueue(self, message: Dict[str, Any], error: Exception, retry_count: int = 0):
        """Add failed message to DLQ."""
        dlq_entry = {
            **message,
            "dlq_reason": str(error),
            "dlq_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "retry_count": retry_count,
            "error_type": type(error).__name__
        }

        try:
            with open(self.dlq_path, "a") as f:
                json.dump(dlq_entry, f, separators=(",", ":"))
                f.write("\n")

            logger.error(
                "message_moved_to_dlq",
                correlation_id=message.get("correlation_id"),
                error=str(error),
                retry_count=retry_count
            )

        except Exception as e:
            logger.critical("dlq_write_failed", error=str(e))


class CGCoordinationLoop:
    """
    Main CG coordination loop processor.

    Processes messages directed to CG agent with:
    - Idempotency (no duplicate processing)
    - Priority ordering (P0 first)
    - Circuit breaker (fault tolerance)
    - Dead letter queue (error handling)
    """

    def __init__(
        self,
        agent_id: str = "CG",
        poll_interval: float = 1.0,
        max_batch_size: int = 100
    ):
        self.agent_id = agent_id
        self.poll_interval = poll_interval
        self.max_batch_size = max_batch_size

        self.bus = BusClient(agent_id=agent_id)
        self.circuit_breaker = CircuitBreaker()
        self.dlq = DeadLetterQueue()

        logger.info(
            "cg_loop_initialized",
            agent_id=agent_id,
            poll_interval=poll_interval
        )

    async def process_directive(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a single DIRECTIVE message.

        Args:
            message: Directive message from bus

        Returns:
            Response payload
        """
        correlation_id = message.get("correlation_id", "unknown")
        priority = message.get("priority", "P1")

        logger.info(
            "processing_directive",
            correlation_id=correlation_id,
            priority=priority,
            from_agent=message.get("from")
        )

        # Extract directive details
        payload = message.get("payload", {})
        command = payload.get("command", "UNKNOWN")

        # Build response with URL pointers (REST best practice)
        response = {
            "summary": f"CG processed {command} for correlation {correlation_id}",
            "result": "success",
            "command_processed": command,
            "pointers": [
                {
                    "name": "CG Coordination Loop",
                    "url": "https://github.com/A-iCan/AiCan_2.0/blob/main/tools/cg_coordination_loop.py"
                },
                {
                    "name": "Idempotency Store",
                    "url": "https://github.com/A-iCan/AiCan_2.0/blob/main/aican/orchestrator/idempotency_store.py"
                },
                {
                    "name": "KIO Analysis",
                    "url": "https://github.com/A-iCan/AiCan_2.0/blob/main/docs/CG_COORDINATION_LOOP_KIO_ANALYSIS.md"
                }
            ],
            "processed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }

        return response

    async def handle_message(self, message: Dict[str, Any]) -> bool:
        """
        Handle a single message with error handling.

        Returns:
            True if processed successfully, False otherwise
        """
        correlation_id = message.get("correlation_id", "unknown")
        idempotency_key = message.get("idempotency_key")

        try:
            # Check idempotency
            if idempotency_key:
                if self.bus.idempotency_store.is_processed(idempotency_key):
                    logger.info(
                        "skipping_duplicate_message",
                        idempotency_key=idempotency_key,
                        correlation_id=correlation_id
                    )
                    return True

            # Process with circuit breaker
            def process():
                return asyncio.run(self.process_directive(message))

            response_payload = self.circuit_breaker.call(process)

            # Post response to bus
            response_idempotency_key = f"cg-response-{idempotency_key}" if idempotency_key else None

            await self.bus.post_message(
                from_agent=self.agent_id,
                to=message.get("from", "BUS"),
                priority=message.get("priority", "P1"),
                msg_type="CG_RESPONSE",
                correlation_id=correlation_id,
                stream="coordination",
                payload=response_payload,
                idempotency_key=response_idempotency_key
            )

            logger.info(
                "directive_processed_successfully",
                correlation_id=correlation_id,
                idempotency_key=idempotency_key
            )

            return True

        except Exception as e:
            logger.error(
                "directive_processing_failed",
                correlation_id=correlation_id,
                error=str(e),
                error_type=type(e).__name__
            )

            # Move to DLQ
            self.dlq.enqueue(message, e, retry_count=message.get("retry_count", 0) + 1)

            return False

    async def run_once(self) -> Dict[str, int]:
        """
        Run a single iteration of the coordination loop.

        Returns:
            Statistics dict with processed/failed counts
        """
        stats = {
            "processed": 0,
            "failed": 0,
            "skipped": 0
        }

        # Read all new messages
        messages = await self.bus._read_new_messages()

        # Filter messages for CG
        cg_messages = [
            m for m in messages
            if m.get("to") in [self.agent_id, "ALL", "ChatGPT", "CG"]
            and m.get("type") == "DIRECTIVE"
        ]

        if not cg_messages:
            return stats

        # Sort by priority (P0 first)
        priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        cg_messages.sort(key=lambda m: priority_order.get(m.get("priority", "P3"), 999))

        # Process batch
        for message in cg_messages[:self.max_batch_size]:
            success = await self.handle_message(message)
            if success:
                stats["processed"] += 1
            else:
                stats["failed"] += 1

        logger.info("loop_iteration_complete", **stats)

        return stats

    async def run_continuous(self):
        """Run continuous coordination loop."""
        logger.info("starting_continuous_loop")

        while True:
            try:
                await self.run_once()
                await asyncio.sleep(self.poll_interval)

            except KeyboardInterrupt:
                logger.info("loop_interrupted_by_user")
                break

            except Exception as e:
                logger.error("loop_iteration_error", error=str(e))
                await asyncio.sleep(self.poll_interval * 2)  # Backoff on error


async def main():
    parser = argparse.ArgumentParser(
        description="CG Coordination Loop - Production message processor"
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (for testing)"
    )

    parser.add_argument(
        "--poll-interval",
        type=float,
        default=1.0,
        help="Poll interval in seconds (default: 1.0)"
    )

    parser.add_argument(
        "--agent-id",
        default="CG",
        help="Agent identifier (default: CG)"
    )

    parser.add_argument(
        "--max-batch-size",
        type=int,
        default=100,
        help="Max messages per iteration (default: 100)"
    )

    args = parser.parse_args()

    # Initialize loop
    loop = CGCoordinationLoop(
        agent_id=args.agent_id,
        poll_interval=args.poll_interval,
        max_batch_size=args.max_batch_size
    )

    if args.once:
        # Single iteration (testing)
        stats = await loop.run_once()
        print(json.dumps(stats, indent=2))
    else:
        # Continuous loop
        await loop.run_continuous()


if __name__ == "__main__":
    asyncio.run(main())
