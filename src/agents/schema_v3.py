"""
Schema v3 Pydantic Models for AiCan L2 Agent Messaging

Implements strict validation for MESSAGE, DIRECTIVE, REPLY, STATUS message kinds
with mandatory fields: schema, correlation_id, idempotency_key, from, to, priority, pointers
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator, model_validator


class MessageKind(str, Enum):
    """Message kind enumeration for schema v3"""
    MESSAGE = "MESSAGE"
    DIRECTIVE = "DIRECTIVE"
    REPLY = "REPLY"
    STATUS = "STATUS"


class Priority(str, Enum):
    """Priority levels for messages"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    # Legacy support
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class Agent(str, Enum):
    """Known agent identifiers"""
    CC = "CC"  # Claude Code
    CC1 = "CC1"  # Claude Code 1
    CC2 = "CC2"  # Claude Code 2
    CU = "CU"  # Cursor
    CU1 = "CU1"  # Cursor 1
    CU2 = "CU2"  # Cursor 2
    CD = "CD"  # Claude Desktop
    CG = "CG"  # Claude Generator
    GG = "GG"  # Google Gemini
    GH = "GH"  # GitHub Copilot
    TU = "TU"  # Tana User
    ALL = "ALL"  # Broadcast


class BaseMessage(BaseModel):
    """
    Base message schema for all v3 messages.

    Required fields:
    - schema: Must be 'v3'
    - kind: Type of message (MESSAGE, DIRECTIVE, REPLY, STATUS)
    - correlation_id: Unique ID for tracking related messages
    - idempotency_key: Unique key to prevent duplicate processing
    - from_agent: Source agent
    - to: Target agent(s)
    - priority: Message priority
    - pointers: List of reference URLs/paths
    """

    schema: Literal["v3"] = Field(
        ...,
        description="Schema version, must be 'v3'"
    )

    kind: MessageKind = Field(
        ...,
        description="Message kind: MESSAGE, DIRECTIVE, REPLY, or STATUS"
    )

    correlation_id: str = Field(
        ...,
        min_length=1,
        description="Correlation ID for tracking related messages",
        examples=["cg-aican-l2-2025-11-14-schema-v3-01"]
    )

    idempotency_key: str = Field(
        ...,
        min_length=1,
        description="Idempotency key to prevent duplicate processing",
        examples=["aican-l2-schema-v3-01"]
    )

    from_agent: str = Field(
        ...,
        alias="from",
        min_length=1,
        description="Source agent identifier",
        examples=["CG", "CC", "CU"]
    )

    to: Union[str, List[str]] = Field(
        ...,
        description="Target agent(s) - single agent ID, list of IDs, or 'ALL'",
        examples=["Claude Code", "ALL", ["CC1", "CU1"]]
    )

    priority: Priority = Field(
        ...,
        description="Message priority level"
    )

    pointers: List[str] = Field(
        default_factory=list,
        description="Reference URLs, file paths, or documentation links",
        examples=[["https://github.com/A-iCan/aican-l2-agents/blob/main/README.md"]]
    )

    timestamp: Optional[datetime] = Field(
        default_factory=datetime.utcnow,
        description="Message timestamp (auto-generated if not provided)"
    )

    class Config:
        populate_by_name = True  # Allow both 'from' and 'from_agent'
        use_enum_values = True
        json_schema_extra = {
            "examples": [
                {
                    "schema": "v3",
                    "kind": "DIRECTIVE",
                    "from": "CG",
                    "to": ["Claude Code"],
                    "priority": "high",
                    "correlation_id": "cg-aican-l2-2025-11-14-schema-v3-01",
                    "idempotency_key": "aican-l2-schema-v3-01",
                    "pointers": ["https://github.com/A-iCan/aican-l2-agents"]
                }
            ]
        }

    @field_validator('to')
    @classmethod
    def validate_to(cls, v):
        """Ensure 'to' is non-empty"""
        if isinstance(v, list) and len(v) == 0:
            raise ValueError("'to' list cannot be empty")
        if isinstance(v, str) and len(v) == 0:
            raise ValueError("'to' string cannot be empty")
        return v


class DirectiveMessage(BaseMessage):
    """
    DIRECTIVE message - instructions from one agent to another.

    Additional fields:
    - summary: Brief description of the directive
    - details: Detailed information including goals and acceptance criteria
    """

    kind: Literal[MessageKind.DIRECTIVE] = MessageKind.DIRECTIVE

    summary: str = Field(
        ...,
        min_length=1,
        description="Brief summary of the directive"
    )

    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed directive information (goals, acceptance, etc.)"
    )

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "schema": "v3",
                    "kind": "DIRECTIVE",
                    "from": "CG",
                    "to": ["Claude Code"],
                    "priority": "high",
                    "correlation_id": "cg-aican-l2-2025-11-14-schema-v3-01",
                    "idempotency_key": "aican-l2-schema-v3-01",
                    "summary": "Introduce schema v3 Pydantic models",
                    "details": {
                        "goals": [
                            "Define Pydantic models for MESSAGE, DIRECTIVE, REPLY, STATUS"
                        ],
                        "acceptance": [
                            "Unit tests validate schema"
                        ]
                    },
                    "pointers": ["https://github.com/A-iCan/aican-l2-agents"]
                }
            ]
        }


class ReplyMessage(BaseMessage):
    """
    REPLY message - response to a previous message.

    Additional fields:
    - in_reply_to: correlation_id of the message being replied to
    - status: Reply status (ACK, COMPLETE, FAILED, etc.)
    - content: Reply content
    """

    kind: Literal[MessageKind.REPLY] = MessageKind.REPLY

    in_reply_to: str = Field(
        ...,
        min_length=1,
        description="correlation_id of the message being replied to"
    )

    status: str = Field(
        ...,
        description="Reply status",
        examples=["ACK", "COMPLETE", "IN_PROGRESS", "FAILED"]
    )

    content: Dict[str, Any] = Field(
        default_factory=dict,
        description="Reply content and details"
    )


class StatusMessage(BaseMessage):
    """
    STATUS message - status update or health check.

    Additional fields:
    - status: Current status
    - details: Status details and metrics
    """

    kind: Literal[MessageKind.STATUS] = MessageKind.STATUS

    status: str = Field(
        ...,
        description="Status value",
        examples=["HEALTHY", "DEGRADED", "FAILED", "IN_PROGRESS"]
    )

    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Status details, metrics, and context"
    )


class GenericMessage(BaseMessage):
    """
    Generic MESSAGE - general purpose message.

    Additional fields:
    - content: Message content
    """

    kind: Literal[MessageKind.MESSAGE] = MessageKind.MESSAGE

    content: Dict[str, Any] = Field(
        default_factory=dict,
        description="Message content"
    )


# Union type for all message kinds
Message = Union[DirectiveMessage, ReplyMessage, StatusMessage, GenericMessage]


class LegacyMessage(BaseModel):
    """
    Legacy message format (pre-v3) for backward compatibility.

    Maps old 'type' field to new 'kind' field.
    """

    from_agent: str = Field(..., alias="from")
    to: str
    priority: str
    sop: Optional[str] = None
    type: str  # Legacy field
    ts: str
    correlation_id: str
    stream: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    event_id: Optional[str] = None
    verification: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True

    def to_v3(self) -> BaseMessage:
        """
        Convert legacy message to v3 format.

        Returns:
            BaseMessage subclass appropriate for the message type
        """
        # Map legacy 'type' to v3 'kind'
        kind_mapping = {
            "STATUS": MessageKind.STATUS,
            "COORDINATION": MessageKind.DIRECTIVE,
            "ASSESSMENT": MessageKind.MESSAGE,
            "TELEMETRY": MessageKind.STATUS,
        }

        kind = kind_mapping.get(self.type, MessageKind.MESSAGE)

        # Generate idempotency_key from event_id or correlation_id
        idempotency_key = self.event_id or f"{self.correlation_id}-legacy"

        # Extract pointers from payload if available
        pointers = self.payload.get("pointers", [])
        if self.payload.get("artifact_url"):
            pointers.append(self.payload["artifact_url"])

        # Base v3 fields
        v3_base = {
            "schema": "v3",
            "kind": kind,
            "from": self.from_agent,
            "to": self.to,
            "priority": self.priority,
            "correlation_id": self.correlation_id,
            "idempotency_key": idempotency_key,
            "pointers": pointers,
        }

        # Create appropriate v3 message based on kind
        if kind == MessageKind.STATUS:
            return StatusMessage(
                **v3_base,
                status=self.payload.get("status", "UNKNOWN"),
                details=self.payload
            )
        elif kind == MessageKind.DIRECTIVE:
            return DirectiveMessage(
                **v3_base,
                summary=self.payload.get("summary", "Legacy directive"),
                details=self.payload
            )
        else:
            return GenericMessage(
                **v3_base,
                content=self.payload
            )


def parse_message(data: Dict[str, Any]) -> Union[Message, LegacyMessage]:
    """
    Parse a message dictionary into the appropriate Pydantic model.

    Args:
        data: Message dictionary

    Returns:
        Parsed message (v3 or legacy)

    Raises:
        ValueError: If message cannot be parsed
    """
    # Check if this is a v3 message
    if data.get("schema") == "v3":
        kind = data.get("kind")

        if kind == MessageKind.DIRECTIVE:
            return DirectiveMessage(**data)
        elif kind == MessageKind.REPLY:
            return ReplyMessage(**data)
        elif kind == MessageKind.STATUS:
            return StatusMessage(**data)
        elif kind == MessageKind.MESSAGE:
            return GenericMessage(**data)
        else:
            raise ValueError(f"Unknown message kind: {kind}")

    # Check if this is a legacy message (has 'type' field)
    elif "type" in data:
        return LegacyMessage(**data)

    else:
        raise ValueError(
            "Invalid message format: missing 'schema' field for v3 "
            "or 'type' field for legacy messages"
        )


def validate_message(data: Dict[str, Any]) -> tuple[bool, Union[Message, LegacyMessage, None], Optional[str]]:
    """
    Validate a message and return validation result.

    Args:
        data: Message dictionary to validate

    Returns:
        Tuple of (is_valid, parsed_message, error_message)
    """
    try:
        message = parse_message(data)
        return (True, message, None)
    except Exception as e:
        return (False, None, str(e))
