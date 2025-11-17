"""
Bus Client Adapter for Event-Driven Agent Coordination

Provides a non-breaking interface to integrate the DevAge/bus/ message bus
into the AiCan orchestrator without modifying existing direct-call patterns.

Supports both legacy (v2) and modern (v3) message schemas:
- v2: Legacy format with 'from', 'to', 'sop' fields
- v3: Modern CloudEvents-inspired format with 'actor', 'target', 'idempotency_key'

Usage with Schema v3 (Recommended):
    from aican.orchestrator.bus_client import BusClientV3
    from aican.orchestrator.bus_schema_v3 import Actor, Priority, MessageType

    bus = BusClientV3(actor=Actor.CC)

    # Post message to bus
    await bus.post_message_v3(
        msg_type=MessageType.STATUS,
        priority=Priority.P1,
        correlation_id="task-001",
        pointers={"issue": "https://github.com/.../issues/525"},
        notes="Task complete"
    )

    # Listen for responses
    async for message in bus.listen_v3(correlation_id="task-001"):
        print(message.to_json(indent=2))

Legacy Usage (v2 - Backward Compatible):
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
from typing import Any, AsyncIterator, Dict, List, Optional, Set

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
from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3,
    Actor,
    Priority,
    MessageType,
    create_status_message,
    create_coordination_message,
    create_ack_message
)

# logger is already set up in try/except block above (lines 56-84)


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


class BusClientV3:
    """
    Schema v3 Bus Client for production-grade event-driven coordination.

    Implements CloudEvents-inspired patterns with:
    - Idempotency key tracking for at-least-once delivery
    - Explicit priority handling
    - Pointers-only pattern (no embedded payloads)
    - Actor/target model for clear routing
    - Structured event naming

    Based on best practices from AWS EventBridge, Google Cloud EventArc,
    and CNCF CloudEvents specification.
    """

    def __init__(
        self,
        bus_path: Optional[str] = None,
        actor: Actor = Actor.CC
    ):
        """
        Initialize schema v3 bus client.

        Args:
            bus_path: Path to message bus JSONL file
            actor: Actor identifier (CC, CU, CG, etc.)
        """
        self.actor = actor

        # Default to DevAge/bus/message_bus.jsonl
        if bus_path is None:
            repo_root = Path(__file__).parent.parent.parent
            bus_path = str(repo_root / "DevAge" / "bus" / "message_bus.jsonl")

        self.bus_path = Path(bus_path)
        self.bus_path.parent.mkdir(parents=True, exist_ok=True)

        # Idempotency tracking for at-least-once delivery
        self._processed_idempotency_keys: Set[str] = set()
        self._last_read_position = 0

    async def post_message_v3(
        self,
        msg_type: MessageType,
        priority: Priority,
        correlation_id: str,
        pointers: Optional[Dict[str, str]] = None,
        target: Optional[List[str]] = None,
        event: Optional[str] = None,
        notes: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None
    ) -> BusMessageV3:
        """
        Post schema v3 message to bus (atomic append).

        Args:
            msg_type: Message type (STATUS, COORDINATION, etc.)
            priority: Priority level (P0/P1/P2/P3)
            correlation_id: Task tracking identifier
            pointers: URLs to related resources (no embedded payloads)
            target: List of recipients (default: ["ALL"])
            event: Structured event name (namespace:action)
            notes: Human-readable description
            metadata: Additional context
            idempotency_key: Optional idempotency key (auto-generated if not provided)

        Returns:
            Posted BusMessageV3
        """
        # Create message - build kwargs to exclude None idempotency_key so default_factory is used
        kwargs = {
            "type": msg_type,
            "priority": priority,
            "actor": self.actor,
            "correlation_id": correlation_id,
            "target": target or ["ALL"],
            "event": event,
            "pointers": pointers or {},
            "metadata": metadata or {},
            "notes": notes
        }

        # Only include idempotency_key if explicitly provided
        if idempotency_key is not None:
            kwargs["idempotency_key"] = idempotency_key

        message = BusMessageV3(**kwargs)

        # Atomic append to bus
        try:
            with open(self.bus_path, "a") as f:
                f.write(message.to_json() + "\n")

            logger.info(
                "bus_v3_message_posted",
                schema="v3",
                type=message.type,
                priority=message.priority,
                actor=message.actor,
                correlation_id=message.correlation_id,
                idempotency_key=message.idempotency_key
            )

            return message

        except Exception as e:
            logger.error(
                "bus_v3_post_failed",
                error=str(e),
                correlation_id=correlation_id,
                idempotency_key=message.idempotency_key
            )
            raise

    async def post_status_v3(
        self,
        correlation_id: str,
        priority: Priority,
        status: str,
        pointers: Optional[Dict[str, str]] = None,
        target: Optional[List[str]] = None,
        notes: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> BusMessageV3:
        """
        Post a STATUS message (schema v3).

        Args:
            correlation_id: Task identifier
            priority: Priority level
            status: Status description (used in event name)
            pointers: URLs to related resources
            target: List of recipients
            notes: Human-readable notes
            idempotency_key: Optional idempotency key (auto-generated if not provided)

        Returns:
            Posted BusMessageV3
        """
        return await self.post_message_v3(
            msg_type=MessageType.STATUS,
            priority=priority,
            correlation_id=correlation_id,
            event=f"task:{status}",
            pointers=pointers,
            target=target,
            notes=notes,
            metadata={"sop_version": "v22.2.3"},
            idempotency_key=idempotency_key
        )

    async def post_coordination_v3(
        self,
        correlation_id: str,
        priority: Priority,
        directive: str,
        pointers: Optional[Dict[str, str]] = None,
        target: Optional[List[str]] = None,
        notes: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> BusMessageV3:
        """
        Post a COORDINATION message (schema v3).

        Args:
            correlation_id: Task identifier
            priority: Priority level
            directive: Coordination directive
            pointers: URLs to related resources
            target: List of recipients
            notes: Human-readable notes
            idempotency_key: Optional idempotency key (auto-generated if not provided)

        Returns:
            Posted BusMessageV3
        """
        return await self.post_message_v3(
            msg_type=MessageType.COORDINATION,
            priority=priority,
            correlation_id=correlation_id,
            event=f"coordination:{directive}",
            pointers=pointers,
            target=target,
            notes=notes,
            metadata={"sop_version": "v22.2.3", "directive": directive},
            idempotency_key=idempotency_key
        )

    async def post_ack_v3(
        self,
        correlation_id: str,
        priority: Priority,
        pointers: Optional[Dict[str, str]] = None,
        target: Optional[List[str]] = None,
        notes: Optional[str] = None,
        idempotency_key: Optional[str] = None
    ) -> BusMessageV3:
        """
        Post an ACK message (schema v3).

        Args:
            correlation_id: Task identifier being acknowledged
            priority: Priority level (inherited from original)
            pointers: URLs to related resources
            target: List of recipients
            notes: Human-readable notes
            idempotency_key: Optional idempotency key (auto-generated if not provided)

        Returns:
            Posted BusMessageV3
        """
        return await self.post_message_v3(
            msg_type=MessageType.ACK,
            priority=priority,
            correlation_id=correlation_id,
            event="coordination:ack",
            pointers=pointers,
            target=target,
            notes=notes,
            metadata={"sop_version": "v22.2.3"},
            idempotency_key=idempotency_key
        )

    async def listen_v3(
        self,
        correlation_id: Optional[str] = None,
        target_filter: Optional[str] = None,
        poll_interval: float = 1.0,
        timeout: Optional[float] = None,
        skip_duplicates: bool = True
    ) -> AsyncIterator[BusMessageV3]:
        """
        Listen for schema v3 messages on the bus (async generator).

        Implements idempotency checking per AWS EventBridge best practices:
        - At-least-once delivery expected
        - Duplicate messages filtered by idempotency_key
        - Processed keys tracked in memory (consider Redis for production)

        Args:
            correlation_id: Filter by correlation ID
            target_filter: Filter by target agent (e.g., "CC")
            poll_interval: Seconds between bus reads
            timeout: Optional timeout in seconds
            skip_duplicates: Skip messages with duplicate idempotency_key

        Yields:
            BusMessageV3 matching filters
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            # Check timeout
            if timeout and (asyncio.get_event_loop().time() - start_time) > timeout:
                logger.info(
                    "bus_v3_listen_timeout",
                    correlation_id=correlation_id,
                    timeout=timeout
                )
                break

            # Read new messages from bus
            messages = await self._read_new_messages_v3()

            # Filter and yield
            for msg in messages:
                # Filter by correlation_id
                if correlation_id and msg.correlation_id != correlation_id:
                    continue

                # Filter by target
                if target_filter and target_filter not in msg.target and "ALL" not in msg.target:
                    continue

                # Idempotency check (skip duplicates)
                if skip_duplicates:
                    if not msg.validate_idempotency(self._processed_idempotency_keys):
                        logger.debug(
                            "bus_v3_duplicate_skipped",
                            idempotency_key=msg.idempotency_key,
                            correlation_id=msg.correlation_id
                        )
                        continue
                    self._processed_idempotency_keys.add(msg.idempotency_key)

                yield msg

            # Wait before next poll
            await asyncio.sleep(poll_interval)

    async def _read_new_messages_v3(self) -> List[BusMessageV3]:
        """
        Read new schema v3 messages from bus since last read.

        Returns:
            List of BusMessageV3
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
                        data = json.loads(line.strip())

                        # Check if schema v3
                        if data.get("schema") == "v3":
                            msg = BusMessageV3.from_dict(data)
                            messages.append(msg)
                        else:
                            logger.debug(
                                "bus_v3_skipped_legacy",
                                schema=data.get("schema", "unknown"),
                                line_number=self._last_read_position
                            )

                    except (json.JSONDecodeError, ValueError) as e:
                        logger.warning(
                            "bus_v3_invalid_message",
                            error=str(e),
                            line_number=self._last_read_position
                        )
                        continue

        except Exception as e:
            logger.error("bus_v3_read_failed", error=str(e))

        return messages

    async def wait_for_response_v3(
        self,
        correlation_id: str,
        expected_actor: Optional[Actor] = None,
        timeout: float = 30.0
    ) -> Optional[BusMessageV3]:
        """
        Wait for a specific response on the bus.

        Args:
            correlation_id: Correlation ID to match
            expected_actor: Optional actor to expect response from
            timeout: Timeout in seconds

        Returns:
            First matching BusMessageV3, or None if timeout
        """
        async for msg in self.listen_v3(
            correlation_id=correlation_id,
            poll_interval=0.5,
            timeout=timeout
        ):
            if expected_actor and msg.actor != expected_actor:
                continue

            return msg

        return None

    def clear_idempotency_cache(self):
        """
        Clear idempotency key cache.

        In production, consider:
        - Redis with TTL (24 hours per AWS EventBridge best practice)
        - Database table with cleanup job
        - Periodic cache rotation
        """
        self._processed_idempotency_keys.clear()
        logger.info("bus_v3_idempotency_cache_cleared")


# Singleton instances for shared use
_bus_client: Optional[BusClient] = None
_bus_client_v3: Optional[BusClientV3] = None


def get_bus_client(agent_id: str = "CC") -> BusClient:
    """
    Get or create shared BusClient instance (legacy v2).

    Args:
        agent_id: Agent identifier

    Returns:
        BusClient instance
    """
    global _bus_client

    if _bus_client is None:
        _bus_client = BusClient(agent_id=agent_id)

    return _bus_client


def get_bus_client_v3(actor: Actor = Actor.CC) -> BusClientV3:
    """
    Get or create shared BusClientV3 instance (schema v3).

    Args:
        actor: Actor identifier

    Returns:
        BusClientV3 instance
    """
    global _bus_client_v3

    if _bus_client_v3 is None:
        _bus_client_v3 = BusClientV3(actor=actor)

    return _bus_client_v3
