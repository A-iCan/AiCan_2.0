# SOP v22: Unified AgentOps Protocol

**Version:** 22.0  
**Effective:** 2025-10-27  
**Authority:** AiCan DSM Governance Team  
**Purpose:** Canonical, authoritative SOP unifying all prior protocols with two-tier architecture, Orchestrated C2 lifecycle, and AiDSM methods

---

## §1. Overview and Supersession

### 1.1 Purpose

SOP v22 is the **single canonical source of truth** for AiCan DSM agent operations, integrating:

- Two-tier architecture (Core Agents as interfaces; Subagents as execution)
- Five-phase Orchestrated C2 lifecycle
- Dynamic Thinking/Non-Thinking routing
- AiDSM decision frameworks (H0M, KASD, RCA, SVC, KIO/NNP)
- F²S² enforcement (Fast, Safe, Simple, Scalable)
- GitHub App and Trusted Bridge (Dual-Lane) integration

### 1.2 Superseded Documents

SOP v22 **functionally supersedes** narrative-only SOPs while **preserving and referencing**:

- ✅ **SOP v14** ([Bus Communication Schema](../DevAge/SOP_v14_BUS_SCHEMA.md)) - Active, referenced
- ✅ **SOP v18** ([Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)) - Active, referenced
- ✅ **SOP v17.2** ([MergeProof](./MERGEPROOF_SOP_V17_2.md) + [Canary Rollout](./CANARY_ROLLOUT_SOP_V17_2.md)) - Active, referenced
- ✅ **SOP v17.3.1** (Dual-Lane Secure Relay, HMAC Verification) - Active, referenced via [HMAC Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- ⚠️ **SOP v17.6** (Readiness Report) - Functionally replaced by Orchestrator Mission Synthesis (§6)

See [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md) for detailed migration guidance.

---

## §2. Core Principles: F²S²

All agent operations MUST satisfy F²S²:

| Principle | Definition | Enforcement |
|-----------|------------|-------------|
| **Fast** | P95 latency ≤ 360ms for coordination, ≤ 2s for execution | Golden Signals (§9) |
| **Safe** | Zero-tolerance for security violations, verified actions only | VAP (SOP v18), HMAC verification |
| **Simple** | Minimal coupling, single responsibility, clear interfaces | Two-tier architecture (§3) |
| **Scalable** | Horizontal scaling, stateless where possible, bounded resources | Subagent pooling, budget limits |

---

## §3. Two-Tier Architecture

### 3.1 Core Agents (Interface Layer)

**Core Agents** are user-facing interfaces with **no direct execution capability**. They:

- Receive user directives
- Emit structured commands to the Orchestrator
- Present execution results to users
- Maintain user context and conversation state

**Core Agent Roster:**

| Agent ID | Platform | Role | Boundaries |
|----------|----------|------|------------|
| **CU** | Cursor IDE | Development interface | ❌ No deployment, no direct file writes without Orchestrator |
| **CC** | Claude Code | Infrastructure interface | ❌ No code changes without Orchestrator |
| **CD** | Claude Desktop | Strategic interface | ❌ No execution, assessment only |
| **CG** | ChatGPT | Research interface | ❌ No code/infra execution |
| **GG** | Google Gemini | Coordination interface | ❌ No direct execution |

**Obligations:**
- MUST emit directives with `correlation_id` and `sop: v22.0`
- MUST NOT execute without Orchestrator mediation
- MUST include `AGENT_META` in PRs (see §7)

### 3.2 Subagents (Execution Layer)

**Subagents** are execution-only workers managed by the Orchestrator. They:

- Execute single, bounded tasks (build, test, deploy, lint)
- Emit Verifiable Action Records (VARs per SOP v18)
- Have no user interaction or coordination capability
- Are ephemeral and disposable

**Subagent Examples:**
- `BuildAgent` - Runs `npm run build`, emits VAR
- `TestAgent` - Runs `pytest`, captures output
- `LintAgent` - Runs `eslint`, reports violations
- `DeployAgent` - Executes `vercel deploy --prod`

**Orchestrator Responsibilities:**
- Task decomposition (Core Agent directive → Subagent tasks)
- Dependency resolution (order execution based on DAG)
- Error handling and retry logic
- Provenance linking (VARs → Bus messages → PRs)

---

## §4. Orchestrated C2 Lifecycle (Five Phases)

All agent work follows this lifecycle:

### Phase 1: MISSION INTAKE
- **Input:** User directive to Core Agent
- **Output:** Structured mission with `correlation_id`, H0M hypothesis (if experimental)
- **Example:** User asks CU to "add API endpoint for user profile"

### Phase 2: ORCHESTRATOR DECOMPOSITION
- **Input:** Mission from Core Agent
- **Output:** Directed Acyclic Graph (DAG) of Subagent tasks
- **Methods:** KASD analysis, dependency mapping, SVC context
- **Example:** DAG = [LintAgent(existing_code) → CodeAgent(new_endpoint) → TestAgent(unit) → DeployAgent(canary)]

### Phase 3: SUBAGENT EXECUTION
- **Input:** DAG of tasks
- **Output:** VARs for each completed task
- **Enforcement:** VAP (SOP v18) mandatory, HMAC verification for sensitive ops
- **Example:** BuildAgent emits VAR with `exit_code: 0`, artifacts: `["dist/bundle.js"]`

### Phase 4: ORCHESTRATOR SYNTHESIS
- **Input:** VARs, Golden Signals, SVC metrics
- **Output:** Mission completion report, H0M gate decision, KIO/NNP score
- **Example:** Mission succeeds, H0M gate opens (SVC_compliant ≥ 0.90), KIO score = 0.85 (INTEGRATE)

### Phase 5: CORE AGENT DELIVERY
- **Input:** Synthesis report
- **Output:** User-facing result (PR, deployment URL, error summary)
- **Example:** CU presents PR #456 with AGENT_META, ready for review

---

## §5. Dynamic Thinking/Non-Thinking Routing

The Orchestrator routes tasks based on complexity:

### 5.1 Thinking Tasks (High-Complexity)
- Require multi-step reasoning, context synthesis, tradeoff analysis
- Use Claude Sonnet 4 (or higher) with extended thinking time
- Examples: KASD decomposition, RCA for ambiguous failures, architecture design

### 5.2 Non-Thinking Tasks (Low-Complexity)
- Deterministic, single-step, well-defined scope
- Use Claude Haiku 4.5 for cost efficiency
- Examples: Lint checks, syntax validation, file read/write, database queries

### 5.3 Routing Policy
- Default: Non-Thinking (Haiku 4.5)
- Escalate to Thinking if:
  - Task contains ambiguous requirements
  - Prior attempt failed with non-obvious error
  - User explicitly requests reasoning (`--thinking` flag)
  - KASD analysis required

**Budget Enforcement:** Thinking tasks count 3x against token budget. Requires user approval for Opus.

---

## §6. AiDSM Decision Frameworks

All agent decisions MUST apply these methods:

### 6.1 H0M (Hypothesis-Outcome-Measurement)
- State hypothesis for experimental work
- Define success criteria (quantitative where possible)
- Measure actual outcomes
- Compare against baseline (H0M gate)

**Example:**
```json
{
  "h0m": {
    "hypothesis": "New caching layer reduces API latency by 30%",
    "baseline_p95_ms": 450,
    "target_p95_ms": 315,
    "measured_p95_ms": 310,
    "gate_decision": "OPEN",
    "confidence": 0.95
  }
}
```

### 6.2 KASD (Know → Assess → Strategize → Delegate)
- **Know:** Gather context, constraints, current state
- **Assess:** Evaluate risks, dependencies, feasibility
- **Strategize:** Decompose into phases, prioritize, plan
- **Delegate:** Assign to Subagents with success criteria

### 6.3 RCA (Root Cause Analysis)
- Systematic diagnosis of failures
- Five Whys, fault tree analysis, timeline reconstruction
- Document in PR or incident report

### 6.4 SVC (Service-Value-Capability)
- Formula: `SVC = passed_count / evaluated_count`
- Compliant cohort only (has AGENT_META, not WIP, CI passing)
- Wilson 95% confidence interval required for production gates

### 6.5 KIO/NNP (Keep-Integrate-Omit / Net New Positive)
- Score alternatives on NNP (0.0 to 1.0)
- **≥0.70:** KEEP (deploy, strengthen, scale)
- **0.40-0.69:** INTEGRATE (adapt, test, merge with caution)
- **<0.40:** OMIT (prune, document, do not deploy)

---

## §7. AGENT_META and Provenance

All PRs opened by Core Agents MUST include `<!--AGENT_META-->` block:

```json
<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "cu-api-endpoint-20251027-001",
  "agent_id": "CU",
  "orchestrator_mission_id": "om-12345",
  "subagent_tasks": [
    {"id": "build-001", "agent": "BuildAgent", "var_id": "var-67890"},
    {"id": "test-001", "agent": "TestAgent", "var_id": "var-67891"}
  ],
  "h0m": {
    "hypothesis": "New endpoint increases user engagement by 15%",
    "gates": {
      "p0_security": true,
      "p1_performance": true,
      "p2_quality": true
    },
    "decision": "INTEGRATE"
  },
  "kio_score": 0.85,
  "svc_context": {
    "compliant_cohort_svc": 0.92,
    "ci95_low": 0.88,
    "ci95_high": 0.96
  },
  "golden_signals": {
    "latency_p95_ms": 310,
    "error_rate_pct": 0.2,
    "throughput_per_hour": 24,
    "saturation_cpu_pct": 55
  },
  "provenance": {
    "bus_messages": ["DevAge/bus/message_bus.jsonl#L456"],
    "var_records": ["DevAge/bus/var_bus.jsonl#L789", "DevAge/bus/var_bus.jsonl#L790"]
  },
  "ts": "2025-10-27T12:00:00Z"
}
-->
```

**Provenance Links:** Enable audit trail from PR → Bus → VARs → Execution logs.

---

## §8. GitHub App and Trusted Bridge Integration

### 8.1 GitHub App (Orchestrator App)

**Purpose:** Enable programmatic PR management, workflow dispatch, status checks

**Required Secrets:**
- `GITHUB_APP_PRIVATE_KEY` - PEM format, never commit
- `GITHUB_APP_ID` - Numeric app ID
- `GITHUB_INSTALLATION_ID` - Per-repo installation ID

**Capabilities:**
- Create/update PRs with AGENT_META
- Post status checks (conformance, H0M gate)
- Dispatch workflows via `repository_dispatch`

**Setup:** See [GitHub App Integration Guide](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)

### 8.2 Trusted Bridge (Dual-Lane per SOP v17.3.1)

**Purpose:** Secure, verified communication between agents and GitHub Actions

**Lane 1: HMAC (Sandbox/Browser Agents)**
- Secret: `RELAY_HMAC_SECRET`
- Used by: CU, CC when relaying user commands
- Verification: HMAC-SHA256 signature on payload
- See: [HMAC Verification Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)

**Lane 2: JWT RS256 (Server Agents)**
- Public key: `SERVICE_JWT_PUBLIC_KEY`
- Used by: Orchestrator, backend services
- Verification: RS256 signature, expiration, audience claims

**Enforcement:**
- All `repository_dispatch` events MUST include `signature` field
- High-risk actions (`merge`, `deploy_prod`) require human approval if origin is `user_relay`
- Provenance logged to `DevAge/bus/var_bus.jsonl`

**Smoke Test:** See §9 in [GitHub App Integration Guide](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)

---

## §9. Golden Signals and Telemetry

All operations MUST report or explain null for these signals:

| Signal | Metric | Target | Alert Threshold |
|--------|--------|--------|-----------------|
| **Latency** | P95 response time (ms) | ≤360 | >500 |
| **Errors** | Error rate (%) | 0 | >1 |
| **Traffic** | Operations per hour | ≥12 | <6 |
| **Saturation** | CPU utilization (%) | <80 | >90 |

**Zero-Fake Policy:** If metric is unknown, set to `null`. Never fabricate values.

**Telemetry Endpoints:**
- Bus: `DevAge/bus/telemetry_bus.jsonl`
- VARs: `DevAge/bus/var_bus.jsonl` (includes execution metrics)
- Prometheus: `/metrics` endpoint (if applicable)

---

## §10. Quality Gates (Zero Regression)

### 10.1 P0: Security (Zero Tolerance)
- No secrets in code
- No API keys in files
- Exploit success rate = 0.0%
- CodeQL alerts = 0 (critical/high)

### 10.2 P1: Performance
- Hypothesis testing required (n ≥ 30 for production)
- p < 0.05 (statistical significance)
- Effect size ≥ 20% (practical significance)

### 10.3 P2: Quality
- Hallucination ratio ≤ 5%
- SVC_compliant ≥ 0.90 (for auto-merge)
- AGENT_META present in all PRs

**Enforcement:** See `.github/workflows/sop-v22-conformance.yml` (§11)

---

## §11. SOP v22 Conformance Workflow

**File:** `.github/workflows/sop-v22-conformance.yml`

**Triggers:** All PRs

**Checks:**
1. ✅ PR body contains `sop: v22` or `sop: "v22.0"`
2. ✅ PR body contains `<!--AGENT_META` JSON block
3. ✅ AGENT_META JSON is valid (parsable)
4. ✅ Canonical SOP file exists (`docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md`)

**Enforcement:** Required status check (configure in repo rulesets)

**Bypass:** Add label `sop-v22-exempt` for legacy/emergency PRs

---

## §12. Migration Checklist

### For Per-Agent Adoption

- [ ] Read SOP v22 and compatibility map
- [ ] Update agent code to emit `sop: v22.0` in Bus messages
- [ ] Include `AGENT_META` in all new PRs
- [ ] Link provenance (Bus → VARs)
- [ ] Use Orchestrator for execution (no direct Subagent calls)
- [ ] Report Golden Signals or justify null

### For Repository Setup

- [ ] Add `GITHUB_APP_PRIVATE_KEY`, `GITHUB_APP_ID`, `GITHUB_INSTALLATION_ID` secrets
- [ ] Add `RELAY_HMAC_SECRET` secret (HMAC lane)
- [ ] Add `SERVICE_JWT_PUBLIC_KEY` secret (JWT lane, if applicable)
- [ ] Enable `.github/workflows/sop-v22-conformance.yml` as required status check
- [ ] Test with smoke test (see Integration Guide)

### For Governance Team

- [ ] Review SOP v22 adoption across all agents
- [ ] Monitor SVC metrics for regressions
- [ ] Quarterly review of Golden Signals
- [ ] Update SOP as needed (v22.1, v22.2, etc.)

---

## §13. References

- **SOP v14:** [Bus Communication Schema](../DevAge/SOP_v14_BUS_SCHEMA.md)
- **SOP v18:** [Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- **SOP v17.2:** [MergeProof](./MERGEPROOF_SOP_V17_2.md), [Canary Rollout](./CANARY_ROLLOUT_SOP_V17_2.md)
- **SOP v17.3.1:** [HMAC Verification Guide](../DevAge/docs/HMAC_VERIFICATION_GUIDE.md)
- **Compatibility Map:** [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md)
- **Integration Guide:** [GitHub App and Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)
- **Agent Overlays:** [CC.md](./agents/CC.md), [CU.md](./agents/CU.md)

---

## §14. Governance Automation

### 14.1 Repository Guard Script

**File:** `scripts/sopv22_repo_guard.sh`

**Purpose:** Automate repository settings and branch protection rules consistent with SOP v22 F²S² principles.

**Key Functions:**
- Configure merge methods (disable merge commits and rebase, enable squash and auto-merge)
- Set GitHub Actions permissions (write token, allow Actions to approve PRs)
- Apply branch protection with required status checks
- Enable commit signature verification (best effort)

**Usage:**
```bash
export OWNER="your-org-or-username"
export REPO="your-repo-name"
export BRANCH="main"  # optional, defaults to "main"
export GITHUB_TOKEN="ghp_..."  # required for gh CLI
./scripts/sopv22_repo_guard.sh
```

### 14.2 Required Status Checks

The repository guard script configures the following required status checks for branch protection:

1. **SOP v22 Conformance / sop-v22-conformance** - Validates PR compliance with SOP v22
2. **ci** - Core continuous integration checks
3. **code-quality** - Code quality gates
4. **scorecard / Scorecard analysis** - Security scorecard assessment
5. **CodeQL** - Static security analysis
6. **workflow-lint** - GitHub Actions workflow validation
7. **red_team_ci** - Adversarial testing

**Recommendation:** Make "SOP v22 Conformance / sop-v22-conformance" a required check in repository settings to enforce protocol compliance on all PRs.

### 14.3 Merge Queue Consideration

If "require branch to be up to date" causes excessive rebase churn in high-velocity repositories:

**Option A:** Enable GitHub Merge Queue
- Automatically updates PRs before merge
- Batches merges to reduce CI overhead
- Maintains branch protection guarantees

**Option B:** Adjust protection rules
- Keep all checks required
- Set `strict: false` for status checks if merge queue is unavailable
- Document exceptions in `CODEOWNERS`

**See:** [GitHub Merge Queue Documentation](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)

### 14.4 CODEOWNERS Integration

Branch protection enforces Code Owner approval when `.github/CODEOWNERS` is present.

**Minimal starter mapping:**
```
# All files require approval
* @teano-uTTu-9788

# Explicit mappings for governance
docs/** @teano-uTTu-9788
.github/** @teano-uTTu-9788
```

**See:** `.github/CODEOWNERS` for complete mapping

---

## Changelog

### v22.0 (2025-10-27)
- Initial unified protocol
- Two-tier architecture formalized
- Five-phase Orchestrated C2 lifecycle
- Dynamic Thinking/Non-Thinking routing
- F²S² principles
- GitHub App + Trusted Bridge integration
- AGENT_META with provenance
- SOP v22 conformance workflow

---

**Maintained by:** AiCan DSM Governance Team  
**Last Updated:** 2025-10-27  
**Status:** Active, canonical
