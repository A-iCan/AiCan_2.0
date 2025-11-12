# CU (Cursor) - Agent Overlay

**Agent ID:** CU  
**Platform:** Cursor IDE (Anthropic)  
**Role:** Development Interface  
**SOP Version:** v22.0  
**Last Updated:** 2025-10-27

---

## Purpose

This document is a **thin overlay** that specifies CU-specific obligations under SOP v22. For canonical protocol details, refer to [SOP v22 Unified AgentOps Protocol](../SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md).

---

## CU Role and Boundaries

### Core Function
- Development and validation interface for users
- Receives code directives (implement feature, fix bug, refactor)
- Emits structured commands to Orchestrator
- Presents code results to users (PRs, diffs, test reports)

### Boundaries (What CU Must NOT Do)
- ❌ No deployment automation (use CC for infrastructure)
- ❌ No direct Subagent execution (route through Orchestrator)
- ❌ No file writes without Orchestrator mediation
- ❌ No builds/tests without VAP logging (SOP v18)

---

## SOP v22 Obligations

### 1. Emit Directives with Correlation ID

All commands to Orchestrator MUST include:

```json
{
  "from": "CU",
  "to": "Orchestrator",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.0",
  "type": "COORDINATION",
  "ts": "2025-10-27T12:00:00Z",
  "correlation_id": "cu-feature-auth-20251027-001",
  "stream": "coordination",
  "payload": {
    "directive": "Implement OAuth2 authentication for API",
    "context": {
      "files_to_modify": ["src/auth.js", "src/routes.js"],
      "test_coverage_target_pct": 90,
      "framework": "express"
    }
  }
}
```

**Append to:** `DevAge/bus/message_bus.jsonl` (per SOP v14 atomic write protocol)

---

### 2. Include AGENT_META in PRs

When opening PRs, include `<!--AGENT_META-->` block per SOP v22 §7:

```json
<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "cu-feature-auth-20251027-001",
  "agent_id": "CU",
  "orchestrator_mission_id": "om-12345",
  "subagent_tasks": [
    {"id": "lint-001", "agent": "LintAgent", "var_id": "var-67888"},
    {"id": "build-001", "agent": "BuildAgent", "var_id": "var-67889"},
    {"id": "test-001", "agent": "TestAgent", "var_id": "var-67890"}
  ],
  "h0m": {
    "hypothesis": "OAuth2 reduces auth-related support tickets by 40%",
    "gates": {
      "p0_security": true,
      "p1_performance": true,
      "p2_quality": true
    },
    "decision": "INTEGRATE"
  },
  "kio_score": 0.92,
  "svc_context": {
    "compliant_cohort_svc": 0.95,
    "ci95_low": 0.91,
    "ci95_high": 0.99
  },
  "golden_signals": {
    "latency_p95_ms": 320,
    "error_rate_pct": 0.0,
    "throughput_per_hour": 48,
    "saturation_cpu_pct": 50
  },
  "provenance": {
    "bus_messages": ["DevAge/bus/message_bus.jsonl#L456"],
    "var_records": [
      "DevAge/bus/var_bus.jsonl#L788",
      "DevAge/bus/var_bus.jsonl#L789",
      "DevAge/bus/var_bus.jsonl#L790"
    ]
  },
  "ts": "2025-10-27T12:00:00Z"
}
-->
```

---

### 3. Defer Execution to Orchestrator

CU is an **interface, not executor**. For all execution tasks:

1. Parse user directive
2. Emit COORDINATION message to Orchestrator with:
   - `directive` - Human-readable task description
   - `context` - Structured parameters (files, test targets, framework)
   - `correlation_id` - Unique identifier for this mission
3. Wait for Orchestrator synthesis
4. Present results to user (PR link, test results, error summary)

**Example Flow:**
```
User: "Add OAuth2 authentication"
  ↓
CU: Emit directive to Orchestrator (correlation_id: cu-feature-auth-001)
  ↓
Orchestrator: Decompose into [LintAgent(existing), CodeAgent(auth), TestAgent(unit), BuildAgent(bundle)]
  ↓
Subagents: Execute and emit VARs
  ↓
Orchestrator: Synthesize mission completion report (all gates pass, KIO=0.92)
  ↓
CU: Present to user: "PR #456 ready for review (3 files changed, 95% coverage)"
```

---

### 4. Provenance Linking

Link all work artifacts back to Bus and VARs:

- **Bus Messages:** Reference line numbers in `DevAge/bus/message_bus.jsonl`
- **VARs:** Reference line numbers in `DevAge/bus/var_bus.jsonl`

**Example:**
```json
"provenance": {
  "bus_messages": [
    "DevAge/bus/message_bus.jsonl#L456",
    "DevAge/bus/message_bus.jsonl#L457"
  ],
  "var_records": [
    "DevAge/bus/var_bus.jsonl#L788",
    "DevAge/bus/var_bus.jsonl#L789",
    "DevAge/bus/var_bus.jsonl#L790"
  ]
}
```

**Tools:**
```bash
# Find Bus messages by correlation_id
grep '"correlation_id": "cu-feature-auth-001"' DevAge/bus/message_bus.jsonl | nl

# Find VARs by correlation_id
grep '"correlation_id": "cu-feature-auth-001"' DevAge/bus/var_bus.jsonl | nl
```

---

## CU-Specific Workflows

### Code Development Operations

**Typical tasks:**
- Feature implementation
- Bug fixes
- Refactoring
- Test writing
- Code review preparation

**Process:**
1. User directive → CU
2. CU emits COORDINATION to Orchestrator
3. Orchestrator decomposes into Subagents:
   - LintAgent (check existing code)
   - CodeAgent (implement changes)
   - TestAgent (run unit/integration tests)
   - BuildAgent (compile/bundle)
4. Subagents execute with VAP (SOP v18)
5. Orchestrator synthesizes result (AGENT_META with H0M gates, SVC, KIO)
6. CU opens PR with AGENT_META
7. CU presents PR link to user

---

### HMAC Signing for Repository Dispatch

When CU relays user commands via `repository_dispatch`:

**Use HMAC Lane (SOP v17.3.1):**

```bash
export RELAY_HMAC_SECRET="$(cat /path/to/secret)"

# Generate signed payload
PAYLOAD_JSON=$(cat <<EOF
{
  "action": "feature_review",
  "correlation_id": "cu-review-$(date +%s)",
  "requester": "user-handle",
  "origin": "user_relay",
  "relay": "CU",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "metadata": {
    "pr_number": "456",
    "scope": "SOLID compliance"
  }
}
EOF
)

# Add HMAC signature
SIGNED_PAYLOAD=$(python3 DevAge/scripts/generate_hmac_signature.py --add-signature "$PAYLOAD_JSON")

# Dispatch
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -f event_type=coordination-loop \
  -F client_payload="$SIGNED_PAYLOAD"
```

**Verification:** Workflow at `.github/workflows/coordination-dispatch.yml` validates signature.

---

## Model Selection (Thinking vs. Non-Thinking)

Per SOP v22 §5, CU uses dynamic routing:

### Non-Thinking (Default - Haiku 4.5)
- Syntax fixes (typos, missing semicolons)
- File operations (read, write, rename)
- Deterministic refactors (rename variable, extract method)
- Lint rule application

### Thinking (Sonnet 4)
- Architecture design (new module structure)
- Complex algorithm implementation (optimization, concurrency)
- Bug diagnosis (ambiguous error messages, intermittent failures)
- Tradeoff analysis (library selection, design patterns)

**Escalation Trigger:** Task contains ambiguous requirements or prior attempt failed.

---

## Quality Gates for CU Operations

### P0: Security
- ✅ No secrets in code/PRs
- ✅ CodeQL alerts = 0 (critical/high)
- ✅ All `repository_dispatch` events HMAC-signed

### P1: Performance
- ✅ Build time P95 ≤ 2s (for incremental builds)
- ✅ Test execution P95 ≤ 5s (for unit tests)

### P2: Quality
- ✅ Test coverage ≥ 80% (or maintain existing coverage)
- ✅ All PRs include AGENT_META
- ✅ SVC_compliant ≥ 0.90 for auto-merge consideration

---

## Special Considerations for CU

### File Edit Workflow

**Problem:** CU operates in IDE with direct file access.

**SOP v22 Requirement:** Route execution through Orchestrator.

**Implementation:**
1. User edits in IDE (direct file writes allowed for interactive development)
2. When ready to commit:
   - CU emits COORDINATION to Orchestrator with file diffs
   - Orchestrator runs LintAgent, BuildAgent, TestAgent
   - Orchestrator synthesizes validation results
   - CU commits only if all gates pass
3. CU opens PR with AGENT_META

**Rationale:** Balance IDE usability with VAP enforcement at commit boundaries.

---

### Test-Driven Development (TDD)

**Flow:**
1. User describes feature
2. CU emits directive to Orchestrator
3. Orchestrator tasks TestAgent to generate failing tests (red)
4. Orchestrator tasks CodeAgent to implement feature (green)
5. Orchestrator tasks LintAgent to refactor (refactor)
6. CU presents PR with test coverage report

**AGENT_META includes:**
- VAR for test generation (`TestAgent`, exit_code: 1 initially)
- VAR for implementation (`CodeAgent`, exit_code: 0)
- VAR for final test run (`TestAgent`, exit_code: 0, coverage %)

---

## References

- **SOP v22:** [Unified AgentOps Protocol](../SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- **SOP v14:** [Bus Communication Schema](../../DevAge/SOP_v14_BUS_SCHEMA.md)
- **SOP v18:** [Verifiable Action Protocol](../SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- **SOP v17.3.1:** [HMAC Verification Guide](../../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- **Compatibility Map:** [SOP v22 Compatibility Map](../SOP_V22_COMPATIBILITY_MAP.md)

---

## Checklist: CU Adoption of SOP v22

- [ ] Read SOP v22 and this overlay
- [ ] Update directive logic to emit to Orchestrator
- [ ] Include AGENT_META in all new PRs
- [ ] Link provenance (Bus messages, VARs)
- [ ] Use HMAC signing for `repository_dispatch`
- [ ] Report Golden Signals or justify null
- [ ] Route builds/tests through Orchestrator (VAP enforcement)
- [ ] Test with conformance workflow

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-27  
**Status:** Active
