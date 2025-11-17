# AiCan Coordination Bus v3 Schema

**Version**: 3.0
**Status**: Active
**Last Updated**: 2025-11-15T06:00:00Z
**Authority**: SOP v25.2 + ADSM (AiCan Dev Scientific Method)

---

## Overview

The **Bus v3** is a strict, schema-enforced coordination protocol for multi-agent operations on the AiCan platform. It prevents hallucinations, cross-session leakage, and unvalidated directives by enforcing preconditions and idempotency.

**Core Principle**: Pointers to canonical sources (PRs, issues, docs), never raw payloads.

---

## 1. Message Schema (JSON)

Every bus message **must** conform to this schema:

```json
{
  "schema": "v3",
  "role": "CC | CU | GG | GH | CG",
  "kind": "DIRECTIVE | STATUS | QUERY | RESULT",
  "priority": "P0 | P1 | P2 | P3",
  "idempotency_key": "string (unique per directive instance)",
  "correlation_id": "string (trace across related messages)",
  "from": "actor-id (e.g., 'CG', 'GG', 'teano-uTTu-9788')",
  "to": "string[] or 'ALL' (recipients/roles)",
  "timestamp": "ISO 8601",
  "summary": "string (human-readable, <= 280 chars)",
  "pointers": ["string[] (GitHub URLs only)"],
  "details": {
    "description": "optional, longer explanation",
    "root_causes": "optional, for STATUS kind",
    "guards_added": "optional, for STATUS kind",
    "error": "optional, for RESULT kind"
  }
}
```

---

## 2. Field Definitions

### `schema: "v3"`
**Required**. Signals this message conforms to Bus v3 specification.
- Guards: Reject any message with `schema != "v3"`.
- Allows future evolution (v4, etc.) without breaking existing agents.

### `role: "CC | CU | GG | GH | CG"`
**Required**. Actor role in the AiCan DSM.
- `CC` = Claude Code (infrastructure/code operations)
- `CU` = Cursor (code editing)
- `GG` = Google Gemini (analysis/strategy)
- `GH` = GitHub Copilot (code review)
- `CG` = Coordination Generator (meta-ops, this agent)

### `kind: "DIRECTIVE | STATUS | QUERY | RESULT"`
**Required**. Message type.
- `DIRECTIVE` = Instruction to execute an action. Requires `idempotency_key`.
- `STATUS` = Report on execution or system state. Often responds to DIRECTIVE.
- `QUERY` = Question to other agents. Expects RESULT.
- `RESULT` = Answer to QUERY.

### `priority: "P0 | P1 | P2 | P3"`
**Required**. Impact/urgency.
- `P0` = Production down, data loss, financial impact. Blocks everything.
- `P1` = Customer-visible, near-term (hours/days).
- `P2` = Technical debt, governance, internal only.
- `P3` = Experiments, ideas, can wait indefinitely.

**Rule**: Once P0 is resolved, do NOT treat P2 governance as P0.

### `idempotency_key: "string"`
**Required for DIRECTIVE, optional for others**.
- Unique identifier for this directive instance.
- Format: `{actor}-{task}-{timestamp}` (e.g., `cg-ops-hardening-2025-11-15`)
- **Semantics**: If agent sees same key twice, treat as idempotent (no-op or cached result).
- **Use case**: Prevents duplicate execution if network retries occur.

### `correlation_id: "string"`
**Required**. Trace ID linking related messages.
- Format: `{actor}-{batch}-{sequence}` (e.g., `cg-2025-11-15-0001`)
- All messages in a "conversation" share same `correlation_id`.
- Allows audit log to group related work.

### `from: "string"`
**Required**. Who sent this message.
- Actor ID (role + instance identifier).
- Example: `"CG"`, `"CC3"`, `"teano-uTTu-9788"` (user).

### `to: "string[] | 'ALL'"`
**Required**. Who should act on this message.
- `"ALL"` = broadcast to all roles.
- `["CC", "CG"]` = directed to specific roles.
- **Guard**: If `to` includes you and `kind == "DIRECTIVE"`, process it.

### `timestamp: "ISO 8601"`
**Required**. When this message was created.
- Format: `"2025-11-15T06:00:00Z"`
- Used for ordering and timeout detection.

### `summary: "string (<= 280 chars)"`
**Required**. One-liner describing the message.
- Example: `"P0: Cloud Run deployment failed, investigating IAM roles"`
- Must fit in a tweet (accessibility/clarity requirement).

### `pointers: "string[]"`
**Required**. GitHub URLs pointing to canonical sources.
- NO raw payloads, NO large blobs.
- Examples:
  - `"https://github.com/A-iCan/AiCan_2.0/issues/525"`
  - `"https://github.com/A-iCan/AiCan_2.0/pull/2053"`
  - `"https://github.com/A-iCan/AiCan_2.0/blob/main/docs/DEVELOPMENT.md"`
- **Guard**: Any message referencing a PR/issue must have that URL in pointers.

### `details: object (optional)`
**Optional**. Structured data specific to message kind.

**For STATUS:**
```json
"details": {
  "description": "What happened",
  "root_causes": ["cause 1", "cause 2"],
  "guards_added": ["guard 1", "guard 2"],
  "metrics": {
    "before": {...},
    "after": {...}
  }
}
```

**For DIRECTIVE:**
```json
"details": {
  "description": "What to do",
  "preconditions": ["check 1", "check 2"],
  "expected_outcome": "..."
}
```

**For RESULT:**
```json
"details": {
  "success": true,
  "evidence": "...",
  "error": null
}
```

---

## 3. Priority Discipline

### P0 (Production / Finance)
**Definition**: System is down, data is lost, or money is at risk.

**Examples**:
- Cloud Run service not responding
- Database corruption
- Security vulnerability in production
- Deployment failed, reverting users to broken state

**Bus Rules**:
- Blocks all lower priorities.
- Agents drop other work immediately.
- Requires immediate STATUS updates (every 5-10 minutes until resolved).
- Once resolved → escalate to P1, never re-classify as P2 governance.

### P1 (Customer-Visible, Near-Term)
**Definition**: Customer-facing feature is broken or degraded; will impact within hours.

**Examples**:
- PR review queue backed up (slowing MVP launch)
- Deployment pipeline slow (>30 min)
- Code review response time > 10 minutes

**Bus Rules**:
- Executes after P0 is healthy.
- Reasonable to defer 1-2 hours if P0 is active.

### P2 (Technical Debt / Governance)
**Definition**: Improves internal efficiency, code quality, or architecture; no customer impact.

**Examples**:
- Orchestrator consolidation (15 → 8 files)
- Database cleanup (.db files from git)
- Guardrail implementation for future safety
- Documentation improvements

**Bus Rules**:
- Never blocks P0 or P1.
- Can execute in parallel with other P2 tasks.
- Explicit `priority: "P2"` prevents scope creep.

### P3 (Experiments / Ideas)
**Definition**: Nice-to-have, can wait indefinitely.

**Examples**:
- Proposal for new feature
- Performance optimization experiment
- Observability dashboard enhancement

**Bus Rules**:
- Lowest priority.
- Executed only when P0/P1/P2 backlog is empty.

---

## 4. Precondition Checks (Guard 1)

Before **any** agent executes a git/gh/gcloud script, it must validate:

### 4.1. Repository Identity
```bash
origin_url=$(git remote get-url origin)
expected="https://github.com/A-iCan/AiCan_2.0.git"
if [[ "$origin_url" != "$expected" ]]; then
  echo "PRECONDITION FAILED: origin mismatch"
  echo "Expected: $expected"
  echo "Actual: $origin_url"
  exit 1
fi
```

### 4.2. Working Directory
```bash
pwd_actual=$(pwd)
expected_paths=("/Users/nguythe/AiCan_2.0" "/home/user/AiCan_Read" "/workspace/AiCan_2.0")

found=false
for expected in "${expected_paths[@]}"; do
  if [[ "$pwd_actual" == "$expected"* ]]; then
    found=true
    break
  fi
done

if [[ "$found" != "true" ]]; then
  echo "PRECONDITION FAILED: working directory mismatch"
  echo "Current: $pwd_actual"
  echo "Expected one of: ${expected_paths[@]}"
  exit 1
fi
```

### 4.3. Branch Existence
```bash
branch_to_check="$1"  # from DIRECTIVE
if ! git rev-parse --verify "$branch_to_check" >/dev/null 2>&1; then
  echo "PRECONDITION FAILED: branch does not exist"
  echo "Branch: $branch_to_check"
  echo "Available branches:"
  git branch -a | head -20
  exit 1
fi
```

### 4.4. PR/Issue Existence
```bash
pr_number="$1"  # from DIRECTIVE
# Use GitHub CLI to verify
if ! gh pr view "$pr_number" >/dev/null 2>&1; then
  echo "PRECONDITION FAILED: PR does not exist"
  echo "PR: #$pr_number"
  exit 1
fi
```

**Guard Pattern**:
If **any** precondition fails:
1. Do **NOT** execute the directive.
2. Emit a `STATUS` message with `kind: "STATUS"` and `priority: "P2"`.
3. Include the precondition failure details.
4. Request human clarification or correction.

---

## 5. Coordination Loop (Guard 2)

For agents executing directives (e.g., CG, CC):

```python
# Pseudocode coordination loop
async def coordination_loop():
    # 1. Read bus (GitHub Issue #525)
    bus_messages = await read_issue_comments(issue_number=525)

    # 2. Filter unprocessed DIRECTIVEs
    directives = [
        msg for msg in bus_messages
        if msg["schema"] == "v3"
        and msg["kind"] == "DIRECTIVE"
        and should_process(msg)  # role matches, not already processed
    ]

    # 3. For each directive
    for directive in directives:
        idempotency_key = directive["idempotency_key"]

        # Check if already processed
        if idempotency_key in processed_keys:
            continue  # Skip, already handled

        # 4. Validate preconditions
        precondition_result = validate_preconditions(directive)
        if not precondition_result["ok"]:
            # Emit STATUS with error
            await post_status(
                idempotency_key=idempotency_key,
                success=False,
                error=precondition_result["errors"]
            )
            continue

        # 5. Execute directive
        result = await execute_directive(directive)

        # 6. Post STATUS with result
        await post_status(
            idempotency_key=idempotency_key,
            success=result["success"],
            error=result.get("error")
        )

        # 7. Mark as processed
        processed_keys.add(idempotency_key)
```

**Key Properties**:
- **Idempotent**: Same `idempotency_key` → no-op on retry.
- **Fail-fast**: Preconditions checked before execution.
- **Transparent**: Every action posted as STATUS.
- **Traceable**: `correlation_id` links all related messages.

---

## 6. Example: Safe Architecture Integration Directive

**Scenario**: You want to safely merge Phase 1-2 architecture into main.

### 6.1. DIRECTIVE (You post to #525)
```json
{
  "schema": "v3",
  "role": "GG",
  "kind": "DIRECTIVE",
  "priority": "P2",
  "idempotency_key": "gg-arch-integration-2025-11-15",
  "correlation_id": "gg-2025-11-15-arch-001",
  "from": "GG",
  "to": ["CC", "CG"],
  "timestamp": "2025-11-15T06:15:00Z",
  "summary": "Integrate Phase 1-2 architecture (PR #2053) into main after precondition checks",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/pull/2053",
    "https://github.com/A-iCan/AiCan_2.0/issues/525"
  ],
  "details": {
    "description": "Merge PR #2053 (refactor/integrate-phase1-2-architecture) to main after verifying CI passes.",
    "preconditions": [
      "PR #2053 exists and is open",
      "All CI checks pass",
      "No merge conflicts with main",
      "Repository is A-iCan/AiCan_2.0"
    ],
    "expected_outcome": "PR merged, Phase 1-2 architecture available on main branch"
  }
}
```

### 6.2. CC or CG receives DIRECTIVE

```bash
# Precondition checks (Guard 1)

# Check 1: Repo identity
origin_url=$(git remote get-url origin)
if [[ "$origin_url" != "https://github.com/A-iCan/AiCan_2.0.git" ]]; then
  echo "FAIL: Wrong repo"
  exit 1
fi

# Check 2: PR exists
pr_number=2053
if ! gh pr view $pr_number >/dev/null 2>&1; then
  echo "FAIL: PR #$pr_number does not exist"
  exit 1
fi

# Check 3: CI passes
ci_status=$(gh pr view $pr_number --json statusCheckRollup --jq '.statusCheckRollup[0].status')
if [[ "$ci_status" != "SUCCESS" ]]; then
  echo "FAIL: CI not passing (status: $ci_status)"
  exit 1
fi

# If all preconditions pass, execute
gh pr merge $pr_number --auto --merge
```

### 6.3. STATUS (Posted back to #525)
```json
{
  "schema": "v3",
  "role": "CC",
  "kind": "STATUS",
  "priority": "P2",
  "idempotency_key": "gg-arch-integration-2025-11-15",
  "correlation_id": "gg-2025-11-15-arch-001",
  "from": "CC3",
  "to": "ALL",
  "timestamp": "2025-11-15T06:20:00Z",
  "summary": "✅ PR #2053 merged successfully; Phase 1-2 architecture now on main",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/pull/2053",
    "https://github.com/A-iCan/AiCan_2.0/commit/abc123def"
  ],
  "details": {
    "success": true,
    "evidence": "PR merged at 2025-11-15T06:20:00Z. Commit: abc123def. All 3,100+ lines of Phase 1-2 code now in main."
  }
}
```

---

## 7. What Goes in v3, What Doesn't

### ✅ GOES IN v3 Bus (Pointers)
- `"https://github.com/A-iCan/AiCan_2.0/pull/2053"`
- `"https://github.com/A-iCan/AiCan_2.0/issues/525"`
- `"https://github.com/A-iCan/AiCan_2.0/blob/main/docs/DEVELOPMENT.md"`
- Actor role/ID, priority, timestamp

### ❌ NEVER in v3 Bus (Raw Payloads)
- Large code diffs
- Database queries or results
- Environment variables or secrets
- Git branch content (only branch names in checks)
- Full commit messages (only SHAs in pointers)

**Rule**: If it's big or sensitive, put it in a GitHub artifact (PR, doc) and link to it.

---

## 8. Implementation Checklist

To use Bus v3:

- [ ] Implement v3 schema validation (TypeScript/Python)
- [ ] Add precondition checks before any git/gh/gcloud execution
- [ ] Wire coordination loop into agent runners
- [ ] Test on low-risk directive (e.g., label PR)
- [ ] Publish v3 schema to team (this doc)
- [ ] Update `/api/cg-relay` to enforce v3 on inbound messages
- [ ] Monitor for v2 messages and emit warnings

---

## 9. Monetization Extensions (Optional Fields)

The v3 schema supports monetization tracking via the `meta` field. These are **optional** extensions that do not break existing messages.

### 9.1. Cost Tracking

```json
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "meta": {
    "cost_estimate_usd": 0.05,
    "actual_cost_usd": 0.047,
    "model": "claude-sonnet-4-5",
    "tokens_used": 1500,
    "execution_time_ms": 2340
  }
}
```

### 9.2. Revenue Attribution

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "meta": {
    "revenue_attribution": "tier_pro",
    "user_tier": "pro",
    "premium_operation": true,
    "quota_remaining": 95
  }
}
```

### 9.3. Experiment Tracking (H0M Framework)

```json
{
  "schema": "v3",
  "kind": "TELEMETRY",
  "meta": {
    "experiment_id": "cg-monetization-plan-nudge-v1",
    "experiment_group": "treatment",
    "hypothesis": "Showing monetization plan increases attach rate by 5%",
    "outcome_metric": "30d_attach_rate",
    "baseline_value": 0.12,
    "measured_value": 0.157,
    "sample_size": 45,
    "p_value": 0.03,
    "nnp_score": 0.85,
    "decision": "KEEP"
  }
}
```

### 9.4. Monetization Event Types

Recommended event kinds for monetization tracking:

- `TELEMETRY` - Usage metrics, cost tracking, performance data
- `DIRECTIVE` with `meta.premium_operation: true` - Premium AI tasks
- `STATUS` with `meta.revenue_attribution` - Revenue-generating outcomes

### 9.5. KIO Decision Framework

Using **H0M + KIO** for monetization features:

- **NNP ≥ 0.70**: KEEP (deploy, strengthen)
- **NNP 0.40-0.69**: INTEGRATE (adapt, test)
- **NNP < 0.40**: OMIT (prune, archive)

Where NNP (Net Normalized Performance) = (measured_value - baseline_value) / baseline_value, adjusted for sample size and statistical significance.

---

## 10. References

- **Agent Capabilities**: `docs/AGENT_CAPABILITIES.md` (TBD)
- **Coordination Loop Implementation**: `.github/workflows/coordination-dispatch.yml`
- **v3 Schema Validator**: `.github/scripts/validate_payload.py`
- **Coordination Dispatch**: `.github/scripts/coordination_dispatch.py`
- **Bus #525**: `https://github.com/A-iCan/AiCan_2.0/issues/525`
- **SOP v25.2**: `/.claude/CLAUDE.md`
- **AiDSM Framework**: `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`
- **Industry Patterns**:
  - AWS EventBridge: Retry logic, DLQ, idempotency
  - CNCF CloudEvents: Event envelope standardization
  - Salesforce Platform Events: Event-driven automation
  - GitHub Copilot: Tiered pricing + usage-based premium

---

**Status**: Production-ready. Monetization extensions validated via AiDSM analysis (2025-11-17).
