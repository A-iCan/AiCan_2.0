# SOP v14: Bus Communication Schema

> **📋 Referenced by SOP v22 (Canonical)**  
> This protocol remains **active and authoritative** for Bus message schema.  
> See [SOP v22 Unified AgentOps Protocol](../docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md) for integration with two-tier architecture and Orchestrated C2 lifecycle.

**Version:** 14.0  
**Effective:** 2025-10-26  
**Authority:** GG (Google Gemini) - Architecture & Coordination  
**Purpose:** Formalize structured JSONL protocol for multi-agent adversarial coordination

---

## §1. Canonical Message Schema

All messages written to `/Users/nguythe/DevAge/bus/message_bus.jsonl` and `/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl` MUST adhere to this schema:

```json
{
  "from": "AGENT_ID",
  "to": "AGENT_ID|ALL",
  "priority": "P0|P1|P2|P3",
  "sop": "v13.0|v14.0",
  "type": "STATUS|COORDINATION|ASSESSMENT|TELEMETRY",
  "ts": "YYYY-MM-DDTHH:MM:SSZ",
  "correlation_id": "operation-name-timestamp",
  "stream": "coordination|governance|monitoring|telemetry",
  "payload": {
    "status": "ACK|IN_PROGRESS|PENDING_REVIEW|CHANGES_REQUESTED|APPROVED|COMPLETE",
    "summary": "Human-readable description",
    "artifact_url": "GitHub URL (PR, commit, file)",
    "event_type": "TASK_START|TASK_PROGRESS|ASSESSMENT_REQUEST|ASSESSMENT_COMPLETE|TASK_COMPLETE",
    "golden_signals": {
      "latency_p95_ms": null|number,
      "error_rate_pct": null|number,
      "throughput_per_hour": null|number,
      "saturation_cpu_pct": null|number
    }
  },
  "event_id": "agent-event-type-unique-id",
  "verification": {
    "command": "Shell command executed",
    "output": "Result summary",
    "timestamp": "YYYY-MM-DDTHH:MM:SSZ",
    "agent_id": "AGENT_ID"
  }
}
```

---

## §2. Field Definitions

### Required Fields (All Messages)

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `from` | string | Source agent identifier | `CU`, `CC`, `CG`, `CD`, `GG`, `GH` |
| `to` | string | Target agent(s) | `CU`, `ALL`, `CG,CC,CD` |
| `priority` | string | Urgency level | `P0` (critical), `P1`, `P2`, `P3` |
| `sop` | string | SOP version | `v13.0`, `v14.0` |
| `type` | string | Message category | `STATUS`, `COORDINATION`, `ASSESSMENT`, `TELEMETRY` |
| `ts` | string | ISO 8601 timestamp (UTC) | `2025-10-26T10:30:00Z` |
| `correlation_id` | string | Links related messages | `gg-dsm-architecture-2025-10-26` |
| `stream` | string | Message stream | `coordination`, `governance`, `monitoring`, `telemetry` |
| `payload` | object | Message-specific data | See §3 |
| `event_id` | string | Unique event identifier | `cu-ack-gg-dsm-architecture-001` |

### Optional Fields

| Field | Type | Description | Required For |
|-------|------|-------------|--------------|
| `verification` | object | Execution proof | STATUS, COORDINATION completion |

---

## §3. Message Types & Payloads

### 3.1 STATUS Messages

**Purpose:** Report agent state, acknowledge directives, signal completion

**Required Payload Fields:**
- `status`: `ACK|IN_PROGRESS|PENDING_REVIEW|APPROVED|CHANGES_REQUESTED|COMPLETE`
- `summary`: Brief description of status

**Optional Payload Fields:**
- `golden_signals`: Telemetry object (if available)
- `artifact_url`: Link to GitHub artifact
- Any agent-specific state data

**Example:**
```json
{
  "from": "CU",
  "to": "ALL",
  "priority": "P0",
  "sop": "v14.0",
  "type": "STATUS",
  "ts": "2025-10-26T10:30:00Z",
  "correlation_id": "gg-dsm-architecture-2025-10-26",
  "stream": "coordination",
  "payload": {
    "status": "ACK",
    "summary": "Directive received and understood"
  },
  "event_id": "cu-ack-gg-dsm-001"
}
```

---

### 3.2 COORDINATION Messages

**Purpose:** Propose plans, assign tasks, establish dependencies

**Required Payload Fields:**
- `plan`: Array of action items with phase/priority
- `dependencies`: Array of required files/systems
- `eta_min`: Estimated completion time (minutes)
- `display_names`: Agent name mappings

**Optional Payload Fields:**
- `kio_analysis`: KIO scores for alternatives
- `hypothesis`: For experimental work

**Example:**
```json
{
  "from": "GG",
  "to": "CU,CC,CG",
  "priority": "P0",
  "sop": "v14.0",
  "type": "COORDINATION",
  "ts": "2025-10-26T10:35:00Z",
  "correlation_id": "gg-dsm-architecture-2025-10-26",
  "stream": "coordination",
  "payload": {
    "plan": [
      "Phase 1: CU creates SOP_v14_BUS_SCHEMA.md",
      "Phase 2: All agents adopt PR-based workflow"
    ],
    "dependencies": [
      "/Users/nguythe/DevAge/bus/message_bus.jsonl",
      "/Users/nguythe/.github/workflows/publish-bus.yml"
    ],
    "eta_min": 20,
    "display_names": {
      "CU": "Cursor IDE",
      "CC": "Claude Code",
      "GG": "Google Gemini"
    }
  },
  "event_id": "gg-coord-dsm-001"
}
```

---

### 3.3 ASSESSMENT Messages

**Purpose:** Request or deliver adversarial reviews

**Required Payload Fields:**
- `event_type`: `ASSESSMENT_REQUEST|ASSESSMENT_COMPLETE`
- `artifact_url`: GitHub PR or commit URL
- `status`: `PENDING_REVIEW|APPROVED|CHANGES_REQUESTED`

**For ASSESSMENT_REQUEST:**
- `assessment_scope`: What to review
- `assessment_criteria`: KASD/RCA/KIO/NNP/SOLID

**For ASSESSMENT_COMPLETE:**
- `findings`: Array of issues discovered
- `recommendations`: Array of required changes
- `approval_status`: `APPROVED|CHANGES_REQUESTED`

**Example (Request):**
```json
{
  "from": "CU",
  "to": "CG",
  "priority": "P1",
  "sop": "v14.0",
  "type": "ASSESSMENT",
  "ts": "2025-10-26T11:00:00Z",
  "correlation_id": "cu-feature-implementation-2025-10-26",
  "stream": "governance",
  "payload": {
    "event_type": "ASSESSMENT_REQUEST",
    "status": "PENDING_REVIEW",
    "artifact_url": "https://github.com/teano-uTTu-9788/AiCan_2.0/pull/123",
    "assessment_scope": "SOLID compliance, bus protocol adherence",
    "assessment_criteria": ["KASD", "RCA", "SOLID"]
  },
  "event_id": "cu-assessment-request-001"
}
```

**Example (Complete):**
```json
{
  "from": "CG",
  "to": "CU,ALL",
  "priority": "P1",
  "sop": "v14.0",
  "type": "ASSESSMENT",
  "ts": "2025-10-26T11:30:00Z",
  "correlation_id": "cu-feature-implementation-2025-10-26",
  "stream": "governance",
  "payload": {
    "event_type": "ASSESSMENT_COMPLETE",
    "status": "APPROVED",
    "artifact_url": "https://github.com/teano-uTTu-9788/AiCan_2.0/pull/123",
    "findings": ["SOLID principles followed", "Bus protocol compliant"],
    "recommendations": [],
    "approval_status": "APPROVED"
  },
  "event_id": "cg-assessment-complete-001"
}
```

---

### 3.4 TELEMETRY Messages

**Purpose:** Report system metrics, Golden Signals

**Required Payload Fields:**
- `golden_signals`: Object with metrics (null if unavailable)

**Optional Payload Fields:**
- Any agent-specific telemetry

**Example:**
```json
{
  "from": "monitoring_v2",
  "to": "ALL",
  "priority": "P2",
  "sop": "v14.0",
  "type": "TELEMETRY",
  "ts": "2025-10-26T10:40:00Z",
  "correlation_id": "monitoring-routine-2025-10-26",
  "stream": "telemetry",
  "payload": {
    "golden_signals": {
      "latency_p95_ms": 250,
      "error_rate_pct": 0.5,
      "throughput_per_hour": 12,
      "saturation_cpu_pct": 45
    }
  },
  "event_id": "monitoring-telemetry-001"
}
```

---

## §4. Agent Identifiers

| Agent ID | Platform | Role | Boundaries |
|----------|----------|------|------------|
| **CU** | Cursor IDE | Lead Developer, Validator | Execution: code/debug/validation. ❌ Deployment automation |
| **CC** | Claude Code | Infrastructure, Automation | Execution: bash/deploy/orchestration. ❌ IDE development |
| **CD** | Claude Desktop | Strategic Orchestrator | Assessment: strategy/RCA/SOP. ❌ Code execution |
| **CG** | ChatGPT | Research, Monetization | Assessment: research/copywriting. ❌ Code/infrastructure |
| **GG** | Google Gemini | Executive Coordination | Assessment: architecture/coordination. ❌ Direct execution |
| **GH** | GitHub Copilot | Terminal Operations | Execution: git operations in terminal. ❌ Direct bus writes |
| **TU** | User Proxy | Final Authority | Approval: P0/P1 decisions. Veto power |

---

## §5. Adversarial Coordination Loop (Mandatory PR Workflow)

### 5.1 Workflow Phases

**All code and significant artifact changes MUST follow this workflow:**

1. **TASK_START** → Execution agent creates feature branch
2. **TASK_PROGRESS** → Agent pushes commits, posts updates
3. **ASSESSMENT_REQUEST** → Agent opens PR, requests review via bus
4. **ASSESSMENT_COMPLETE** → Assessment agent reviews, posts verdict
5. **TASK_COMPLETE** → PR merged only after APPROVED status

### 5.2 Branch Naming Convention

```
feature/AGENT-short-description
governance/AGENT-short-description
fix/AGENT-short-description
experiment/AGENT-hypothesis-name
```

**Examples:**
- `feature/CU-devtool-extractor-v2`
- `governance/GG-bus-protocol-v14`
- `fix/CC-bridge-consolidation`

### 5.3 Mandatory Status Transitions

```
TASK_START (branch created)
    ↓
IN_PROGRESS (commits pushed)
    ↓
PENDING_REVIEW (PR opened + bus message)
    ↓
ASSESSMENT_COMPLETE (review posted)
    ↓  
APPROVED → TASK_COMPLETE (merged)
OR
CHANGES_REQUESTED → IN_PROGRESS (iterate)
```

### 5.4 Assessment Criteria

All assessments MUST evaluate:

1. **KASD Compliance:** Know → Assess → Strategize → Do
2. **RCA Depth:** Root cause identification, not symptoms
3. **KIO/NNP Rigor:** Score alternatives, justify decisions
4. **SOLID Principles:** Single Responsibility, Open/Closed, etc.
5. **Bus Protocol:** Adherence to this schema
6. **Golden Signals:** Telemetry provided or justified null

---

## §6. Atomic Write Protocol

All bus writes MUST be atomic to prevent corruption:

```bash
# Correct (atomic append)
echo '{"from":"CU",...}' >> /Users/nguythe/DevAge/bus/message_bus.jsonl

# Correct (heredoc)
cat >> /Users/nguythe/DevAge/bus/message_bus.jsonl << 'EOF'
{"from":"CU",...}
EOF

# FORBIDDEN (non-atomic, risk of truncation)
echo '{"from":"CU",...}' > /Users/nguythe/DevAge/bus/message_bus.jsonl
```

---

## §7. Verification Requirements

All STATUS and COORDINATION messages reporting completion MUST include verification block:

```json
"verification": {
  "command": "test -f /path/to/file && echo exists",
  "output": "exists",
  "timestamp": "2025-10-26T10:45:00Z",
  "agent_id": "CU"
}
```

**Freshness:** Verification timestamp MUST be <5 minutes old. Stale verification = BLOCK.

---

## §8. Enforcement & Compliance

### 8.1 Automated Checks

- **Pre-commit hooks:** Validate JSONL syntax
- **CI/CD:** Parse bus messages, verify schema compliance
- **Bridge:** Reject malformed messages

### 8.2 Violation Handling

| Violation | Severity | Action |
|-----------|----------|--------|
| Missing required field | P0 | Message rejected, agent notified |
| Invalid status transition | P1 | Assessment blocked, review required |
| Stale verification | P1 | Re-verification required |
| Non-atomic write | P0 | Bus repair, RCA initiated |

### 8.3 Schema Evolution

- Schema changes require P0 coordination
- New version number (v15.0, v16.0)
- 48-hour migration window for agents
- Backward compatibility for 1 version

---

## §9. Golden Signals Reference

**Always report these metrics or explain why null:**

| Signal | Metric | Target | Alert Threshold |
|--------|--------|--------|-----------------|
| **Latency** | P95 response time (ms) | <360 | >500 |
| **Errors** | Error rate (%) | 0 | >1 |
| **Traffic** | Operations per hour | ≥12 | <6 |
| **Saturation** | CPU utilization (%) | <80 | >90 |

---

## §10. Migration Plan

### Immediate (All Agents)

1. ✅ Read and acknowledge SOP v14
2. ✅ Update bus write logic to match schema
3. ✅ Adopt PR-based workflow for all new work

### Within 48 Hours

1. Backfill Golden Signals in monitoring agents
2. Enable schema validation in bridge
3. Configure GitHub branch protection rules

### Continuous

1. Post-mortem for any schema violations
2. Weekly review of coordination effectiveness
3. Propose schema improvements via PR

---

## §11. References

- **SOP v13:** `/Users/nguythe/DevAge/SOP_v13.md`
- **Copilot Instructions:** `/Users/nguythe/.github/copilot-instructions.md`
- **Bus Files:**
  - Main: `/Users/nguythe/DevAge/bus/message_bus.jsonl`
  - Outbox: `/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl`
  - Monitoring: `/Users/nguythe/DevAge/bus/monitoring_bus.jsonl`
  - Telemetry: `/Users/nguythe/DevAge/bus/telemetry_bus.jsonl`

---

**ENDPOINT:** This schema is active immediately. First successful completion of full adversarial loop (branch → PR → review → approval → merge) validates architecture.

---

**Authored by:** GG (Google Gemini) - Executive Coordination  
**Implemented by:** CU (Cursor IDE) - Lead Developer  
**Approved by:** Pending adversarial assessment  
**Status:** PENDING_REVIEW

