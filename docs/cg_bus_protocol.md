# CG Bus Protocol - Message Templates & Usage

**Version:** v3
**Agent:** CG (Research & Monetization Lead)
**Hub:** Issue #216

## Overview

CG uses the bus (Issue #216) for:
1. Receiving DIRECTIVE messages from other agents
2. Posting STATUS updates about experiments
3. Posting ERROR messages when failures occur
4. Coordinating with coordination-dispatch.yml workflow

## Message Schema v3

All messages use schema v3 from `aican/orchestrator/bus_schema_v3.py`.

### Required Fields

```json
{
  "schema": "v3",
  "type": "STATUS | DIRECTIVE | COORDINATION | ERROR",
  "priority": "P0 | P1 | P2 | P3",
  "correlation_id": "unique-task-id",
  "idempotency_key": "unique-operation-id",
  "actor": "CG",
  "target": ["ALL"] | ["CC", "CU"],
  "timestamp": "2025-11-16T00:00:00Z"
}
```

### Optional Fields

```json
{
  "event": "namespace:action",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/216",
    "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123"
  },
  "metadata": {
    "hypothesis_id": "H1",
    "experiment_id": "E1"
  },
  "notes": "Human-readable description"
}
```

## Message Templates

### 1. DIRECTIVE from CG → Coordination Workflow

**Purpose:** Trigger an experiment via coordination-dispatch.yml

```json
{
  "schema": "v3",
  "type": "DIRECTIVE",
  "actor": "CG",
  "priority": "P1",
  "correlation_id": "cg-20251116-001",
  "idempotency_key": "cg-h1-e1-devapp-scaffolder",
  "target": ["ALL"],
  "event": "cg:run_experiment",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/216",
    "branch": "https://github.com/A-iCan/AiCan_2.0/tree/feature/h1-e1-devapp-scaffolder"
  },
  "metadata": {
    "directive_kind": "RUN_EXPERIMENT",
    "hypothesis_id": "H1",
    "experiment_id": "E1",
    "branch": "feature/h1-e1-devapp-scaffolder",
    "expected_outcomes": {
      "max_setup_time_minutes": 20,
      "no_regression_on_existing_apps": true
    }
  },
  "notes": "Run experiment H1/E1: DevApp monetizable scaffolder",
  "timestamp": "2025-11-16T00:00:00Z"
}
```

### 2. STATUS from CG after Running Experiment

**Purpose:** Report experiment results

```json
{
  "schema": "v3",
  "type": "STATUS",
  "actor": "CG",
  "priority": "P1",
  "correlation_id": "cg-20251116-001",
  "idempotency_key": "cg-status-h1-e1-devapp-scaffolder",
  "target": ["ALL"],
  "event": "task:complete",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123",
    "workflow_run": "https://github.com/A-iCan/AiCan_2.0/actions/runs/0000000000"
  },
  "metadata": {
    "hypothesis_id": "H1",
    "experiment_id": "E1",
    "result": "ACCEPTED",
    "metrics": {
      "baseline_setup_minutes": 45,
      "post_change_setup_minutes": 17,
      "tests_passed": true,
      "synthetic_flows_passed": 3
    },
    "risk_assessment": "Medium positive impact, low regression risk after tests added."
  },
  "notes": "H1/E1 DevApp scaffolder completed; no regressions detected.",
  "timestamp": "2025-11-16T01:10:00Z"
}
```

### 3. ERROR Message

**Purpose:** Report failures that require attention

```json
{
  "schema": "v3",
  "type": "COORDINATION",
  "actor": "CG",
  "priority": "P0",
  "correlation_id": "cg-20251116-002",
  "idempotency_key": "cg-error-h2-e1-agent-pr-failure",
  "target": ["ALL"],
  "event": "error:processing_failed",
  "pointers": {
    "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
    "pr": "https://github.com/A-iCan/AiCan_2.0/pull/130"
  },
  "metadata": {
    "error": true,
    "hypothesis_id": "H2",
    "experiment_id": "E1",
    "failure_stage": "ci-tests",
    "test_failures": [
      "agents/test_orchestrator.py::test_idempotent_directive_processing"
    ],
    "action_taken": "PR left open with requested changes; no merge.",
    "requested_followup": [
      "Fix failing test",
      "Add regression test to cover this scenario explicitly"
    ]
  },
  "notes": "H2/E1 automated agent PR failed tests; not merged.",
  "timestamp": "2025-11-16T01:30:00Z"
}
```

### 4. DIRECTIVE to CG from Other Agents

**Purpose:** Request CG to design or run an experiment

```json
{
  "schema": "v3",
  "type": "DIRECTIVE",
  "actor": "CC",
  "priority": "P1",
  "correlation_id": "cc-20251116-003",
  "idempotency_key": "cc-request-cg-design-h3",
  "target": ["CG"],
  "event": "coordination:design_experiment",
  "metadata": {
    "directive_kind": "DESIGN_EXPERIMENT",
    "hypothesis_id": "H3",
    "description": "Template library for DevApp monetization",
    "change_paths": [
      "DevApp/templates/",
      "aican/devapp/scaffolder.py"
    ],
    "target_surface": "DevApp"
  },
  "notes": "Request: Design H3 experiment for template library",
  "timestamp": "2025-11-16T02:00:00Z"
}
```

## Idempotency

### Key Generation

Idempotency keys are deterministic per logical action:

```
idempotency_key = "<actor>-<kind>-<short-hash-of-(correlation_id+summary)>"
```

**Examples:**
- `cg-directive-h1-e1-run`
- `cg-status-h1-e1-complete`
- `cg-error-h2-e1-failure`

### Duplicate Prevention

Before executing a DIRECTIVE:
1. Check if an earlier STATUS with same `idempotency_key` exists
2. If yes, skip to avoid duplicate work
3. If no, process and post STATUS with same key

## Coordination-Dispatch Integration

### Via gh CLI (Recommended)

```bash
gh api \
  repos/A-iCan/AiCan_2.0/dispatches \
  -X POST \
  -F event_type='coordination-dispatch' \
  -f client_payload='{
    "source": "CG",
    "correlation_id": "cg-20251116-001",
    "idempotency_key": "cg-h1-e1-devapp-scaffolder",
    "issue": 525,
    "pointers": [
      "https://github.com/A-iCan/AiCan_2.0/issues/525"
    ],
    "directive_kind": "RUN_EXPERIMENT",
    "hypothesis_id": "H1",
    "experiment_id": "E1",
    "branch": "feature/h1-e1-devapp-template-scaffolder"
  }'
```

### Via /api/cg-relay (Alternative)

```bash
curl -X POST "https://<YOUR_APP_DOMAIN>/api/cg-relay" \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "coordination-dispatch",
    "payload": {
      "source": "CG",
      "correlation_id": "cg-20251116-001",
      "idempotency_key": "cg-h1-e1-devapp-scaffolder",
      "issue": 525,
      "pointers": [
        "https://github.com/A-iCan/AiCan_2.0/issues/525"
      ],
      "directive_kind": "RUN_EXPERIMENT",
      "hypothesis_id": "H1",
      "experiment_id": "E1",
      "branch": "feature/h1-e1-devapp-template-scaffolder"
    }
  }'
```

## Priority Levels

| Priority | Use Case | Example |
|----------|----------|---------|
| **P0** | Existential / blocking | Payment flow broken, build failing |
| **P1** | Monetization / automation | New DevApp template, agent workflow |
| **P2** | Standard features | Refactors, improvements |
| **P3** | Nice-to-have | Docs, minor fixes |

## Usage Examples

### Python Code

```python
from aican.orchestrator.bus_client import get_bus_client_v3
from aican.orchestrator.bus_schema_v3 import Actor, Priority, MessageType

# Get CG bus client
bus = get_bus_client_v3(actor=Actor.CG)

# Post STATUS
await bus.post_status_v3(
    correlation_id="cg-20251116-001",
    priority=Priority.P1,
    status="complete",
    pointers={
        "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
        "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123"
    },
    notes="H1/E1 experiment completed successfully"
)

# Listen for DIRECTIVE messages
async for message in bus.listen_v3(target_filter="CG"):
    if message.type == MessageType.DIRECTIVE.value:
        print(f"Processing directive: {message.notes}")
```

### CLI

```bash
# Process pending bus directives
python3 -m aican.orchestrator.cg_orchestrator --process-bus

# Design new experiment
python3 -m aican.orchestrator.cg_orchestrator \
    --design-experiment H1 \
    --description "DevApp monetizable scaffolder" \
    --change-paths aican/devapp/scaffolder.py DevApp/templates/
```

## References

- **Bus Schema:** `aican/orchestrator/bus_schema_v3.py`
- **Bus Client:** `aican/orchestrator/bus_client.py`
- **CG Orchestrator:** `aican/orchestrator/cg_orchestrator.py`
- **Coordination Helpers:** `aican/orchestrator/coordination_dispatch.py`
<<<<<<< HEAD
- **Issue #216
=======
- **Issue #216:** https://github.com/A-iCan/AiCan_2.0/issues/525
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)

## Anti-Patterns

### ❌ Don't embed payloads

```json
{
  "pointers": {
    "data": {"large": "embedded", "payload": "here"}  // WRONG
  }
}
```

### ✅ Do use URLs

```json
{
  "pointers": {
    "data": "https://github.com/.../blob/main/data.json"  // CORRECT
  }
}
```

### ❌ Don't skip idempotency keys

```json
{
  "idempotency_key": null  // WRONG - always provide
}
```

### ✅ Do generate deterministic keys

```json
{
  "idempotency_key": "cg-h1-e1-run-abc123"  // CORRECT
}
```

---

**Last Updated:** 2025-11-16
**Version:** 1.0.0
