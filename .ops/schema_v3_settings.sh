#!/usr/bin/env bash
set -euo pipefail

echo "==> CC-2: Implementing schema v3 models + portable typed settings"

# Create settings module with typed configuration
cat > aican/common/settings.py <<'PY'
"""
Portable, typed settings for AiCan 2.0
Uses pydantic-settings for environment-based configuration
"""
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AiCanSettings(BaseSettings):
    """
    Centralized settings for AiCan 2.0
    All paths and configuration should go through this class
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Bus configuration
    bus_file: Path = Field(
        default=Path("./DevAge/bus/message_bus.jsonl"),
        description="Path to the main message bus JSONL file",
    )

    team_bus_issue: int = Field(
        default=525,
        description="GitHub issue number for team coordination bus",
    )

    team_bus_repo: str = Field(
        default="A-iCan/AiCan_2.0",
        description="GitHub repository for team coordination",
    )

    # Agent configuration
    agent_loop_interval: int = Field(
        default=30,
        description="Agent loop polling interval in seconds",
    )

    max_retries: int = Field(
        default=3,
        description="Maximum retries for transient failures",
    )

    # Observability
    otel_endpoint: Optional[str] = Field(
        default=None,
        description="OpenTelemetry collector endpoint (e.g., http://localhost:4318)",
    )

    enable_telemetry: bool = Field(
        default=True,
        description="Enable OpenTelemetry instrumentation",
    )

    # Security
    enable_guardrails: bool = Field(
        default=True,
        description="Enable AWS Bedrock Guardrails for safety checks",
    )

    guardrail_id: Optional[str] = Field(
        default=None,
        description="AWS Bedrock Guardrail ID",
    )

    guardrail_version: Optional[str] = Field(
        default=None,
        description="AWS Bedrock Guardrail version",
    )

    # Execution
    allowed_execution_modes: list[str] = Field(
        default=["local-shell", "gh"],
        description="Allowed execution modes for DIRECTIVE commands",
    )


# Global settings instance
settings = AiCanSettings()
PY

# Create schema v3 models
cat > aican/common/schema_v3.py <<'PY'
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
PY

# Create __init__.py for common module
cat > aican/common/__init__.py <<'PY'
"""
AiCan Common Utilities
Shared settings, schemas, and utilities
"""
from aican.common.settings import settings, AiCanSettings
from aican.common.schema_v3 import (
    BusMessageV3,
    DirectiveMessage,
    AckMessage,
    StatusMessage,
    CoordinationMessage,
    create_ack,
    create_status,
)

__all__ = [
    "settings",
    "AiCanSettings",
    "BusMessageV3",
    "DirectiveMessage",
    "AckMessage",
    "StatusMessage",
    "CoordinationMessage",
    "create_ack",
    "create_status",
]
PY

# Create .env.example template
cat > .env.example <<'ENV'
# AiCan 2.0 Configuration
# Copy to .env and customize

# Bus Configuration
BUS_FILE=./DevAge/bus/message_bus.jsonl
TEAM_BUS_ISSUE=525
TEAM_BUS_REPO=A-iCan/AiCan_2.0

# Agent Configuration
AGENT_LOOP_INTERVAL=30
MAX_RETRIES=3

# Observability
OTEL_ENDPOINT=http://localhost:4318
ENABLE_TELEMETRY=true

# Security
ENABLE_GUARDRAILS=true
GUARDRAIL_ID=
GUARDRAIL_VERSION=

# Execution
ALLOWED_EXECUTION_MODES=local-shell,gh
ENV

echo "✅ CC-2 Complete: Schema v3 + portable settings implemented"
