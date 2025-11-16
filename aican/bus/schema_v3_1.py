"""
AiCan Bus Schema v3.1 - Event-driven message schema with enhanced routing.

Adds to v3:
- event_type: Machine-parseable event taxonomy
- intent: Semantic routing hint
- causation_id: Parent message tracking for fan-out scenarios
- data: Optional structured payload for small data (<4KB)

Maintains backward compatibility with v3.

Reference: /home/user/AiCan_2.0/docs/architecture/cg-architecture-decisions-v3.md
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator
from datetime import datetime
import json


class BusPointer(BaseModel):
    """Pointer to external artifact (file, URL, etc.)."""
    type: str = Field(..., description="Pointer type (e.g., 'research_report', 'log_file', 'code_diff')")
    path: Optional[str] = Field(None, description="File system path")
    url: Optional[str] = Field(None, description="URL if remote resource")
    format: Optional[str] = Field(None, description="Format (markdown, json, yaml, etc.)")
    size_kb: Optional[float] = Field(None, description="Size in kilobytes")
    description: Optional[str] = Field(None, description="Human-readable description")

    @validator('path', 'url')
    def at_least_one_location(cls, v, values):
        """Ensure either path or url is provided."""
        if not v and not values.get('path') and not values.get('url'):
            raise ValueError("Must provide either 'path' or 'url'")
        return v


class BusMessageV3_1(BaseModel):
    """
    AiCan Bus Message Schema v3.1

    Event-driven message format for agent coordination.
    Backward compatible with v3 (new fields are optional).
    """

    # Core envelope (v3 fields)
    schema: str = Field(default="v3.1", description="Schema version")
    kind: Literal["DIRECTIVE", "STATUS", "ACK", "ERROR", "QUERY", "RESPONSE"] = Field(
        ..., description="Message kind"
    )
    source: str = Field(..., description="Originating system/agent")
    role: str = Field(..., description="Agent role (CU, CG, CC, daemon, etc.)")
    from_: str = Field(..., alias="from", description="Sender identifier")
    to: List[str] = Field(..., description="Recipient identifier(s)")
    correlation_id: str = Field(..., description="Workflow/session identifier")
    idempotency_key: str = Field(..., description="Unique message identifier for deduplication")
    priority: int = Field(default=5, ge=0, le=9, description="Priority (0-9)")
    ts: str = Field(..., description="ISO 8601 timestamp")
    body: str = Field(..., description="Human-readable message body")
    pointers: Optional[List[BusPointer]] = Field(default=None, description="References to external artifacts")
    meta: Optional[Dict[str, Any]] = Field(default=None, description="Extensible metadata")

    # New v3.1 fields (all optional for backward compatibility)
    event_type: Optional[str] = Field(
        None,
        description="Machine-parseable event type (e.g., 'cg.status.research_blueprint')",
        pattern=r"^[a-z0-9]+(\.[a-z0-9_]+)+$"
    )
    intent: Optional[str] = Field(
        None,
        description="Semantic routing hint (e.g., 'cg.research.monetization')",
        pattern=r"^[a-z0-9]+(\.[a-z0-9_]+)+$"
    )
    causation_id: Optional[str] = Field(
        None,
        description="Specific parent message that caused this message (for fan-out tracking)"
    )
    data: Optional[Dict[str, Any]] = Field(
        None,
        description="Small structured payload (<4KB). Use pointers for large artifacts.",
        max_length=4096  # Rough limit on serialized JSON size
    )

    class Config:
        """Pydantic config."""
        populate_by_name = True  # Allow both 'from' and 'from_' as field names
        json_schema_extra = {
            "example": {
                "schema": "v3.1",
                "event_type": "cg.status.research_blueprint",
                "kind": "STATUS",
                "source": "aican.orchestrator.cg",
                "role": "CG",
                "from": "cg-instance-1",
                "to": ["CU", "USER"],
                "correlation_id": "workflow-2025-11-16-001",
                "causation_id": "directive-msg-456",
                "idempotency_key": "cg-status-20251116-181500-abc",
                "priority": 5,
                "intent": "cg.research.monetization",
                "ts": "2025-11-16T18:15:00Z",
                "body": "Research completed: 3 high-confidence patterns identified",
                "data": {
                    "summary": "Found 3 monetization opportunities with >70% confidence",
                    "metrics": {
                        "P2_time_to_insight_hours": 2.5,
                        "G1_actionability_score": 0.87
                    }
                },
                "pointers": [
                    {
                        "type": "research_report",
                        "path": "/research/outputs/monetization-analysis-20251116.md",
                        "format": "markdown",
                        "size_kb": 45
                    }
                ],
                "meta": {
                    "experiment_id": "E1-research-blueprint-v1",
                    "model_used": "claude-sonnet-4-5",
                    "cost_usd": 0.12
                }
            }
        }

    @validator('ts')
    def validate_timestamp(cls, v):
        """Validate ISO 8601 timestamp format."""
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError as e:
            raise ValueError(f"Invalid ISO 8601 timestamp: {e}")
        return v

    @validator('priority')
    def validate_priority(cls, v, values):
        """
        Validate priority and check for critical priority requirements.
        Priority 7-9 requires meta.escalation_reason.
        """
        if v >= 7:
            meta = values.get('meta')
            if not meta or 'escalation_reason' not in meta:
                raise ValueError(f"Priority {v} requires meta.escalation_reason")
        return v

    @validator('data')
    def validate_data_size(cls, v):
        """Ensure data payload is small (<4KB when serialized)."""
        if v:
            serialized = json.dumps(v)
            if len(serialized) > 4096:
                raise ValueError(
                    f"data payload too large ({len(serialized)} bytes). "
                    "Use pointers for large artifacts."
                )
        return v

    def to_jsonl(self) -> str:
        """Serialize to JSONL format for bus storage."""
        return self.model_dump_json(by_alias=True, exclude_none=True)

    @classmethod
    def from_jsonl(cls, line: str) -> "BusMessageV3_1":
        """Deserialize from JSONL format."""
        data = json.loads(line)
        return cls.model_validate(data)

    def get_latency_ms(self, end_ts: Optional[str] = None) -> Optional[float]:
        """
        Calculate latency in milliseconds from this message to end timestamp.

        Args:
            end_ts: End timestamp (ISO 8601). If None, uses current time.

        Returns:
            Latency in milliseconds, or None if timestamps invalid.
        """
        try:
            start = datetime.fromisoformat(self.ts.replace('Z', '+00:00'))
            if end_ts:
                end = datetime.fromisoformat(end_ts.replace('Z', '+00:00'))
            else:
                end = datetime.now(start.tzinfo)

            delta = end - start
            return delta.total_seconds() * 1000
        except (ValueError, AttributeError):
            return None


# Backward compatibility: v3 message can be loaded as v3.1
class BusMessageV3(BaseModel):
    """Legacy v3 message schema (for backward compatibility testing)."""
    schema: str = "v3"
    kind: Literal["DIRECTIVE", "STATUS", "ACK", "ERROR", "QUERY", "RESPONSE"]
    source: str
    role: str
    from_: str = Field(..., alias="from")
    to: List[str]
    correlation_id: str
    idempotency_key: str
    priority: int = Field(default=5, ge=0, le=9)
    ts: str
    body: str
    pointers: Optional[List[BusPointer]] = None
    meta: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True

    def upgrade_to_v3_1(self) -> BusMessageV3_1:
        """Upgrade v3 message to v3.1 (adding new optional fields as None)."""
        data = self.model_dump(by_alias=True)
        data['schema'] = 'v3.1'
        return BusMessageV3_1.model_validate(data)


# Example usage and testing
if __name__ == "__main__":
    print("=" * 80)
    print("AiCan Bus Schema v3.1 - Example Messages")
    print("=" * 80)

    # Example 1: Full v3.1 message with all new fields
    msg_v3_1 = BusMessageV3_1(
        event_type="cg.status.research_blueprint",
        kind="STATUS",
        source="aican.orchestrator.cg",
        role="CG",
        from_="cg-instance-1",
        to=["CU", "USER"],
        correlation_id="workflow-2025-11-16-001",
        causation_id="directive-msg-456",
        idempotency_key="cg-status-20251116-181500-abc",
        priority=5,
        intent="cg.research.monetization",
        ts="2025-11-16T18:15:00Z",
        body="Research completed: 3 high-confidence patterns identified",
        data={
            "summary": "Found 3 monetization opportunities with >70% confidence",
            "metrics": {
                "P2_time_to_insight_hours": 2.5,
                "G1_actionability_score": 0.87
            }
        },
        pointers=[
            BusPointer(
                type="research_report",
                path="/research/outputs/monetization-analysis-20251116.md",
                format="markdown",
                size_kb=45
            )
        ],
        meta={
            "experiment_id": "E1-research-blueprint-v1",
            "model_used": "claude-sonnet-4-5",
            "cost_usd": 0.12
        }
    )

    print("\n✅ Example 1: Full v3.1 Message")
    print(msg_v3_1.model_dump_json(indent=2, by_alias=True, exclude_none=True))

    # Example 2: Minimal v3.1 message (backward compatible with v3)
    msg_minimal = BusMessageV3_1(
        kind="DIRECTIVE",
        source="user.terminal",
        role="USER",
        from_="user-001",
        to=["CG"],
        correlation_id="workflow-2025-11-16-002",
        idempotency_key="user-directive-20251116-002",
        ts="2025-11-16T18:20:00Z",
        body="Research bus schema best practices"
    )

    print("\n✅ Example 2: Minimal v3.1 Message (v3 compatible)")
    print(msg_minimal.model_dump_json(indent=2, by_alias=True, exclude_none=True))

    # Example 3: Critical priority message with escalation reason
    msg_critical = BusMessageV3_1(
        event_type="system.error.production_outage",
        kind="ERROR",
        source="aican.monitoring.daemon",
        role="daemon",
        from_="monitor-daemon-1",
        to=["CC", "USER"],
        correlation_id="incident-2025-11-16-001",
        idempotency_key="monitor-error-20251116-001",
        priority=9,
        intent="system.alert.critical",
        ts="2025-11-16T18:25:00Z",
        body="Production API returning 500 errors (>10% error rate)",
        data={
            "error_rate_pct": 15.3,
            "affected_endpoints": ["/api/agents/product", "/api/taa/process_lead"],
            "duration_seconds": 120
        },
        meta={
            "escalation_reason": "Production outage affecting customer-facing APIs",
            "severity": "P0",
            "on_call": "cc-instance-1"
        }
    )

    print("\n✅ Example 3: Critical Priority Message (P9)")
    print(msg_critical.model_dump_json(indent=2, by_alias=True, exclude_none=True))

    # Example 4: Backward compatibility - v3 upgrade to v3.1
    msg_v3_legacy = BusMessageV3(
        kind="STATUS",
        source="aican.orchestrator.cu",
        role="CU",
        from_="cu-instance-1",
        to=["CG"],
        correlation_id="workflow-2025-11-16-003",
        idempotency_key="cu-status-20251116-003",
        ts="2025-11-16T18:30:00Z",
        body="Code review completed",
        pointers=[
            BusPointer(
                type="code_diff",
                path="/code/reviews/diff-20251116.patch"
            )
        ]
    )

    msg_v3_upgraded = msg_v3_legacy.upgrade_to_v3_1()

    print("\n✅ Example 4: v3 Message Upgraded to v3.1")
    print("Original v3:")
    print(msg_v3_legacy.model_dump_json(indent=2, by_alias=True))
    print("\nUpgraded to v3.1:")
    print(msg_v3_upgraded.model_dump_json(indent=2, by_alias=True, exclude_none=True))

    # Test latency calculation
    print("\n" + "=" * 80)
    print("Latency Calculation Test")
    print("=" * 80)

    latency_ms = msg_v3_1.get_latency_ms("2025-11-16T18:15:02.500Z")
    print(f"Latency from {msg_v3_1.ts} to 2025-11-16T18:15:02.500Z: {latency_ms}ms")

    print("\n✅ All examples generated successfully!")
