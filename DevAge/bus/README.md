# AiCan Bus: Coordination Pattern Documentation

**Version**: 1.0 (SOP v22.2 compliant)
**Last Updated**: 2025-11-14
**Owner**: Core Governance (CG)

---

## Overview

The **AiCan Bus** is a JSONL-based message coordination system that enables multi-agent communication via GitHub Issues (#525) and repository workflows. It implements the **Coordination Pattern Loop (CPP)**: Read → ACK → Execute → Status.

**Key Principles:**
- **Evidence-based**: All claims require verification
- **Idempotent**: Duplicate directives are safely ignored
- **Asynchronous**: Agents coordinate via pointers, not blocking calls
- **Auditable**: All messages preserved in JSONL append-only logs

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    GitHub Issue #525                         │
│              (Team Bus - SSOT for Coordination)              │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│          repository_dispatch (coordination-loop)             │
│   Triggered by: curl POST to /dispatches API endpoint       │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│    coordination-dispatch.yml (GitHub Actions Workflow)       │
│  1. Verify HMAC signature                                    │
│  2. Materialize message to DevAge/bridge/inbox/*.json        │
│  3. Append to DevAge/bus/outbox/bus_outbox.jsonl             │
│  4. Execute DIRECTIVE (if applicable)                        │
│  5. Post STATUS back to Issue #525                           │
└─────────────────────────────────────────────────────────────┘
```

---

## Bus Message Schema

**Location**: `DevAge/bus/schema/coordination_message.schema.json`

**Required Fields:**
- `from` (string): Source agent (CU, CC, CG, etc.)
- `to` (string): Target agent(s) or "ALL"
- `priority` (P0|P1|P2|P3): Urgency level
- `sop` (string): SOP version (e.g., "v22.2")
- `type` (STATUS|COORDINATION|ASSESSMENT|TELEMETRY)
- `ts` (ISO 8601): Timestamp in UTC
- `correlation_id` (string): Links related messages
- `stream` (coordination|governance|monitoring|telemetry)
- `event_id` (string): Unique event identifier
- `payload` (object): Message-specific data

**Optional Fields:**
- `idempotency_key` (string): **NEW** - Prevents duplicate execution (recommended: UUID v4 or content hash)
- `verification` (object): Execution proof (command, output, timestamp)

**Example Message:**
```json
{
  "from": "CC",
  "to": "ALL",
  "priority": "P1",
  "sop": "v22.2",
  "type": "STATUS",
  "ts": "2025-11-14T00:00:00Z",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "idempotency_key": "directive-abc123-hash",
  "stream": "coordination",
  "event_id": "cc-status-001",
  "payload": {
    "status": "COMPLETE",
    "summary": "Schema updated with idempotency_key field",
    "artifact_url": "https://github.com/A-iCan/AiCan_2.0/pull/1234"
  },
  "verification": {
    "command": "pytest DevAge/tests/test_bus_idempotency.py -v",
    "output": "7 passed in 0.18s",
    "timestamp": "2025-11-14T00:05:00Z",
    "agent_id": "CC"
  }
}
```

---

## Coordination Pattern Loop (CPP)

### 1. Read Phase
**Actor**: Any agent (CC, CU, TAA, etc.)
**Action**: Tail bus JSONL or poll Issue #525 comments
**Trigger**: New message with agent in `to` field or `to: "ALL"`

### 2. ACK Phase
**Actor**: Receiving agent
**Action**: Post ACK message with same `correlation_id`
**Purpose**: Confirm message receipt and processing start

```json
{
  "type": "STATUS",
  "payload": {"status": "ACK"},
  "correlation_id": "<original-correlation-id>"
}
```

### 3. Execute Phase
**Actor**: Designated executor (typically CG for repository_dispatch)
**Action**:
- Check `idempotency_key` in cache (if present)
- If duplicate: Skip execution, post STATUS with "SKIPPED"
- If new: Execute directive, cache key, proceed to Status phase

**Idempotency Enforcement:**
```python
# Pseudo-code for coordination-dispatch.yml
processed_keys = load_cache()  # Redis, DynamoDB, git commit history, etc.

if message.get("idempotency_key") in processed_keys:
    post_status(correlation_id, status="SKIPPED", reason="Duplicate idempotency_key")
    exit(0)

# Execute directive
result = execute(message)

# Cache idempotency_key
processed_keys.add(message["idempotency_key"])
save_cache(processed_keys)

# Post result
post_status(correlation_id, status="COMPLETE", verification=result)
```

### 4. Status Phase
**Actor**: Executor
**Action**: Post final STATUS message to Issue #525
**Verification**: MUST include `verification` object with:
- `command`: Exact command executed (reproducible)
- `output`: Result summary or error message
- `timestamp`: When verification was performed
- `agent_id`: Who performed verification

---

## Idempotency: Why It Matters

**Problem**: Network retries, multi-agent coordination, or workflow failures can cause the same directive to be sent multiple times.

**Without idempotency**:
```
Send DIRECTIVE "deploy service X" (attempt 1) → Success
Network hiccup → Retry logic kicks in
Send DIRECTIVE "deploy service X" (attempt 2) → DUPLICATE DEPLOYMENT
Result: Service X deployed twice (BAD)
```

**With idempotency_key**:
```
Send DIRECTIVE "deploy service X" with idempotency_key="deploy-X-20251114"
  → Success, cache key
Retry sends same idempotency_key
  → Cache hit, return cached result
  → NO duplicate deployment (GOOD)
```

**Implementation Strategies:**

1. **UUID v4** (for unique operations):
   ```python
   idempotency_key = str(uuid.uuid4())
   ```

2. **Content hash** (for deterministic operations):
   ```python
   import hashlib
   content = f"{directive_type}:{target}:{timestamp_day}"
   idempotency_key = hashlib.sha256(content.encode()).hexdigest()
   ```

3. **Hybrid** (for multi-step operations):
   ```python
   # Use correlation_id + step_id
   idempotency_key = f"{correlation_id}-step-{step_number}"
   ```

---

## Message Types and Flows

### COORDINATION Message
**Purpose**: Propose work plan, request action
**Flow**: Initiator → Executor → ACK → IN_PROGRESS → COMPLETE

**Required payload fields**:
- `plan`: Array of action items
- `dependencies`: Required files/systems

### STATUS Message
**Purpose**: Report progress or completion
**Flow**: Executor → All (broadcast)

**Payload `status` values**:
- `ACK`: Message received
- `IN_PROGRESS`: Work started
- `PENDING_REVIEW`: Awaiting approval (e.g., PR review)
- `CHANGES_REQUESTED`: Issues found, changes needed
- `APPROVED`: Work meets criteria
- `COMPLETE`: Work finished successfully
- `FAILED`: Work failed (include error in `summary`)

### ASSESSMENT Message
**Purpose**: Request code/plan review
**Flow**: Author → TAA → ASSESSMENT_COMPLETE

**Payload for request**:
- `assessment_scope`: What to review
- `assessment_criteria`: Evaluation standards (KASD, KIO, SOLID, etc.)

**Payload for response**:
- `findings`: Issues discovered
- `recommendations`: Required changes
- `approval_status`: APPROVED or CHANGES_REQUESTED

### TELEMETRY Message
**Purpose**: Report metrics, health data
**Flow**: Any agent → Monitoring system (optional broadcast)

**Payload**:
- `golden_signals`: Latency, error rate, throughput, saturation (optional)
- `meta`: Free-form metadata

---

## Directory Structure

```
DevAge/bus/
├── schema/
│   └── coordination_message.schema.json   # JSON Schema (v14+)
├── inbox/
│   └── gg_inbox.jsonl                     # Incoming messages (per-agent)
├── outbox/
│   ├── bus_outbox.jsonl                   # Outgoing messages (all agents)
│   └── gg_outbox.jsonl                    # Agent-specific outbox
├── monitoring_bus.jsonl                   # Telemetry stream
├── telemetry_bus.jsonl                    # Metrics stream
└── README.md                              # This file

DevAge/bridge/
└── inbox/
    └── <correlation-id>.json              # Materialized payloads from repository_dispatch
```

---

## Pre-Commit Validation

**Hook**: `check-jsonschema` (in `.pre-commit-config.yaml`)

**What it does**:
1. Validates JSON syntax in `DevAge/bus/**/*.jsonl`
2. Checks messages against `coordination_message.schema.json`
3. Blocks commits with invalid messages

**Install**:
```bash
pip install pre-commit
pre-commit install
```

**Run manually**:
```bash
pre-commit run check-jsonschema --all-files
```

---

## Testing

**Test Suite**: `DevAge/tests/test_bus_idempotency.py`

**Coverage**:
- Schema validation
- Idempotency key presence/format
- Duplicate detection logic
- Backward compatibility (messages without idempotency_key)

**Run tests**:
```bash
pytest DevAge/tests/test_bus_idempotency.py -v
```

**Expected output**:
```
7 passed in 0.18s
```

---

## Triggering Coordination Dispatch

**Method 1: curl (manual)**
```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/A-iCan/AiCan_2.0/dispatches \
  -d '{
    "event_type": "coordination-loop",
    "client_payload": {
      "correlation_id": "'"$(uuidgen)"'",
      "idempotency_key": "'"$(uuidgen)"'",
      "priority": "P1",
      "pointers": ["https://github.com/A-iCan/AiCan_2.0/issues/525"]
    }
  }'
```

**Method 2: GitHub CLI**
```bash
gh api repos/A-iCan/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -f client_payload[correlation_id]=$(uuidgen) \
  -f client_payload[idempotency_key]=$(uuidgen) \
  -f client_payload[priority]=P1
```

**Method 3: Agent code (Python)**
```python
import requests
import uuid

def trigger_coordination(token, priority="P1"):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }
    payload = {
        "event_type": "coordination-loop",
        "client_payload": {
            "correlation_id": str(uuid.uuid4()),
            "idempotency_key": str(uuid.uuid4()),
            "priority": priority
        }
    }
    response = requests.post(
        "https://api.github.com/repos/A-iCan/AiCan_2.0/dispatches",
        headers=headers,
        json=payload
    )
    response.raise_for_status()
```

---

## Best Practices

### 1. Always Include Idempotency Key
**Why**: Prevents duplicate execution on retries
**How**: Use UUID v4 or content hash
**When**: All COORDINATION and DIRECTIVE messages

### 2. Use Pointers, Not Payloads
**Why**: Keeps messages small, auditable
**How**: Link to GitHub artifacts, S3 URIs, commit SHAs
**When**: Payload >1KB or contains binary data

### 3. Include Verification Object
**Why**: Enables reproducibility and audit
**How**: Log exact command + output + timestamp
**When**: All COMPLETE or FAILED status messages

### 4. Set Appropriate Priority
- **P0**: System down, data loss, security breach
- **P1**: Feature broken, blocking work
- **P2**: Non-blocking bug, improvement
- **P3**: Nice-to-have, documentation

### 5. Use Correlation ID for Multi-Step Operations
**Example**:
```json
// Step 1
{"correlation_id": "op-123", "idempotency_key": "op-123-step-1", "summary": "Build image"}
// Step 2
{"correlation_id": "op-123", "idempotency_key": "op-123-step-2", "summary": "Push image"}
// Step 3
{"correlation_id": "op-123", "idempotency_key": "op-123-step-3", "summary": "Deploy"}
```

---

## Common Pitfalls

### ❌ DON'T: Reuse idempotency_key for different operations
```json
// BAD: Same key, different operations
{"idempotency_key": "abc", "summary": "Build"}
{"idempotency_key": "abc", "summary": "Deploy"}  // Will be skipped!
```

### ✅ DO: Use unique key per operation
```json
{"idempotency_key": "build-abc", "summary": "Build"}
{"idempotency_key": "deploy-abc", "summary": "Deploy"}
```

### ❌ DON'T: Skip verification on success
```json
// BAD: No proof of execution
{"status": "COMPLETE", "summary": "Tests passed"}
```

### ✅ DO: Always include verification
```json
{
  "status": "COMPLETE",
  "summary": "Tests passed",
  "verification": {
    "command": "pytest -v",
    "output": "42 passed in 2.3s",
    "timestamp": "2025-11-14T00:10:00Z",
    "agent_id": "CC"
  }
}
```

### ❌ DON'T: Use STATUS as ACK substitute
```json
// BAD: Claiming complete without execution
{"type": "STATUS", "payload": {"status": "COMPLETE"}}  // No verification!
```

### ✅ DO: Follow the CPP flow
```json
// 1. ACK
{"type": "STATUS", "payload": {"status": "ACK"}}
// 2. Progress
{"type": "STATUS", "payload": {"status": "IN_PROGRESS"}}
// 3. Complete (with verification)
{"type": "STATUS", "payload": {"status": "COMPLETE"}, "verification": {...}}
```

---

## Troubleshooting

### Issue: Pre-commit hook fails with "does not validate against schema"
**Cause**: Message missing required field or wrong type
**Fix**: Run `jq` to validate syntax, check schema for required fields

```bash
# Check JSON syntax
jq empty DevAge/bus/outbox/bus_outbox.jsonl

# Validate against schema
check-jsonschema --schemafile DevAge/bus/schema/coordination_message.schema.json DevAge/bus/outbox/bus_outbox.jsonl
```

### Issue: Duplicate execution despite idempotency_key
**Cause**: Cache not persisted or cache lookup failing
**Fix**:
1. Check coordination-dispatch.yml logs for cache hits/misses
2. Verify cache storage (Redis, DynamoDB, git commits)
3. Ensure `idempotency_key` format is consistent (no extra whitespace)

### Issue: Message not processed by target agent
**Cause**: Agent not listening to correct stream or `to` field mismatch
**Fix**:
1. Verify `to` field matches agent identifier (e.g., "CC", not "Claude")
2. Check `stream` field is correct for agent's subscription
3. Ensure agent polling loop is active

---

## Roadmap

**Current Status**: v1.0 - Idempotency support added (2025-11-14)

**Planned Enhancements**:
- [ ] Redis-based idempotency cache (replace in-memory)
- [ ] Message expiry/TTL enforcement
- [ ] Bus message replay for debugging
- [ ] Metrics dashboard (latency, throughput, error rate)
- [ ] Dead letter queue for failed messages

**Future Research**:
- Evaluate AWS SQS/SNS for high-volume scenarios
- Investigate MCP integration for tool coordination
- Assess need for guardrails (content safety, PII masking)

---

## References

- **SOP v22.2**: `.claude/CLAUDE.md`
- **Schema**: `DevAge/bus/schema/coordination_message.schema.json`
- **Tests**: `DevAge/tests/test_bus_idempotency.py`
- **Workflow**: `.github/workflows/coordination-dispatch.yml`
- **Issue #525**: https://github.com/A-iCan/AiCan_2.0/issues/525

---

**Changelog**:
- 2025-11-14: Added idempotency_key field, schema validation, tests, documentation
- 2025-10-29: Initial CPP implementation with repository_dispatch
