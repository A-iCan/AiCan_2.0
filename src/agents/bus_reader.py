"""
Bus Reader - Schema v3 Message Validation and Processing

Reads messages from the message bus JSONL file, validates against schema v3,
and rejects/skips non-conforming messages with structured error logs.

Supports backward compatibility with legacy 'type' field messages.
"""

import json
import structlog
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Union

from .schema_v3 import (
    Message,
    LegacyMessage,
    parse_message,
    validate_message,
    DirectiveMessage,
    ReplyMessage,
    StatusMessage,
    GenericMessage,
)


logger = structlog.get_logger(__name__)


class MessageValidationError(Exception):
    """Raised when a message fails validation"""
    pass


class BusReader:
    """
    Message bus reader with schema v3 validation.

    Features:
    - Validates all messages against Pydantic schema
    - Rejects invalid messages with structured error logs
    - Supports backward compatibility for legacy messages
    - Provides filtering by correlation_id, kind, and agent
    """

    def __init__(
        self,
        bus_path: Union[str, Path],
        strict: bool = True,
        log_invalid: bool = True
    ):
        """
        Initialize bus reader.

        Args:
            bus_path: Path to message_bus.jsonl file
            strict: If True, raise on invalid messages; if False, skip with warning
            log_invalid: If True, log invalid messages to error stream
        """
        self.bus_path = Path(bus_path)
        self.strict = strict
        self.log_invalid = log_invalid
        self.stats = {
            "total_read": 0,
            "valid_v3": 0,
            "valid_legacy": 0,
            "invalid": 0,
            "skipped": 0,
        }

    def read_all(
        self,
        skip_invalid: bool = True,
        convert_legacy: bool = False
    ) -> Generator[Union[Message, LegacyMessage], None, None]:
        """
        Read all messages from the bus.

        Args:
            skip_invalid: Skip invalid messages instead of raising
            convert_legacy: Convert legacy messages to v3 format

        Yields:
            Validated Message or LegacyMessage objects

        Raises:
            MessageValidationError: If strict=True and message is invalid
        """
        if not self.bus_path.exists():
            logger.warning(
                "bus_file_not_found",
                bus_path=str(self.bus_path)
            )
            return

        with open(self.bus_path, "r") as f:
            for line_num, line in enumerate(f, start=1):
                self.stats["total_read"] += 1

                # Skip empty lines
                line = line.strip()
                if not line:
                    self.stats["skipped"] += 1
                    continue

                # Parse JSON
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as e:
                    self._handle_invalid_message(
                        line_num=line_num,
                        error=f"Invalid JSON: {e}",
                        raw_data=line,
                        skip_invalid=skip_invalid
                    )
                    continue

                # Validate message
                is_valid, message, error = validate_message(data)

                if not is_valid:
                    self._handle_invalid_message(
                        line_num=line_num,
                        error=error,
                        raw_data=data,
                        skip_invalid=skip_invalid
                    )
                    continue

                # Track message type
                if isinstance(message, LegacyMessage):
                    self.stats["valid_legacy"] += 1
                    if convert_legacy:
                        message = message.to_v3()
                        self.stats["valid_v3"] += 1
                else:
                    self.stats["valid_v3"] += 1

                yield message

    def read_by_correlation_id(
        self,
        correlation_id: str,
        skip_invalid: bool = True,
        convert_legacy: bool = False
    ) -> List[Union[Message, LegacyMessage]]:
        """
        Read all messages matching a correlation_id.

        Args:
            correlation_id: Correlation ID to filter by
            skip_invalid: Skip invalid messages instead of raising
            convert_legacy: Convert legacy messages to v3 format

        Returns:
            List of matching messages
        """
        messages = []

        for message in self.read_all(
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        ):
            if message.correlation_id == correlation_id:
                messages.append(message)

        return messages

    def read_by_kind(
        self,
        kind: str,
        skip_invalid: bool = True,
        convert_legacy: bool = False
    ) -> List[Message]:
        """
        Read all messages of a specific kind.

        Args:
            kind: Message kind (MESSAGE, DIRECTIVE, REPLY, STATUS)
            skip_invalid: Skip invalid messages instead of raising
            convert_legacy: Convert legacy messages to v3 format

        Returns:
            List of matching messages
        """
        messages = []

        for message in self.read_all(
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        ):
            # Skip legacy messages unless converted
            if isinstance(message, LegacyMessage):
                continue

            if message.kind == kind:
                messages.append(message)

        return messages

    def read_for_agent(
        self,
        agent_id: str,
        skip_invalid: bool = True,
        convert_legacy: bool = False
    ) -> List[Union[Message, LegacyMessage]]:
        """
        Read all messages addressed to a specific agent.

        Args:
            agent_id: Target agent identifier
            skip_invalid: Skip invalid messages instead of raising
            convert_legacy: Convert legacy messages to v3 format

        Returns:
            List of messages for the agent
        """
        messages = []

        for message in self.read_all(
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        ):
            # Check if message is for this agent
            to_field = message.to

            if isinstance(to_field, str):
                if to_field in [agent_id, "ALL"]:
                    messages.append(message)
            elif isinstance(to_field, list):
                if agent_id in to_field or "ALL" in to_field:
                    messages.append(message)

        return messages

    def get_latest(
        self,
        n: int = 10,
        skip_invalid: bool = True,
        convert_legacy: bool = False
    ) -> List[Union[Message, LegacyMessage]]:
        """
        Get the latest N messages from the bus.

        Args:
            n: Number of messages to retrieve
            skip_invalid: Skip invalid messages instead of raising
            convert_legacy: Convert legacy messages to v3 format

        Returns:
            List of latest messages (most recent first)
        """
        messages = list(self.read_all(
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        ))

        # Return last N messages, reversed (most recent first)
        return messages[-n:][::-1]

    def _handle_invalid_message(
        self,
        line_num: int,
        error: str,
        raw_data: Any,
        skip_invalid: bool
    ):
        """
        Handle an invalid message.

        Args:
            line_num: Line number in the file
            error: Error description
            raw_data: Raw message data
            skip_invalid: Whether to skip or raise
        """
        self.stats["invalid"] += 1

        if self.log_invalid:
            logger.error(
                "bus_message_validation_failed",
                line_number=line_num,
                error=error,
                raw_data=raw_data,
                bus_path=str(self.bus_path)
            )

        if self.strict and not skip_invalid:
            raise MessageValidationError(
                f"Line {line_num}: {error}\nData: {raw_data}"
            )

    def get_stats(self) -> Dict[str, int]:
        """
        Get reader statistics.

        Returns:
            Dictionary with counts of read/valid/invalid messages
        """
        return self.stats.copy()

    def reset_stats(self):
        """Reset statistics counters"""
        self.stats = {
            "total_read": 0,
            "valid_v3": 0,
            "valid_legacy": 0,
            "invalid": 0,
            "skipped": 0,
        }


def read_bus(
    bus_path: Union[str, Path],
    correlation_id: Optional[str] = None,
    kind: Optional[str] = None,
    agent_id: Optional[str] = None,
    latest: Optional[int] = None,
    skip_invalid: bool = True,
    convert_legacy: bool = False
) -> List[Union[Message, LegacyMessage]]:
    """
    Convenience function to read messages from the bus.

    Args:
        bus_path: Path to message_bus.jsonl
        correlation_id: Filter by correlation_id
        kind: Filter by message kind
        agent_id: Filter by target agent
        latest: Only return latest N messages
        skip_invalid: Skip invalid messages instead of raising
        convert_legacy: Convert legacy messages to v3 format

    Returns:
        List of matching messages
    """
    reader = BusReader(bus_path, strict=False, log_invalid=True)

    if latest is not None:
        messages = reader.get_latest(
            n=latest,
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        )
    elif correlation_id is not None:
        messages = reader.read_by_correlation_id(
            correlation_id=correlation_id,
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        )
    elif kind is not None:
        messages = reader.read_by_kind(
            kind=kind,
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        )
    elif agent_id is not None:
        messages = reader.read_for_agent(
            agent_id=agent_id,
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        )
    else:
        messages = list(reader.read_all(
            skip_invalid=skip_invalid,
            convert_legacy=convert_legacy
        ))

    logger.info(
        "bus_read_complete",
        stats=reader.get_stats(),
        messages_returned=len(messages)
    )

    return messages
