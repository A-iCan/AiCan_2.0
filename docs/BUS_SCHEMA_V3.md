# Bus Schema v3 - Architecture & Implementation Guide

**Version:** 3.0
**Date:** 2025-11-16
**Status:** Production Ready
**SOP Compliance:** v25.1 Anti-Hallucination Protocol

---

## Table of Contents

1. [Overview](#overview)
2. [Design Principles](#design-principles)
3. [Schema Specification](#schema-specification)
4. [Implementation](#implementation)
5. [Coordination Loop](#coordination-loop)
6. [Testing & Verification](#testing--verification)
7. [Examples](#examples)

---

## Overview

Bus Schema v3 is the third iteration of AiCan's inter-agent communication protocol, designed for:

- **Priority-based routing**: Messages processed by urgency (0-9)
- **Idempotency**: Prevent duplicate execution via stable keys
- **Pointer-based architecture**: Heavy data referenced via URLs, not embedded
- **Type safety**: Schema-validated messages with comprehensive error handling
- **Correlation tracking**: Link related messages across agent boundaries

### Key Improvements from v2

| Feature | v2 | v3 |
|---------|----|----|
| Priority queue | ❌ No | ✅ 0-9 priority levels |
| Idempotency | ❌ No | ✅ Stable idempotency_key |
| Pointers | ⚠️ Mixed | ✅ URLs only, no payloads |
| Schema validation | ⚠️ Partial | ✅ JSON Schema + Python types |
| Status lifecycle | ✅ Yes | ✅ Enhanced with RUNNING state |

---

## Design Principles

### 1. Pointers, Not Payloads

**Problem:** Embedding large data in messages bloats the bus and creates synchronization issues.

**Solution:** All heavy data referenced via URLs.

```python
# ❌ BAD - Embedded payload
{
  "directive": {
    "kind": "ANALYZE",
    "payload": {
      "data": [...10MB of data...]  # Don't do this!
    }
  }
}

# ✅ GOOD - Pointer to data
{
  "directive": {
    "kind": "ANALYZE",
    "payload": {"scope": "claims"}
  },
  "pointers": [
    {
      "type": "github.issue",
      "url": "https://github.com/A-iCan/AiCan_2.0/issues/525",
      "label": "Analysis Source"
    }
  ]
}
```

### 2. Idempotency for At-Most-Once Execution

**Problem:** Network failures, retries, or duplicate messages can cause actions to execute multiple times.

**Solution:** Every message has a stable `idempotency_key`. Agents track processed keys and skip duplicates.

```python
# Generate deterministic key
import hashlib

key_data = f"{agent}:{directive.kind}:{primary_pointer_url}"
idempotency_key = hashlib.sha256(key_data.encode()).hexdigest()[:16]

# Check before execution
if idempotency_tracker.is_processed(idempotency_key):
    return MessageStatus.SKIPPED
```

### 3. Priority-Based Processing

**Problem:** All messages processed FIFO, regardless of urgency.

**Solution:** Priority field (0-9) allows urgent messages to jump the queue.

```python
# Sort by priority DESC, then created_at ASC
pending_messages.sort(key=lambda m: (-m.priority, m.created_at))
```

**Priority Conventions:**
- **0-2:** Background tasks, cleanup
- **3-5:** Normal operations
- **6-7:** High priority (time-sensitive)
- **8-9:** Critical/urgent (system health, incidents)

### 4. Correlation for Workflow Tracking

**Problem:** Hard to track related messages across a multi-step workflow.

**Solution:** `correlation_id` (UUID) links all messages in a logical workflow.

```python
# Initial message
msg1 = new_message(
    ...,
    correlation_id="abc-123"
)

# Related follow-up
msg2 = new_message(
    ...,
    correlation_id="abc-123"  # Same ID
)

# Query all related messages
reader.read_by_correlation("abc-123")
```

---

## Schema Specification

### Message Structure

```json
{
  "schema": "v3",
  "role": "CG",
  "agent": "CG-Research-Monetization-Lead",
  "priority": 7,
  "correlation_id": "d22de4e9-3f1a-4fdc-8b4f-2da897aa0b3b",
  "idempotency_key": "cg-analysis-issue-525-v1",
  "created_at": "2025-11-16T10:00:00Z",
  "updated_at": "2025-11-16T10:00:00Z",
  "status": "PENDING",
  "pointers": [
    {
      "type": "github.issue",
      "url": "https://github.com/A-iCan/AiCan_2.0/issues/525",
      "label": "CG Coordination Thread",
      "meta": {"issue_number": 525}
    }
  ],
  "directive": {
    "kind": "ANALYZE",
    "payload": {
      "scope": "claims-on-bus-and-repo",
      "modes": ["adversarial", "scientific"]
    }
  },
  "result": null
}
```

### Field Definitions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `schema` | string | ✅ | Must be "v3" |
| `role` | string | ✅ | High-level role (e.g., "CG", "CC", "TAA") |
| `agent` | string | ✅ | Specific agent identifier |
| `priority` | integer | ✅ | 0 (low) to 9 (critical) |
| `correlation_id` | string | ✅ | UUID v4 linking related messages |
| `idempotency_key` | string | ✅ | Stable key for deduplication |
| `created_at` | string | ✅ | ISO8601 UTC timestamp |
| `updated_at` | string | ✅ | ISO8601 UTC timestamp |
| `status` | enum | ✅ | PENDING, RUNNING, COMPLETED, FAILED, SKIPPED |
| `pointers` | array | ✅ | List of Pointer objects |
| `directive` | object | ✅ | Instruction for agent |
| `result` | object | ❌ | Optional execution result |
| `metadata` | object | ❌ | Optional additional metadata |

### Pointer Types

| Type | Usage | Example URL |
|------|-------|-------------|
| `github.issue` | GitHub issue | `https://github.com/A-iCan/AiCan_2.0/issues/525` |
| `github.pr` | GitHub PR | `https://github.com/A-iCan/AiCan_2.0/pull/123` |
| `github.comment` | Issue/PR comment | `https://github.com/.../issues/525#issuecomment-123` |
| `github.workflow_run` | Workflow run | `https://github.com/.../actions/runs/123` |
| `http`/`https` | External resource | `https://api.example.com/data` |
| `file` | Local file | `file:///path/to/data.json` |
| `internal` | Internal reference | `internal://analysis/abc-123` |

### Directive Kinds

| Kind | Purpose | Example Payload |
|------|---------|-----------------|
| `ANALYZE` | Run analysis | `{"scope": "claims", "modes": ["adversarial"]}` |
| `RESPOND` | Generate response | `{"target": "github", "issue": 525}` |
| `SYNC_STATUS` | Sync state | `{"interval_seconds": 60}` |
| `TRIGGER_WORKFLOW` | Trigger external | `{"workflow": "coordination-dispatch"}` |
| `AGGREGATE` | Combine results | `{"sources": [...]}` |
| `HEARTBEAT` | Health check | `{}` |
| `EXECUTE` | Run command | `{"command": "verify_system"}` |
| `VERIFY` | Validate state | `{"target": "domain_models"}` |

### Message Status Lifecycle

```
PENDING → RUNNING → COMPLETED
                  → FAILED
          → SKIPPED (idempotency)
```

---

## Implementation

### File Locations

```
AiCan_2.0/
├── schemas/
│   └── bus_message_v3.json          # JSON Schema definition
├── aican/
│   ├── bus/
│   │   ├── __init__.py
│   │   └── message_v3.py            # Python implementation
│   └── domain/
│       └── models.py                # LeadRecord, OpportunityRecord
├── scripts/
│   ├── verify_system_state.py       # Verification script
│   └── cg_coordination_loop.py      # CG coordination agent
├── tests/
│   ├── bus/
│   │   ├── __init__.py
│   │   └── test_message_v3.py       # Bus tests (26 tests, 100% pass)
│   └── domain/
│       ├── __init__.py
│       └── test_models.py           # Domain tests (21 tests, 100% pass)
└── DevAge/
    └── bus/
        └── message_bus.jsonl        # Live bus (7,056 lines)
```

### Python API

```python
from aican.bus.message_v3 import (
    new_message,
    new_github_issue_pointer,
    Directive,
    DirectiveKind,
    BusWriter,
    BusReader
)

# Create a message
msg = new_message(
    role="CG",
    agent="CG-Research-Monetization-Lead",
    priority=7,
    pointers=[new_github_issue_pointer(525, "Coordination Thread")],
    directive=Directive(
        kind=DirectiveKind.ANALYZE,
        payload={"scope": "claims", "modes": ["adversarial"]}
    )
)

# Write to bus
writer = BusWriter()
writer.write(msg)

# Read from bus
reader = BusReader()
pending = reader.read_by_status(MessageStatus.PENDING)
```

---

## Coordination Loop

### Algorithm

```python
def run_coordination_loop():
    # 1. Fetch pending messages for this agent
    pending = fetch_messages(role="CG", status="PENDING")

    # 2. Sort by priority (DESC), then created_at (ASC)
    pending.sort(key=lambda m: (-m.priority, m.created_at))

    # 3. Process each message
    for msg in pending:
        # 4. Check idempotency
        if idempotency_tracker.is_processed(msg.idempotency_key):
            mark_as_skipped(msg)
            continue

        # 5. Mark as RUNNING
        update_status(msg, MessageStatus.RUNNING)

        # 6. Execute directive
        result = execute_directive(msg.directive)

        # 7. Update status (COMPLETED or FAILED)
        final_status = MessageStatus.FAILED if result.error else MessageStatus.COMPLETED
        update_status(msg, final_status, result)

        # 8. Mark idempotency key as processed
        idempotency_tracker.mark_processed(msg.idempotency_key)
```

### Running the CG Coordination Loop

```bash
# Process all pending messages
python3 scripts/cg_coordination_loop.py

# Process up to 10 messages
python3 scripts/cg_coordination_loop.py --max-messages 10

# Generate status report only
python3 scripts/cg_coordination_loop.py --status-report
```

---

## Testing & Verification

### Test Coverage

```bash
# Run all bus v3 tests (26 tests)
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 tests/bus/test_message_v3.py

# Run all domain model tests (21 tests)
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 tests/domain/test_models.py

# Run system verification
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 scripts/verify_system_state.py
```

### Verified Components (2025-11-16)

| Component | Status | Evidence |
|-----------|--------|----------|
| LeadRecord/OpportunityRecord | ✅ Working | 21/21 tests pass, real execution verified |
| OfferSlotEngine | ✅ Working | Imports, instantiates, executes with real data |
| Bus Message v3 | ✅ Working | 26/26 tests pass, full CRUD operations |
| Message Bus Files | ✅ Exists | 7,056 lines in `DevAge/bus/message_bus.jsonl` |
| Agent Files | ✅ Exists | 69 agent files in `aican/agents/` |
| Recent Development | ✅ Active | 253 commits since Nov 14, 5 PRs merged |

---

## Examples

### Example 1: Create Analysis Request

```python
from aican.bus.message_v3 import (
    new_message, new_github_issue_pointer,
    Directive, DirectiveKind, BusWriter
)

# Create analysis message
msg = new_message(
    role="CG",
    agent="CG-Research-Monetization-Lead",
    priority=7,
    pointers=[
        new_github_issue_pointer(525, "Coordination Thread")
    ],
    directive=Directive(
        kind=DirectiveKind.ANALYZE,
        payload={
            "scope": "claims-on-bus-and-repo",
            "modes": ["adversarial", "scientific", "statistical"]
        }
    ),
    correlation_id="analysis-run-001"
)

# Write to bus
writer = BusWriter()
writer.write(msg)

print(f"✅ Message written: {msg.idempotency_key}")
```

### Example 2: Process Messages by Priority

```python
from aican.bus.message_v3 import BusReader, MessageStatus

# Read pending messages
reader = BusReader()
pending = reader.read_by_status(MessageStatus.PENDING)

# Sort by priority
pending.sort(key=lambda m: (-m.priority, m.created_at))

# Process highest priority first
for msg in pending:
    print(f"Processing (priority {msg.priority}): {msg.agent}")
    # ... execute directive ...
```

### Example 3: Track Workflow by Correlation

```python
from aican.bus.message_v3 import BusReader

reader = BusReader()

# Get all messages in a workflow
correlation_id = "workflow-abc-123"
workflow_messages = reader.read_by_correlation(correlation_id)

# Check progress
total = len(workflow_messages)
completed = sum(1 for m in workflow_messages if m.status == MessageStatus.COMPLETED)
print(f"Workflow progress: {completed}/{total} completed")
```

### Example 4: Idempotent Execution

```python
from aican.bus.message_v3 import new_message, DirectiveKind, Directive
import hashlib

# Create deterministic idempotency key
agent = "CG-Research-Lead"
directive_kind = "ANALYZE"
primary_pointer = "https://github.com/A-iCan/AiCan_2.0/issues/525"

key_data = f"{agent}:{directive_kind}:{primary_pointer}"
idempotency_key = hashlib.sha256(key_data.encode()).hexdigest()[:16]

# Create message with explicit key
msg = new_message(
    role="CG",
    agent=agent,
    priority=7,
    pointers=[...],
    directive=Directive(kind=DirectiveKind.ANALYZE, payload={}),
    idempotency_key=idempotency_key
)

# If we create the same message again, it will have the same key
# and be skipped during processing
```

---

## Migration from v2

### Breaking Changes

1. **Required fields added:**
   - `priority` (integer 0-9)
   - `idempotency_key` (string)

2. **Pointer structure changed:**
   - Now requires `type` enum (not freeform string)
   - `url` must be valid URI

3. **Status lifecycle:**
   - Added `RUNNING` state between PENDING and COMPLETED

### Migration Script

```python
def migrate_v2_to_v3(v2_message):
    """Convert v2 message to v3 format."""
    return {
        "schema": "v3",
        "role": v2_message.get("role", "unknown"),
        "agent": v2_message.get("agent", "unknown"),
        "priority": v2_message.get("priority", 5),  # Default: normal
        "correlation_id": v2_message.get("correlation_id") or str(uuid.uuid4()),
        "idempotency_key": generate_idempotency_key(v2_message),
        "created_at": v2_message.get("created_at"),
        "updated_at": v2_message.get("updated_at"),
        "status": v2_message.get("status", "PENDING"),
        "pointers": migrate_pointers(v2_message.get("pointers", [])),
        "directive": v2_message.get("directive"),
        "result": v2_message.get("result")
    }
```

---

## Best Practices

### 1. Always Set Appropriate Priority

```python
# Background cleanup
priority=1

# Normal operations
priority=5

# Time-sensitive
priority=7

# System health / incidents
priority=9
```

### 2. Use Factories for Common Patterns

```python
# Use factory functions
ptr = new_github_issue_pointer(525)

# Instead of manual construction
ptr = Pointer(
    type=PointerType.GITHUB_ISSUE,
    url=f"https://github.com/A-iCan/AiCan_2.0/issues/525",
    ...
)
```

### 3. Keep Directive Payloads Small

```python
# ✅ GOOD - Small parameters
directive = Directive(
    kind=DirectiveKind.ANALYZE,
    payload={"scope": "claims", "timeout_seconds": 300}
)

# ❌ BAD - Large embedded data
directive = Directive(
    kind=DirectiveKind.ANALYZE,
    payload={"data": [...megabytes...]}  # Use pointers instead!
)
```

### 4. Always Check Idempotency

```python
if idempotency_tracker.is_processed(msg.idempotency_key):
    return msg.update_status(
        MessageStatus.SKIPPED,
        Result(summary="Skipped due to idempotency")
    )
```

---

## Troubleshooting

### Message Not Processing

**Problem:** Message stays in PENDING status.

**Checklist:**
1. ✅ Is `schema` set to "v3"?
2. ✅ Is `status` set to "PENDING"?
3. ✅ Is `role` or `agent` correct for target agent?
4. ✅ Is coordination loop running?
5. ✅ Are there higher priority messages blocking?

### Duplicate Execution

**Problem:** Same action executing multiple times.

**Solution:**
1. Ensure `idempotency_key` is stable (deterministic)
2. Check idempotency tracker TTL (default: 24 hours)
3. Verify agent marks keys as processed after execution

### Priority Not Respected

**Problem:** Low priority messages processing before high priority.

**Solution:**
1. Verify coordination loop sorts by priority: `sort(key=lambda m: (-m.priority, m.created_at))`
2. Check if messages have correct priority field (0-9)

---

## References

- JSON Schema: `schemas/bus_message_v3.json`
- Python Implementation: `aican/bus/message_v3.py`
- Test Suite: `tests/bus/test_message_v3.py`
- Coordination Loop: `scripts/cg_coordination_loop.py`
- SOP v25.1: `.claude/CLAUDE.md`

---

**Last Updated:** 2025-11-16
**Maintained by:** Claude Code (CC) - Infrastructure Agent
**Status:** ✅ Production Ready (47/47 tests passing)
