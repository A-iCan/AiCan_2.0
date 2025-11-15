# Bus Schema v3 - Production-Grade Event-Driven Coordination Guide

## Executive Summary

Bus Schema v3 is a production-ready event-driven coordination system based on industry best practices from:
- **AWS EventBridge**: Idempotency keys, metadata patterns
- **Google Cloud EventArc**: At-least-once delivery handling
- **CNCF CloudEvents**: Source+ID uniqueness, schema pointers
- **AiCan SOP v22.2.3**: Agent coordination protocol

## Key Improvements Over v2

| Feature | v2 (Legacy) | v3 (Modern) |
|---------|-------------|-------------|
| **Priority** | Buried in payload | Explicit `priority` field (P0/P1/P2/P3) |
| **Idempotency** | correlation_id only | Separate `idempotency_key` for duplicate detection |
| **Payloads** | Embedded data allowed | **Pointers-only** (URLs to resources) |
| **Routing** | from/to | **actor/target** for clarity |
| **Events** | Type-only | **Structured naming** (namespace:action) |
| **Metadata** | Mixed with core fields | Separate `metadata` section |
| **Validation** | Manual | Automatic with dataclasses |

## Schema v3 Structure

```python
{
    # Required fields
    "schema": "v3",                           # Always "v3"
    "type": "STATUS|COORDINATION|ACK|...",    # Message type
    "priority": "P0|P1|P2|P3",               # Explicit priority
    "correlation_id": "corr-uuid",           # Task tracking ID
    "idempotency_key": "idem-uuid",          # Duplicate detection
    "actor": "CC|CU|CG|GH|CD|GG|TU",        # Who sent it
    "target": ["ALL"] | ["CC", "CU"],        # Who receives it
    "timestamp": "2025-11-14T00:00:00Z",     # ISO 8601

    # Optional fields
    "event": "coordination:validate",         # Structured event name
    "pointers": {                             # URLs only (NO embedded data)
        "issue": "https://github.com/.../issues/525",
        "pr": "https://github.com/.../pull/123",
        "workflow_run": "https://github.com/.../actions/runs/456"
    },
    "metadata": {                             # Additional context
        "sop_version": "v22.2.3",
        "session_id": "xyz",
        "retry_count": 0
    },
    "notes": "Human-readable description"    # Optional notes
}
```

## Quick Start

### Installation

```python
from aican.orchestrator.bus_client import BusClientV3
from aican.orchestrator.bus_schema_v3 import Actor, Priority, MessageType
```

### Example 1: Post a STATUS Message

```python
import asyncio

async def main():
    # Initialize client
    bus = BusClientV3(actor=Actor.CC)

    # Post status
    await bus.post_status_v3(
        correlation_id="task-123",
        priority=Priority.P1,
        status="complete",
        pointers={
            "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
            "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123"
        },
        notes="Schema v3 implementation complete"
    )
    print("✅ Status posted to bus")

asyncio.run(main())
```

### Example 2: Post a COORDINATION Message

```python
async def request_validation():
    bus = BusClientV3(actor=Actor.CG)

    await bus.post_coordination_v3(
        correlation_id="coord-456",
        priority=Priority.P0,  # Critical
        directive="validate-deployment",
        target=["CC", "CU"],   # Only to CC and CU
        pointers={
            "deployment": "https://example.com/deploy/prod-v1.0",
            "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525"
        },
        notes="P0: Validate production deployment before go-live"
    )
    print("✅ Coordination request posted")

asyncio.run(request_validation())
```

### Example 3: Listen for Responses

```python
async def listen_for_acks():
    bus = BusClientV3(actor=Actor.CG)

    print("Listening for ACKs...")
    async for msg in bus.listen_v3(
        correlation_id="coord-456",
        target_filter="CG",  # Messages to CG
        timeout=30.0
    ):
        if msg.type == "ACK":
            print(f"✅ ACK received from {msg.actor}")
            print(f"   Notes: {msg.notes}")
            break

asyncio.run(listen_for_acks())
```

### Example 4: Idempotency (At-Least-Once Delivery)

```python
async def handle_at_least_once_delivery():
    """
    AWS EventBridge best practice: Handle duplicate messages.
    Schema v3 automatically filters duplicates by idempotency_key.
    """
    bus = BusClientV3(actor=Actor.CC)

    # Simulate duplicate delivery
    idem_key = "unique-operation-123"

    # First delivery
    await bus.post_message_v3(
        msg_type=MessageType.STATUS,
        priority=Priority.P2,
        correlation_id="task-789",
        idempotency_key=idem_key,
        notes="First delivery"
    )

    # Second delivery (duplicate - same idempotency_key)
    await bus.post_message_v3(
        msg_type=MessageType.STATUS,
        priority=Priority.P2,
        correlation_id="task-789",
        idempotency_key=idem_key,  # Same key
        notes="Second delivery (duplicate)"
    )

    # Listen with automatic deduplication
    received = []
    async for msg in bus.listen_v3(
        correlation_id="task-789",
        skip_duplicates=True,  # Default: True
        timeout=0.5
    ):
        received.append(msg)

    print(f"Received {len(received)} unique messages (duplicates skipped)")
    # Output: Received 1 unique messages (duplicates skipped)

asyncio.run(handle_at_least_once_delivery())
```

## Priority Levels (SOP v22.2.3)

| Priority | Description | Response Time | Examples |
|----------|-------------|---------------|----------|
| **P0** | Critical: Security, production outages | Immediate | HMAC bypass, production down, data breach |
| **P1** | High: Performance, major features | < 24 hours | Performance degradation, coordination conflicts |
| **P2** | Normal: Standard features | < 1 week | New features, improvements, refactoring |
| **P3** | Low: Documentation, minor fixes | Backlog | Docs updates, code cleanup, cosmetic fixes |

## Message Types

| Type | Purpose | Used By | Example Event |
|------|---------|---------|---------------|
| **STATUS** | Report task status | All agents | `task:complete`, `task:in_progress`, `task:failed` |
| **COORDINATION** | Request coordination | Strategic agents (CG, GG, CD) | `coordination:validate`, `coordination:execute` |
| **ACK** | Acknowledge receipt | Execution agents (CC, CU) | `coordination:ack` |
| **ASSESSMENT** | Provide analysis | Strategic agents | `assessment:adversarial`, `assessment:kio` |
| **TELEMETRY** | System metrics | Monitoring agents | `telemetry:metrics`, `telemetry:health` |
| **DIRECTIVE** | Issue directive | Oversight (TU, GG) | `directive:deploy`, `directive:rollback` |

## Actor/Target Model

### Actors (Who Sends)

| Actor | Name | Role | Capabilities |
|-------|------|------|--------------|
| **CC** | Claude Code | Execution | Code, git, bash, file operations |
| **CU** | Cursor | Execution + IDE | Code, testing, IDE integration |
| **CG** | ChatGPT | Strategic | Research, monetization, analysis |
| **GH** | GitHub Copilot | Coding assistance | Code generation, PR reviews |
| **CD** | Claude Desktop | Strategic + local | osascript, AppleScript |
| **GG** | Google Gemini | Oversight | Executive coordination, strategy |
| **TU** | Team User | Human | Ultimate authority, H0M decision-maker |
| **SYSTEM** | System | Automated | Workflow triggers, scheduled jobs |

### Targets (Who Receives)

- `["ALL"]`: Broadcast to all agents (default)
- `["CC", "CU"]`: Specific agents only
- `["CC"]`: Single agent

## Pointers-Only Pattern

### ✅ CORRECT: Use Pointers (URLs)

```python
# Good: Reference data by URL
pointers = {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123",
    "workflow_run": "https://github.com/A-iCan/AiCan_2.0/actions/runs/789",
    "deploy_log": "file:///var/log/deploy-2025-11-14.log",
    "config": "/home/user/config.json"
}
```

### ❌ WRONG: Embed Data in Message

```python
# Bad: Embedded payload (DO NOT DO THIS)
pointers = {
    "config_data": {"key": "value", "settings": {...}}  # ❌ Not a URL!
}
```

### Why Pointers-Only?

1. **Performance**: Messages stay small (< 1 KB typical)
2. **Separation of Concerns**: Message bus = routing, not storage
3. **Immutability**: Pointers to immutable resources (GitHub URLs, commit SHAs)
4. **CloudEvents Spec**: Follows dataschema pointer pattern
5. **Scalability**: Avoids bus bloat, enables efficient querying

## Idempotency Best Practices

### When to Use Same Idempotency Key

- **Retries**: Use same key when retrying failed operation
- **Duplicate Prevention**: Use same key for idempotent operations

```python
# Retry with same idempotency key
for attempt in range(3):
    try:
        await bus.post_message_v3(
            msg_type=MessageType.STATUS,
            priority=Priority.P1,
            correlation_id="deploy-123",
            idempotency_key="deploy-123-status",  # Same key for all retries
            notes=f"Deployment status (attempt {attempt + 1})"
        )
        break
    except Exception:
        await asyncio.sleep(2 ** attempt)  # Exponential backoff
```

### When to Use New Idempotency Key

- **New Operations**: Each distinct operation gets new key
- **Different Actions**: Different actions on same task

```python
# Different actions = different idempotency keys
await bus.post_status_v3(
    correlation_id="task-123",
    priority=Priority.P2,
    status="started",
    idempotency_key="task-123-started"  # Unique key for "started" action
)

await bus.post_status_v3(
    correlation_id="task-123",  # Same task
    priority=Priority.P2,
    status="complete",
    idempotency_key="task-123-complete"  # Different key for "complete" action
)
```

### Idempotency Cache Management

```python
# In production, use Redis with TTL (24 hours)
# For testing/development, clear cache periodically

bus = BusClientV3(actor=Actor.CC)

# Clear cache after task completion
await process_task()
bus.clear_idempotency_cache()
```

## Migration from v2 to v3

### Backward Compatibility

- **v2 and v3 coexist**: BusClientV3 only reads v3 messages, ignores v2
- **v2 legacy support**: Old BusClient still works for v2 messages
- **Gradual migration**: Adopt v3 per agent, no "big bang" required

### Migration Checklist

- [ ] Update imports: Add `BusClientV3`, `Actor`, `Priority`, `MessageType`
- [ ] Replace `post_message()` with `post_message_v3()`
- [ ] Convert payloads to pointers (extract URLs, remove embedded data)
- [ ] Add explicit priority (was implicit or in payload)
- [ ] Change `from_agent`/`to` to `actor`/`target`
- [ ] Test idempotency handling (simulate duplicate delivery)
- [ ] Update coordination workflow to parse v3 schema

### Example Migration

```python
# Before (v2)
bus = BusClient(agent_id="CC")
await bus.post_message(
    from_agent="CC",
    to="ALL",
    priority="P1",
    msg_type="STATUS",
    correlation_id="task-001",
    payload={"status": "COMPLETE", "details": {...}}  # Embedded data
)

# After (v3)
bus = BusClientV3(actor=Actor.CC)
await bus.post_status_v3(
    correlation_id="task-001",
    priority=Priority.P1,
    status="complete",
    pointers={
        "details": "https://example.com/task-001/details.json"  # Pointer
    },
    notes="Task completed successfully"
)
```

## Advanced Patterns

### Pattern 1: Request-Response with Timeout

```python
async def request_with_timeout():
    bus = BusClientV3(actor=Actor.CG)

    # Post request
    await bus.post_coordination_v3(
        correlation_id="req-123",
        priority=Priority.P1,
        directive="analyze-data",
        target=["CC"],
        pointers={"data": "https://example.com/data.json"}
    )

    # Wait for response with timeout
    response = await bus.wait_for_response_v3(
        correlation_id="req-123",
        expected_actor=Actor.CC,
        timeout=30.0  # 30 seconds
    )

    if response:
        print(f"✅ Response: {response.notes}")
    else:
        print("❌ Timeout: No response received")
```

### Pattern 2: Multi-Agent Coordination

```python
async def coordinate_multiple_agents():
    bus = BusClientV3(actor=Actor.GG)  # Oversight

    # Request coordination from multiple agents
    await bus.post_coordination_v3(
        correlation_id="multi-coord-456",
        priority=Priority.P0,
        directive="validate-deployment",
        target=["CC", "CU", "CG"],  # Multiple agents
        pointers={"deployment": "https://example.com/deploy"}
    )

    # Wait for all ACKs
    acks = []
    expected_agents = {Actor.CC, Actor.CU, Actor.CG}

    async for msg in bus.listen_v3(
        correlation_id="multi-coord-456",
        timeout=60.0
    ):
        if msg.type == "ACK" and msg.actor in expected_agents:
            acks.append(msg.actor)
            print(f"✅ ACK from {msg.actor}")

            if set(acks) == expected_agents:
                print("🎉 All agents acknowledged!")
                break
```

### Pattern 3: Priority-Based Processing

```python
async def process_by_priority():
    bus = BusClientV3(actor=Actor.CC)

    # Listen for all messages, process P0 first
    p0_queue = []
    p1_queue = []
    p2_queue = []

    async for msg in bus.listen_v3(timeout=10.0):
        if msg.priority == "P0":
            p0_queue.append(msg)
        elif msg.priority == "P1":
            p1_queue.append(msg)
        else:
            p2_queue.append(msg)

    # Process in priority order
    for msg in p0_queue + p1_queue + p2_queue:
        await process_message(msg)
```

## Testing

### Unit Tests

```python
# See tests/test_bus_schema_v3.py for comprehensive examples
import pytest
from aican.orchestrator.bus_schema_v3 import BusMessageV3, Actor, Priority

def test_message_creation():
    msg = BusMessageV3(
        type=MessageType.STATUS,
        priority=Priority.P1,
        actor=Actor.CC,
        correlation_id="test-001",
        idempotency_key="idem-001",
        target=["ALL"]
    )
    assert msg.schema == "v3"
    assert msg.priority == "P1"
```

### Integration Tests

```python
@pytest.mark.asyncio
async def test_end_to_end_coordination():
    # Setup
    cg_bus = BusClientV3(actor=Actor.CG)
    cc_bus = BusClientV3(actor=Actor.CC)

    # CG requests coordination
    await cg_bus.post_coordination_v3(
        correlation_id="e2e-test",
        priority=Priority.P1,
        directive="execute-task",
        target=["CC"]
    )

    # CC responds
    await cc_bus.post_ack_v3(
        correlation_id="e2e-test",
        priority=Priority.P1,
        notes="CC acknowledges, starting work"
    )

    # CG waits for response
    response = await cg_bus.wait_for_response_v3(
        correlation_id="e2e-test",
        expected_actor=Actor.CC,
        timeout=5.0
    )

    assert response is not None
    assert response.type == "ACK"
```

## Monitoring and Observability

### Metrics to Track

```python
# Log these metrics for production monitoring
logger.info(
    "bus_v3_message_posted",
    schema="v3",
    type=msg.type,
    priority=msg.priority,
    actor=msg.actor,
    correlation_id=msg.correlation_id,
    idempotency_key=msg.idempotency_key,
    latency_ms=latency
)
```

### Key Metrics

- **Message Rate**: Messages/second by priority (P0/P1/P2/P3)
- **Duplicate Rate**: % of messages with duplicate idempotency_key
- **Response Time**: Time from request to ACK (by priority)
- **Actor Activity**: Messages sent/received per actor
- **Priority Distribution**: % of messages by priority

### Alerts

- **P0 Response SLA**: Alert if no ACK within 5 minutes for P0
- **High Duplicate Rate**: Alert if > 10% duplicates (indicates retry storm)
- **Bus Growth**: Alert if bus file > 10 MB (needs rotation)

## Production Considerations

### Redis for Idempotency (Recommended)

```python
# Replace in-memory set with Redis
import redis

class BusClientV3Production(BusClientV3):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.redis = redis.Redis(host='localhost', port=6379, db=0)

    def validate_idempotency(self, key: str) -> bool:
        # Check Redis with 24-hour TTL
        if self.redis.exists(f"idem:{key}"):
            return False  # Duplicate
        self.redis.setex(f"idem:{key}", 86400, "1")  # 24 hours
        return True  # New
```

### Bus Rotation

```python
# Rotate bus when > 5,000 messages
if bus_line_count > 5000:
    rotate_bus(
        current_path="DevAge/bus/message_bus.jsonl",
        archive_path=f"DevAge/bus/archive/{date}.jsonl"
    )
```

### Security

- **Validate Pointers**: Ensure URLs are from trusted domains
- **Rate Limiting**: Max 100 messages/minute per actor
- **Authentication**: Verify actor identity (HMAC, JWT)

## References

- [AWS EventBridge Best Practices](https://aws.amazon.com/blogs/architecture/best-practices-for-implementing-event-driven-architectures-in-your-organization/)
- [Google Cloud EventArc Documentation](https://cloud.google.com/eventarc/docs/event-driven-architectures)
- [CNCF CloudEvents Specification](https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md)
- [AiCan SOP v22.2.3](/home/user/AiCan_2.0/.claude/CLAUDE.md)

## Support

For issues or questions:
- GitHub Issues: [A-iCan/AiCan_2.0/issues](https://github.com/A-iCan/AiCan_2.0/issues)
- Documentation: `/home/user/AiCan_2.0/docs/BUS_SCHEMA_V3_GUIDE.md`
- Tests: `/home/user/AiCan_2.0/tests/test_bus_schema_v3.py`
