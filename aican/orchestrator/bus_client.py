"""
Bus Client Adapter for Event-Driven Agent Coordination

Provides a non-breaking interface to integrate the DevAge/bus/ message bus
into the AiCan orchestrator without modifying existing direct-call patterns.

Usage:
    from aican.orchestrator.bus_client import BusClient

    bus = BusClient()

    # Post message to bus
    await bus.post_message(
        from_agent="CC",
        to="ALL",
        priority="P0",
        msg_type="STATUS",
        correlation_id="task-001",
        payload={"status": "COMPLETE"}
    )

    # Listen for responses
    async for message in bus.listen(correlation_id="task-001"):
        print(message)
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional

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

    logger = LoggerAdapter(_base_logger)

from aican.orchestrator.idempotency_store import IdempotencyStore, get_idempotency_store


class BusClient:
    """
    Client for posting and listening to the AiCan message bus.

    Implements event-driven agent coordination following Google A2A
    and AWS EventBridge patterns.
    """

    def __init__(
        self,
        bus_path: Optional[str] = None,
        agent_id: str = "CC",
        idempotency_store: Optional[IdempotencyStore] = None
    ):
        """
        Initialize bus client.

        Args:
            bus_path: Path to message bus JSONL file
            agent_id: Agent identifier (CC, CU, CD, CG, GG, Tu)
            idempotency_store: Optional idempotency store (auto-created if None)
        """
        self.agent_id = agent_id

        # Default to DevAge/bus/message_bus.jsonl
        if bus_path is None:
            repo_root = Path(__file__).parent.parent.parent
            bus_path = str(repo_root / "DevAge" / "bus" / "message_bus.jsonl")

        self.bus_path = Path(bus_path)
        self.bus_path.parent.mkdir(parents=True, exist_ok=True)

        # Idempotency tracking (Google Cloud Pub/Sub pattern)
        self.idempotency_store = idempotency_store or get_idempotency_store()

        # Message cache for correlation tracking
        self._message_cache: Dict[str, List[Dict]] = {}
        self._last_read_position = 0

    async def post_message(
        self,
        from_agent: str,
        to: str,
        priority: str,
        msg_type: str,
        correlation_id: str,
        stream: str = "coordination",
        payload: Optional[Dict[str, Any]] = None,
        event_id: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post message to bus (atomic append with idempotency).

        Args:
            from_agent: Source agent (CC, CU, CD, CG, GG, Tu)
            to: Target agent or "ALL"
            priority: P0 (critical), P1 (high), P2 (normal), P3 (low)
            msg_type: STATUS, COORDINATION, ASSESSMENT, TELEMETRY
            correlation_id: Unique ID for tracking related messages
            stream: coordination, governance, monitoring, telemetry
            payload: Message payload dictionary
            event_id: Optional event ID (auto-generated if not provided)
            idempotency_key: Optional idempotency key (prevents duplicate processing)

        Returns:
            Posted message dictionary (or cached result if duplicate)
        """
        # Check idempotency (Google Cloud Pub/Sub pattern)
        if idempotency_key:
            if self.idempotency_store.is_processed(idempotency_key):
                cached_result = self.idempotency_store.get_cached_result(idempotency_key)
                logger.info(
                    "idempotent_request_replayed",
                    idempotency_key=idempotency_key,
                    correlation_id=correlation_id
                )
                return cached_result

        if payload is None:
            payload = {}

        if event_id is None:
            timestamp_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            event_id = f"{from_agent.lower()}-{msg_type.lower()}-{timestamp_id}"

        message = {
            "from": from_agent,
            "to": to,
            "priority": priority,
            "sop": "v25.1",
            "type": msg_type,
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "correlation_id": correlation_id,
            "stream": stream,
            "payload": payload,
            "event_id": event_id
        }

        # Add idempotency_key to message if provided
        if idempotency_key:
            message["idempotency_key"] = idempotency_key

        # Atomic append to bus
        try:
            with open(self.bus_path, "a") as f:
                json.dump(message, f, separators=(",", ":"))
                f.write("\n")

            logger.info(
                "bus_message_posted",
                event_id=event_id,
                from_agent=from_agent,
                to=to,
                correlation_id=correlation_id,
                idempotency_key=idempotency_key
            )

            # Mark as processed and cache result
            if idempotency_key:
                self.idempotency_store.mark_processed(idempotency_key, message)

            return message

        except Exception as e:
            logger.error(
                "bus_post_failed",
                error=str(e),
                correlation_id=correlation_id,
                idempotency_key=idempotency_key
            )
            raise

    async def listen(
        self,
        correlation_id: Optional[str] = None,
        to_agent: Optional[str] = None,
        poll_interval: float = 1.0,
        timeout: Optional[float] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Listen for messages on the bus (async generator).

        Args:
            correlation_id: Filter by correlation ID
            to_agent: Filter by target agent
            poll_interval: Seconds between bus reads
            timeout: Optional timeout in seconds

        Yields:
            Message dictionaries matching filters
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            # Check timeout
            if timeout and (asyncio.get_event_loop().time() - start_time) > timeout:
                logger.info(
                    "bus_listen_timeout",
                    correlation_id=correlation_id,
                    timeout=timeout
                )
                break

            # Read new messages from bus
            messages = await self._read_new_messages()

            # Filter and yield
            for msg in messages:
                # Filter by correlation_id
                if correlation_id and msg.get("correlation_id") != correlation_id:
                    continue

                # Filter by to_agent
                if to_agent and msg.get("to") not in [to_agent, "ALL"]:
                    continue

                yield msg

            # Wait before next poll
            await asyncio.sleep(poll_interval)

    async def _read_new_messages(self) -> List[Dict[str, Any]]:
        """
        Read new messages from bus since last read.

        Returns:
            List of new message dictionaries
        """
        if not self.bus_path.exists():
            return []

        messages = []

        try:
            with open(self.bus_path, "r") as f:
                # Skip to last read position
                for _ in range(self._last_read_position):
                    f.readline()

                # Read new lines
                for line in f:
                    self._last_read_position += 1
                    try:
                        msg = json.loads(line.strip())
                        messages.append(msg)
                    except json.JSONDecodeError:
                        logger.warning(
                            "bus_invalid_json",
                            line_number=self._last_read_position
                        )
                        continue

        except Exception as e:
            logger.error("bus_read_failed", error=str(e))

        return messages

    async def wait_for_response(
        self,
        correlation_id: str,
        expected_from: Optional[str] = None,
        timeout: float = 30.0
    ) -> Optional[Dict[str, Any]]:
        """
        Wait for a specific response on the bus.

        Args:
            correlation_id: Correlation ID to match
            expected_from: Optional agent to expect response from
            timeout: Timeout in seconds

        Returns:
            First matching message, or None if timeout
        """
        async for msg in self.listen(
            correlation_id=correlation_id,
            poll_interval=0.5,
            timeout=timeout
        ):
            if expected_from and msg.get("from") != expected_from:
                continue

            return msg

        return None


# Singleton instance for shared use
_bus_client: Optional[BusClient] = None


def get_bus_client(agent_id: str = "CC") -> BusClient:
    """
    Get or create shared BusClient instance.

    Args:
        agent_id: Agent identifier

    Returns:
        BusClient instance
    """
    global _bus_client

    if _bus_client is None:
        _bus_client = BusClient(agent_id=agent_id)

    return _bus_client
