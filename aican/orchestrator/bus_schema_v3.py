"""
Bus Schema v3 - Production-Grade Event-Driven Coordination

Based on best practices from:
- AWS EventBridge: idempotency_key, priority handling
- Google Cloud EventArc: at-least-once delivery patterns
- CloudEvents CNCF: source+id uniqueness, schema pointers
- AiCan SOP v22.2.3: Agent coordination protocol

Key Improvements over v2:
1. Explicit priority field (P0/P1/P2/P3) not buried in payload
2. idempotency_key separate from correlation_id for duplicate detection
3. Pointers-only pattern: No embedded payloads, all data via URLs
4. actor/target instead of from/to for clarity
5. Structured event naming (namespace:action)
6. Metadata section for non-core fields
"""

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Any
import json


class MessageType(str, Enum):
    """Message types for coordination bus."""
    STATUS = "STATUS"
    COORDINATION = "COORDINATION"
    ASSESSMENT = "ASSESSMENT"
    TELEMETRY = "TELEMETRY"
    ACK = "ACK"
    DIRECTIVE = "DIRECTIVE"


class Priority(str, Enum):
    """Priority levels aligned with SOP v22."""
    P0 = "P0"  # Critical: Security, production outages
    P1 = "P1"  # High: Performance, major features
    P2 = "P2"  # Normal: Standard features, improvements
    P3 = "P3"  # Low: Documentation, refactoring


class Actor(str, Enum):
    """Agent identifiers in AiCan DSM."""
    CC = "CC"  # Claude Code
    CU = "CU"  # Cursor
    CG = "CG"  # ChatGPT
    GH = "GH"  # GitHub Copilot
    CD = "CD"  # Claude Desktop
    GG = "GG"  # Google Gemini
    TU = "TU"  # Team User (Human)
    SYSTEM = "SYSTEM"  # System-generated


@dataclass
class BusMessageV3:
    """
    Schema v3 Bus Message - CloudEvents-inspired structure.

    Follows CloudEvents CNCF specification principles:
    - source + id must uniquely identify an event
    - Data references via pointers (dataschema pattern)
    - Minimal required fields, extensible metadata

    Required Fields:
        schema: Always "v3"
        type: Message type (STATUS, COORDINATION, etc.)
        priority: Explicit priority (P0/P1/P2/P3)
        correlation_id: Task tracking identifier
        idempotency_key: Unique operation identifier for duplicate detection
        actor: Agent that sent the message
        target: List of agents to receive (["ALL"] or specific agents)
        timestamp: ISO 8601 timestamp with timezone

    Optional Fields:
        event: Structured event name (namespace:action)
        pointers: URLs to related resources (no embedded payloads)
        metadata: Additional context (sop_version, session_id, etc.)
        notes: Human-readable description
    """

    # Required fields
    schema: str = "v3"
    type: MessageType = MessageType.STATUS
    priority: Priority = Priority.P2
    correlation_id: str = field(default_factory=lambda: f"corr-{uuid.uuid4()}")
    idempotency_key: str = field(default_factory=lambda: f"idem-{uuid.uuid4()}")
    actor: Actor = Actor.CC
    target: List[str] = field(default_factory=lambda: ["ALL"])
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))

    # Optional fields
    event: Optional[str] = None
    pointers: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    notes: Optional[str] = None

    def __post_init__(self):
        """Validate message structure after initialization."""
        # Convert enums to strings if needed
        if isinstance(self.type, MessageType):
            self.type = self.type.value
        if isinstance(self.priority, Priority):
            self.priority = self.priority.value
        if isinstance(self.actor, Actor):
            self.actor = self.actor.value

        # Validate required fields
        if not self.schema == "v3":
            raise ValueError(f"Schema must be 'v3', got '{self.schema}'")
        if not self.correlation_id:
            raise ValueError("correlation_id is required")
        if not self.idempotency_key:
            raise ValueError("idempotency_key is required")
        if not self.target or len(self.target) == 0:
            raise ValueError("target must contain at least one recipient")

        # Validate pointers are URLs only (no embedded payloads)
        for key, value in self.pointers.items():
            if not isinstance(value, str):
                raise ValueError(f"Pointer '{key}' must be a string URL, got {type(value)}")
            # Allow URLs and file paths
            if not (value.startswith(('http://', 'https://', 'file://', '/', '.'))):
                raise ValueError(f"Pointer '{key}' must be a URL or file path, got '{value}'")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {k: v for k, v in asdict(self).items() if v is not None}

    def to_json(self, indent: Optional[int] = None) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, separators=(",", ":") if indent is None else (",", ": "))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BusMessageV3':
        """Create message from dictionary."""
        # Convert string enums back to enum types
        if 'type' in data and isinstance(data['type'], str):
            data['type'] = MessageType(data['type'])
        if 'priority' in data and isinstance(data['priority'], str):
            data['priority'] = Priority(data['priority'])
        if 'actor' in data and isinstance(data['actor'], str):
            data['actor'] = Actor(data['actor'])

        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> 'BusMessageV3':
        """Create message from JSON string."""
        return cls.from_dict(json.loads(json_str))

    def validate_idempotency(self, processed_keys: set) -> bool:
        """
        Check if this message has already been processed.

        Args:
            processed_keys: Set of previously processed idempotency keys

        Returns:
            True if message is new (not processed), False if duplicate
        """
        return self.idempotency_key not in processed_keys

    def get_cloudevents_id(self) -> str:
        """
        Get CloudEvents-compliant unique identifier.

        Per CNCF CloudEvents spec: source + id must uniquely identify an event
        """
        return f"{self.actor}:{self.correlation_id}:{self.idempotency_key}"


def create_status_message(
    actor: Actor,
    correlation_id: str,
    priority: Priority = Priority.P2,
    status: str = "",
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[List[str]] = None,
    notes: Optional[str] = None,
    sop_version: str = "v22.2.3"
) -> BusMessageV3:
    """
    Create a STATUS message.

    Args:
        actor: Agent sending the status
        correlation_id: Task identifier
        priority: Message priority
        status: Status description
        pointers: URLs to related resources
        target: List of recipients (default: ["ALL"])
        notes: Human-readable notes
        sop_version: SOP version for metadata

    Returns:
        BusMessageV3 status message
    """
    return BusMessageV3(
        type=MessageType.STATUS,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event=f"task:{status}" if status else "task:status",
        pointers=pointers or {},
        metadata={"sop_version": sop_version},
        notes=notes
    )


def create_coordination_message(
    actor: Actor,
    correlation_id: str,
    priority: Priority,
    directive: str,
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[List[str]] = None,
    notes: Optional[str] = None,
    sop_version: str = "v22.2.3"
) -> BusMessageV3:
    """
    Create a COORDINATION message.

    Args:
        actor: Agent sending the coordination request
        correlation_id: Task identifier
        priority: Message priority
        directive: Coordination directive
        pointers: URLs to related resources
        target: List of recipients (default: ["ALL"])
        notes: Human-readable notes
        sop_version: SOP version for metadata

    Returns:
        BusMessageV3 coordination message
    """
    return BusMessageV3(
        type=MessageType.COORDINATION,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event=f"coordination:{directive}",
        pointers=pointers or {},
        metadata={"sop_version": sop_version, "directive": directive},
        notes=notes
    )


def create_ack_message(
    actor: Actor,
    correlation_id: str,
    priority: Priority,
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[List[str]] = None,
    notes: Optional[str] = None,
    sop_version: str = "v22.2.3"
) -> BusMessageV3:
    """
    Create an ACK message.

    Args:
        actor: Agent acknowledging the message
        correlation_id: Task identifier being acknowledged
        priority: Message priority (inherited from original)
        pointers: URLs to related resources
        target: List of recipients (default: ["ALL"])
        notes: Human-readable notes
        sop_version: SOP version for metadata

    Returns:
        BusMessageV3 ACK message
    """
    return BusMessageV3(
        type=MessageType.ACK,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event="coordination:ack",
        pointers=pointers or {},
        metadata={"sop_version": sop_version},
        notes=notes
    )


# Example usage
if __name__ == "__main__":
    # Example 1: Create a status message
    status_msg = create_status_message(
        actor=Actor.CC,
        correlation_id="task-123",
        priority=Priority.P1,
        status="complete",
        pointers={
            "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
            "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123",
            "workflow_run": "https://github.com/A-iCan/AiCan_2.0/actions/runs/123456"
        },
        notes="Schema v3 implementation complete"
    )

    print("Status Message:")
    print(status_msg.to_json(indent=2))
    print()

    # Example 2: Create a coordination message
    coord_msg = create_coordination_message(
        actor=Actor.CG,
        correlation_id="coord-456",
        priority=Priority.P0,
        directive="validate-deployment",
        target=["CC", "CU"],
        pointers={
            "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
            "deployment": "https://example.com/deploy/v1.0"
        },
        notes="P0: Validate production deployment before go-live"
    )

    print("Coordination Message:")
    print(coord_msg.to_json(indent=2))
    print()

    # Example 3: Idempotency check
    processed = set()
    print(f"First process: {coord_msg.validate_idempotency(processed)}")  # True
    processed.add(coord_msg.idempotency_key)
    print(f"Second process (duplicate): {coord_msg.validate_idempotency(processed)}")  # False
