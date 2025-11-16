# AiCan Bus Message Schemas

This directory contains JSON Schema definitions for AiCan bus messages.

## Files

- **bus_v3.json** - JSON Schema Draft 2020-12 for Team Bus v3 messages

## Usage

### Validating Bus Messages

Use the validator script to check JSONL files against the v3 schema:

```bash
# Validate a single file
python tools/validate_bus_v3.py bus_outbox.jsonl

# Validate multiple files
python tools/validate_bus_v3.py message_bus.jsonl bus_outbox.jsonl

# Use custom schema
python tools/validate_bus_v3.py --schema schema/bus_v3.json bus_outbox.jsonl

# Show all errors (not just first 10)
python tools/validate_bus_v3.py --verbose bus_outbox.jsonl
```

### Creating Valid v3 Messages

Required fields:
- `schema`: Must be "v3"
- `kind`: One of DIRECTIVE, STATUS, EVENT, DIGEST, ERROR
- `source`: Message source identifier
- `role`: Logical role (CG, CU, CC, etc.)
- `from`: Sender identifier
- `to`: Recipient identifier
- `correlation_id`: Unique correlation ID
- `idempotency_key`: Unique idempotency key
- `priority`: Integer 0-9
- `ts`: ISO8601 timestamp
- `body`: Message body string
- `pointers`: Array of file path strings (can be empty)

Optional fields:
- `event_type`: Specific event identifier (e.g., "cg.status.research_blueprint")
- `intent`: Routing/semantic intent (e.g., "cg.research.monetization")
- `causation_id`: Parent message correlation_id (for tracing chains)
- `data`: Small structured payload (large artifacts go in pointers)
- `meta`: Additional metadata (experiment_id, status, owner, etc.)

Example:

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "event_type": "cg.research.blueprint",
  "intent": "cg.research.monetization",
  "source": "cg_research_agent",
  "role": "CG",
  "from": "CG1",
  "to": "CC1",
  "correlation_id": "cc1-research-20251116-001",
  "causation_id": "cc1-directive-20251116-001",
  "idempotency_key": "cg1-status-20251116-001",
  "priority": 5,
  "ts": "2025-11-16T21:00:00Z",
  "body": "Research Blueprint: Enterprise Pricing",
  "pointers": [".claude/research/pricing_blueprint_20251116.md"],
  "data": {
    "confidence": "high",
    "research_hours": 0.75
  },
  "meta": {
    "experiment_id": "E1-research-blueprint-v1",
    "status": "completed"
  }
}
```

## CI Integration

The `bus-schema-validator.yml` workflow automatically validates all bus JSONL files on PR/push:

```yaml
# Runs automatically when bus files change
on:
  pull_request:
    paths:
      - '**.jsonl'
      - 'schema/bus_v3.json'
      - 'tools/validate_bus_v3.py'
```

Failed validation blocks merge (exit code 1).

## Metrics

The validator reports the **G3_malformed_messages** metric:

- **G3 = 0**: All messages valid ✅
- **G3 > 0**: Schema violations detected ❌

This metric is tracked in E1 experiment observations (`metrics/cg_e1_observations.jsonl`).

## References

- **Validator:** `tools/validate_bus_v3.py`
- **CG Blueprint Prompt:** `.claude/agents/cg-research-blueprint.md`
- **Team Bus Protocol:** `.claude/commands/bus.md`
- **Metrics:** `metrics/cg_e1_observations.jsonl`
- **Issue:** #525 (E1 activation), #216 (Team Bus protocol)
