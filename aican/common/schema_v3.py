"""
Bus Message Schema v3
Enforces pointers-only, structured coordination messages
Compliant with NIST AI RMF and Google SAIF guidelines
"""
from typing import Any, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


# Type definitions
Priority = Literal["P0", "P1", "P2", "P3"]
MessageType = Literal["DIRECTIVE", "COORDINATION", "STATUS", "ACK", "REPLY"]


class BusMessageV3(BaseModel):
    """
    v3 Bus Message Schema - Pointers Only, No Payloads

    Key principles:
    - All data is referenced via pointers (URLs, file paths, issue links)
    - No large payloads embedded in messages
    - Idempotency via idempotency_key
    - Correlation via correlation_id
    - Clear priority and routing
    """

    schema: Literal["v3"] = Field(
        default="v3",
        description="Schema version identifier",
    )

    type: MessageType = Field(
        ...,
        description="Message type: DIRECTIVE, COORDINATION, STATUS, ACK, or REPLY",
    )

    priority: Priority = Field(
        default="P2",
        description="Message priority: P0 (critical) to P3 (low)",
    )

    idempotency_key: str = Field(
        ...,
        description="Unique key for idempotent processing (prevents duplicates)",
    )

    correlation_id: str = Field(
        ...,
        description="Correlation ID for tracking related messages",
    )

    from_agent: str = Field(
        ...,
        alias="from",
        description="Source agent identifier (e.g., 'CG', 'CC', 'CU')",
    )

    to_agents: list[str] = Field(
        default_factory=lambda: ["ALL"],
        alias="to",
        description="Target agent identifiers (e.g., ['CC'], ['ALL'])",
    )

    pointers: list[str] = Field(
        default_factory=list,
        description="List of URLs/paths pointing to actual data (no payloads)",
    )

    summary: str = Field(
        default="",
        description="Brief human-readable summary of the message",
    )

    ts: str | None = Field(
        default=None,
        description="ISO 8601 timestamp (auto-generated if None)",
    )

    # Optional execution details for DIRECTIVE type
    details: dict[str, Any] | None = Field(
        default=None,
        description="Optional execution details (for DIRECTIVE type only)",
    )

    @field_validator("idempotency_key", "correlation_id")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Ensure critical IDs are not empty"""
        if not v or not v.strip():
            raise ValueError("Field must be non-empty")
        return v.strip()

    @field_validator("pointers")
    @classmethod
    def validate_pointers(cls, v: list[str]) -> list[str]:
        """Ensure pointers are valid (basic check)"""
        for pointer in v:
            if not pointer or not pointer.strip():
                raise ValueError("Pointer must be non-empty string")
        return v

    def model_post_init(self, __context: Any) -> None:
        """Auto-generate timestamp if not provided"""
        if self.ts is None:
            self.ts = datetime.utcnow().isoformat() + "Z"


class DirectiveMessage(BusMessageV3):
    """Specialized DIRECTIVE message with execution details"""

    type: Literal["DIRECTIVE"] = "DIRECTIVE"

    details: dict[str, Any] = Field(
        ...,
        description="Execution details (execution_hint, cmd, etc.)",
    )


class AckMessage(BusMessageV3):
    """Specialized ACK message"""

    type: Literal["ACK"] = "ACK"


class StatusMessage(BusMessageV3):
    """Specialized STATUS message"""

    type: Literal["STATUS"] = "STATUS"


class CoordinationMessage(BusMessageV3):
    """Specialized COORDINATION message"""

    type: Literal["COORDINATION"] = "COORDINATION"


# Helper functions
def create_ack(
    *,
    correlation_id: str,
    from_agent: str,
    to_agent: str,
    summary: str,
    pointers: list[str] | None = None,
    priority: Priority = "P2",
) -> AckMessage:
    """Create an ACK message"""
    import uuid

    return AckMessage(
        idempotency_key=f"ack-{uuid.uuid4()}",
        correlation_id=correlation_id,
        **{"from": from_agent},
        to=[to_agent],
        summary=summary,
        pointers=pointers or [],
        priority=priority,
    )


def create_status(
    *,
    correlation_id: str,
    from_agent: str,
    summary: str,
    pointers: list[str],
    priority: Priority = "P2",
) -> StatusMessage:
    """Create a STATUS message"""
    import uuid

    return StatusMessage(
        idempotency_key=f"status-{uuid.uuid4()}",
        correlation_id=correlation_id,
        **{"from": from_agent},
        to=["ALL"],
        summary=summary,
        pointers=pointers,
        priority=priority,
    )
