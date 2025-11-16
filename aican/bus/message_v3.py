"""
Bus Message v3 - Schema-compliant message handling
===================================================

This module provides type-safe, validated message creation and handling
for the AiCan inter-agent communication bus (v3 schema).

Design Principles:
- Pointers, not payloads: Heavy data referenced via URLs
- Idempotency: Same action = same idempotency_key
- Priority-based: 0 (low) to 9 (critical)
- Immutable: Messages are frozen dataclasses

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import json
import hashlib
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from pathlib import Path
from enum import Enum


class MessageStatus(str, Enum):
    """Message lifecycle states."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class DirectiveKind(str, Enum):
    """Types of directives."""
    ANALYZE = "ANALYZE"
    RESPOND = "RESPOND"
    SYNC_STATUS = "SYNC_STATUS"
    TRIGGER_WORKFLOW = "TRIGGER_WORKFLOW"
    AGGREGATE = "AGGREGATE"
    HEARTBEAT = "HEARTBEAT"
    EXECUTE = "EXECUTE"
    VERIFY = "VERIFY"


class PointerType(str, Enum):
    """Types of pointers."""
    GITHUB_ISSUE = "github.issue"
    GITHUB_COMMENT = "github.comment"
    GITHUB_WORKFLOW_RUN = "github.workflow_run"
    GITHUB_REPO = "github.repo"
    GITHUB_PR = "github.pr"
    HTTP = "http"
    HTTPS = "https"
    FILE = "file"
    INTERNAL = "internal"


@dataclass(frozen=True)
class Pointer:
    """
    Reference to external resource (URL-based, no embedded data).

    Examples:
        >>> ptr = Pointer(
        ...     type=PointerType.GITHUB_ISSUE,
        ...     url="https://github.com/A-iCan/AiCan_2.0/issues/525",
        ...     label="CG Coordination Thread",
        ...     meta={"issue_number": 525}
        ... )
    """
    type: PointerType
    url: str
    label: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "type": self.type.value if isinstance(self.type, PointerType) else self.type,
            "url": self.url,
            "label": self.label,
            "meta": self.meta
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Pointer":
        """Create from dictionary."""
        return cls(
            type=PointerType(data["type"]) if isinstance(data["type"], str) else data["type"],
            url=data["url"],
            label=data.get("label"),
            meta=data.get("meta", {})
        )


@dataclass(frozen=True)
class Directive:
    """
    Instruction for agent execution.

    Examples:
        >>> directive = Directive(
        ...     kind=DirectiveKind.ANALYZE,
        ...     payload={"scope": "claims", "modes": ["adversarial"]}
        ... )
    """
    kind: DirectiveKind
    payload: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "kind": self.kind.value if isinstance(self.kind, DirectiveKind) else self.kind,
            "payload": self.payload
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Directive":
        """Create from dictionary."""
        return cls(
            kind=DirectiveKind(data["kind"]) if isinstance(data["kind"], str) else data["kind"],
            payload=data.get("payload", {})
        )


@dataclass(frozen=True)
class Result:
    """
    Execution result summary.

    Examples:
        >>> result = Result(
        ...     summary="Analysis complete: 5/6 tests passed",
        ...     pointers=[...],
        ...     metrics={"duration_ms": 1234}
        ... )
    """
    summary: Optional[str] = None
    pointers: List[Pointer] = field(default_factory=list)
    error: Optional[str] = None
    error_code: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "summary": self.summary,
            "pointers": [p.to_dict() for p in self.pointers],
            "error": self.error,
            "error_code": self.error_code,
            "metrics": self.metrics
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Result":
        """Create from dictionary."""
        return cls(
            summary=data.get("summary"),
            pointers=[Pointer.from_dict(p) for p in data.get("pointers", [])],
            error=data.get("error"),
            error_code=data.get("error_code"),
            metrics=data.get("metrics", {})
        )


@dataclass(frozen=True)
class BusMessageV3:
    """
    Schema-compliant bus message (v3).

    This is the canonical message format for inter-agent communication.

    Examples:
        >>> msg = new_message(
        ...     role="CG",
        ...     agent="CG-Research-Monetization-Lead",
        ...     priority=7,
        ...     pointers=[...],
        ...     directive=Directive(kind=DirectiveKind.ANALYZE, payload={...})
        ... )
    """
    schema: str
    role: str
    agent: str
    priority: int
    correlation_id: str
    idempotency_key: str
    created_at: str
    updated_at: str
    status: MessageStatus
    pointers: List[Pointer]
    directive: Directive
    result: Optional[Result] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate message fields."""
        if self.schema != "v3":
            raise ValueError(f"Invalid schema version: {self.schema} (expected 'v3')")

        if not 0 <= self.priority <= 9:
            raise ValueError(f"Priority must be 0-9: {self.priority}")

        # Convert status to enum if string
        if isinstance(self.status, str):
            object.__setattr__(self, 'status', MessageStatus(self.status))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "schema": self.schema,
            "role": self.role,
            "agent": self.agent,
            "priority": self.priority,
            "correlation_id": self.correlation_id,
            "idempotency_key": self.idempotency_key,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status.value if isinstance(self.status, MessageStatus) else self.status,
            "pointers": [p.to_dict() for p in self.pointers],
            "directive": self.directive.to_dict(),
            "result": self.result.to_dict() if self.result else None,
            "metadata": self.metadata
        }

    def to_jsonl(self) -> str:
        """Convert to JSONL format (single line JSON)."""
        return json.dumps(self.to_dict(), separators=(',', ':'))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BusMessageV3":
        """Create from dictionary."""
        return cls(
            schema=data["schema"],
            role=data["role"],
            agent=data["agent"],
            priority=data["priority"],
            correlation_id=data["correlation_id"],
            idempotency_key=data["idempotency_key"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            status=MessageStatus(data["status"]) if isinstance(data["status"], str) else data["status"],
            pointers=[Pointer.from_dict(p) for p in data["pointers"]],
            directive=Directive.from_dict(data["directive"]),
            result=Result.from_dict(data["result"]) if data.get("result") else None,
            metadata=data.get("metadata", {})
        )

    @classmethod
    def from_jsonl(cls, line: str) -> "BusMessageV3":
        """Create from JSONL format."""
        return cls.from_dict(json.loads(line))

    def update_status(self, status: MessageStatus, result: Optional[Result] = None) -> "BusMessageV3":
        """Create updated message with new status and result."""
        from dataclasses import replace

        return replace(
            self,
            status=status,
            updated_at=datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            result=result if result is not None else self.result
        )


# Factory functions

def new_message(
    role: str,
    agent: str,
    priority: int,
    pointers: List[Pointer],
    directive: Directive,
    correlation_id: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> BusMessageV3:
    """
    Factory for creating new bus messages.

    Args:
        role: Agent role (e.g., "CG", "CC", "TAA")
        agent: Specific agent identifier
        priority: 0 (low) to 9 (critical)
        pointers: List of Pointer objects
        directive: Directive object
        correlation_id: Optional UUID (generated if not provided)
        idempotency_key: Optional stable key (generated if not provided)
        metadata: Optional additional metadata

    Returns:
        New BusMessageV3 instance

    Examples:
        >>> msg = new_message(
        ...     role="CG",
        ...     agent="CG-Research-Lead",
        ...     priority=7,
        ...     pointers=[Pointer(...)],
        ...     directive=Directive(kind=DirectiveKind.ANALYZE, payload={})
        ... )
    """
    now = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

    # Generate correlation_id if not provided
    if correlation_id is None:
        correlation_id = str(uuid.uuid4())

    # Generate idempotency_key if not provided
    if idempotency_key is None:
        # Create deterministic key from agent + directive + primary pointer
        key_data = f"{agent}:{directive.kind.value}:{pointers[0].url if pointers else ''}"
        idempotency_key = hashlib.sha256(key_data.encode()).hexdigest()[:16]

    return BusMessageV3(
        schema="v3",
        role=role,
        agent=agent,
        priority=priority,
        correlation_id=correlation_id,
        idempotency_key=idempotency_key,
        created_at=now,
        updated_at=now,
        status=MessageStatus.PENDING,
        pointers=pointers,
        directive=directive,
        result=None,
        metadata=metadata or {}
    )


def new_github_issue_pointer(issue_number: int, label: Optional[str] = None, repo: str = "A-iCan/AiCan_2.0") -> Pointer:
    """
    Factory for GitHub issue pointers.

    Args:
        issue_number: GitHub issue number
        label: Optional human-readable label
        repo: Repository in format "owner/repo"

    Returns:
        Pointer to GitHub issue

    Examples:
        >>> ptr = new_github_issue_pointer(525, "CG Coordination Thread")
    """
    return Pointer(
        type=PointerType.GITHUB_ISSUE,
        url=f"https://github.com/{repo}/issues/{issue_number}",
        label=label or f"Issue #{issue_number}",
        meta={"issue_number": issue_number}
    )


def new_github_pr_pointer(pr_number: int, label: Optional[str] = None, repo: str = "A-iCan/AiCan_2.0") -> Pointer:
    """Factory for GitHub PR pointers."""
    return Pointer(
        type=PointerType.GITHUB_PR,
        url=f"https://github.com/{repo}/pull/{pr_number}",
        label=label or f"PR #{pr_number}",
        meta={"pr_number": pr_number}
    )


# Bus reader/writer utilities

class BusWriter:
    """Write messages to bus JSONL file."""

    def __init__(self, bus_path: Path = Path("DevAge/bus/message_bus.jsonl")):
        self.bus_path = bus_path
        self.bus_path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, message: BusMessageV3):
        """Append message to bus."""
        with self.bus_path.open("a") as f:
            f.write(message.to_jsonl() + "\n")

    def write_batch(self, messages: List[BusMessageV3]):
        """Append multiple messages to bus."""
        with self.bus_path.open("a") as f:
            for msg in messages:
                f.write(msg.to_jsonl() + "\n")


class BusReader:
    """Read messages from bus JSONL file."""

    def __init__(self, bus_path: Path = Path("DevAge/bus/message_bus.jsonl")):
        self.bus_path = bus_path

    def read_all(self, schema_filter: Optional[str] = "v3") -> List[BusMessageV3]:
        """
        Read all messages from bus.

        Args:
            schema_filter: Optional schema version to filter (default: "v3")

        Returns:
            List of BusMessageV3 messages
        """
        if not self.bus_path.exists():
            return []

        messages = []
        with self.bus_path.open("r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    if schema_filter and data.get("schema") != schema_filter:
                        continue

                    messages.append(BusMessageV3.from_dict(data))
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    # Skip malformed messages
                    continue

        return messages

    def read_by_status(self, status: MessageStatus) -> List[BusMessageV3]:
        """Read messages with specific status."""
        return [msg for msg in self.read_all() if msg.status == status]

    def read_by_agent(self, agent: str) -> List[BusMessageV3]:
        """Read messages for specific agent."""
        return [msg for msg in self.read_all() if msg.agent == agent]

    def read_by_correlation(self, correlation_id: str) -> List[BusMessageV3]:
        """Read messages with specific correlation ID."""
        return [msg for msg in self.read_all() if msg.correlation_id == correlation_id]
