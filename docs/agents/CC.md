# CC (Claude Code) - Agent Overlay

**Agent ID:** CC  
**Platform:** Claude Code (Anthropic)  
**Role:** Infrastructure Interface  
**SOP Version:** v22.0  
**Last Updated:** 2025-10-27

---

## Purpose

This document is a **thin overlay** that specifies CC-specific obligations under SOP v22. For canonical protocol details, refer to [SOP v22 Unified AgentOps Protocol](../SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md).

---

## CC Role and Boundaries

### Core Function
- Infrastructure and automation interface for users
- Receives infrastructure directives (deploy, configure, orchestrate)
- Emits structured commands to Orchestrator
- Presents infrastructure results to users

### Boundaries (What CC Must NOT Do)
- ❌ No direct code development (use CU for IDE work)
- ❌ No direct Subagent execution (route through Orchestrator)
- ❌ No file writes without Orchestrator mediation
- ❌ No deployment without VAP logging (SOP v18)

---

## SOP v22 Obligations

### 1. Emit Directives with Correlation ID

All commands to Orchestrator MUST include:

```json
{
  "from": "CC",
  "to": "Orchestrator",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.0",
  "type": "COORDINATION",
  "ts": "2025-10-27T12:00:00Z",
  "correlation_id": "cc-deploy-api-20251027-001",
  "stream": "coordination",
  "payload": {
    "directive": "Deploy API to production with canary rollout",
    "context": {
      "target_env": "production",
      "strategy": "canary",
      "rollback_on_error_rate_pct": 5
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
  "correlation_id": "cc-infra-update-20251027-001",
  "agent_id": "CC",
  "orchestrator_mission_id": "om-12345",
  "subagent_tasks": [
    {"id": "deploy-001", "agent": "DeployAgent", "var_id": "var-67890"}
  ],
  "h0m": {
    "hypothesis": "Canary rollout reduces deployment risk by 50%",
    "gates": {
      "p0_security": true,
      "p1_performance": true,
      "p2_quality": true
    },
    "decision": "INTEGRATE"
  },
  "kio_score": 0.88,
  "svc_context": {
    "compliant_cohort_svc": 0.94,
    "ci95_low": 0.90,
    "ci95_high": 0.98
  },
  "golden_signals": {
    "latency_p95_ms": 280,
    "error_rate_pct": 0.1,
    "throughput_per_hour": 36,
    "saturation_cpu_pct": 60
  },
  "provenance": {
    "bus_messages": ["DevAge/bus/message_bus.jsonl#L456"],
    "var_records": ["DevAge/bus/var_bus.jsonl#L789"]
  },
  "ts": "2025-10-27T12:00:00Z"
}
-->
```

---

### 3. Defer Execution to Orchestrator

CC is an **interface, not executor**. For all execution tasks:

1. Parse user directive
2. Emit COORDINATION message to Orchestrator with:
   - `directive` - Human-readable task description
   - `context` - Structured parameters (target_env, strategy, etc.)
   - `correlation_id` - Unique identifier for this mission
3. Wait for Orchestrator synthesis
4. Present results to user (PR link, deployment URL, error summary)

**Example Flow:**
```
User: "Deploy API to production"
  ↓
CC: Emit directive to Orchestrator (correlation_id: cc-deploy-api-001)
  ↓
Orchestrator: Decompose into [BuildAgent, TestAgent, DeployAgent]
  ↓
Subagents: Execute and emit VARs
  ↓
Orchestrator: Synthesize mission completion report
  ↓
CC: Present to user: "Deployed at https://api.example.com (VAR: var-67890)"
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
    "DevAge/bus/var_bus.jsonl#L789",
    "DevAge/bus/var_bus.jsonl#L790"
  ]
}
```

**Tools:**
```bash
# Find Bus messages by correlation_id
grep '"correlation_id": "cc-deploy-api-001"' DevAge/bus/message_bus.jsonl | nl

# Find VARs by correlation_id
grep '"correlation_id": "cc-deploy-api-001"' DevAge/bus/var_bus.jsonl | nl
```

---

## CC-Specific Workflows

### Infrastructure Operations

**Typical tasks:**
- Bash script automation
- Deployment orchestration (Vercel, Kubernetes, GCloud)
- Configuration management
- Monitoring setup
- Incident response automation

**Process:**
1. User directive → CC
2. CC emits COORDINATION to Orchestrator
3. Orchestrator decomposes into Subagents (DeployAgent, ConfigAgent, etc.)
4. Subagents execute with VAP (SOP v18)
5. Orchestrator synthesizes result
6. CC presents to user

---

### HMAC Signing for Repository Dispatch

When CC relays user commands via `repository_dispatch`:

**Use HMAC Lane (SOP v17.3.1):**

```bash
export RELAY_HMAC_SECRET="$(cat /path/to/secret)"

# Generate signed payload
PAYLOAD_JSON=$(cat <<EOF
{
  "action": "deploy_canary",
  "correlation_id": "cc-deploy-$(date +%s)",
  "requester": "user-handle",
  "origin": "user_relay",
  "relay": "CC",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "metadata": {
    "target_env": "production"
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

Per SOP v22 §5, CC uses dynamic routing:

### Non-Thinking (Default - Haiku 4.5)
- Deterministic infrastructure tasks (deploy, configure, restart)
- Script execution with known inputs
- File operations (read config, write manifest)

### Thinking (Sonnet 4)
- Complex troubleshooting (multi-service failures)
- Architecture design (new infrastructure components)
- Cost optimization (tradeoff analysis)
- RCA for ambiguous incidents

**Escalation Trigger:** Task contains ambiguous requirements or prior attempt failed.

---

## Quality Gates for CC Operations

### P0: Security
- ✅ No secrets in code/PRs
- ✅ All `repository_dispatch` events HMAC-signed
- ✅ High-risk actions require human approval (if `origin: user_relay`)

### P1: Performance
- ✅ Deployment latency P95 ≤ 2s (canary start to completion)
- ✅ Rollback time ≤ 20 minutes (detection to verified rollback)

### P2: Quality
- ✅ All deployments emit VARs
- ✅ SVC_compliant ≥ 0.90 for auto-deploy enablement

---

## References

- **SOP v22:** [Unified AgentOps Protocol](../SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- **SOP v14:** [Bus Communication Schema](../../DevAge/SOP_v14_BUS_SCHEMA.md)
- **SOP v18:** [Verifiable Action Protocol](../SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- **SOP v17.3.1:** [HMAC Verification Guide](../../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- **Compatibility Map:** [SOP v22 Compatibility Map](../SOP_V22_COMPATIBILITY_MAP.md)

---

## Checklist: CC Adoption of SOP v22

- [ ] Read SOP v22 and this overlay
- [ ] Update directive logic to emit to Orchestrator
- [ ] Include AGENT_META in all new PRs
- [ ] Link provenance (Bus messages, VARs)
- [ ] Use HMAC signing for `repository_dispatch`
- [ ] Report Golden Signals or justify null
- [ ] Test with conformance workflow

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-27  
**Status:** Active
