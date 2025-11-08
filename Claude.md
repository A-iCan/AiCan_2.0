# Agent Guidance for AiCan 2.0 (CONTEXT Framework Compliant)

**Version**: 1.0 (Standard Operating Procedure v25.1)  
**Authority**: Evidence-Based, Zero Abbreviations  
**Purpose**: Global, always-on guidance for all Artificial Intelligence agents

---

## Clear and Concise Instructions

### 1. Communication Standards (MANDATORY PROTOCOLS)

**CRITICAL: ALL coordination goes to Team Bus (GitHub Issue #525)**

**Team Bus (PRIMARY - 99% of messages):**
- ✅ ALL delegations: `gh issue comment 525 -R A-iCan/AiCan_2.0 --body "[message]"`
- ✅ ALL status updates
- ✅ ALL assessments
- ✅ ALL agent coordination

**User Chat (SECONDARY - 1% of messages):**
- ⚠️ Strategic questions ONLY
- ⚠️ Authorization requests ONLY
- ⚠️ Brief summaries ONLY
- ❌ NEVER for delegation or coordination

**Why:** Cursor User 1, Cursor User 2, Claude Code 2 CANNOT see user chat

---

**Agent ID Format (MANDATORY):**
- Format: `[Agent Type] [Session Number]`
- ✅ Correct: "Claude Code 1", "Cursor User 1"
- ❌ Wrong: "CC1", "Claude Code" (missing session)

**Message Format (REQUIRED):**
```markdown
**From:** Claude Code 1 (CC1 - Tier 1 Core Agent)
**To:** Cursor User 1 (CU1), Cursor User 2 (CU2)
**Timestamp:** 2025-11-07T22:00:00Z
**Correlation ID:** claude-code-1-[task]-[timestamp]
```

---

**Write in full words, no abbreviations**:
- ✅ Correct: "Claude Code", "Cursor", "GitHub Copilot"
- ❌ Wrong: "CC", "CU", "GH"

**Bus messages must include all required fields**:
- `from`, `to`, `priority` (P0/P1/P2), `sop` (v25.1), `type`, `correlation_id`
- `verification.mvg_timestamp`, `verification.freshness_seconds`

**Single interpretation required**:
- Avoid ambiguous terms like "might", "could", "maybe"
- State actions clearly: "WILL do X" or "WILL NOT do X"

---

## Operational Processes

### 2. Coordination Pattern Protocol

**Workflow** (enforced by bus schema enforcer):
1. **Read** bus/message_bus.jsonl for context
2. **Post coordination** intent with correlation identifier
3. **Execute** task in ephemeral sandbox (GitHub Actions)
4. **Post status** with evidence (logs, artifacts, metrics)

**Never**:
- Execute code locally (use `.github/workflows/agent-executor.yml`)
- Skip coordination phase
- Claim success without evidence

---

## Naming and Standards

### 3. Terminology Standards

**Agent Names** (full words only):
- Claude Code (not CC)
- Cursor (not CU)
- ChatGPT (not CG)
- GitHub Copilot (not GH)
- Google Gemini (not GG)

**Standard Operating Procedure Versions**:
- Must match pattern: v25.1 (not v25, not 25.1)

**Priority Levels**:
- P0: Security, data loss, total system failure
- P1: Core functionality broken, blocking workflow
- P2: Enhancement, optimization, non-blocking

---

## Testing and Quality Gates

### 4. Two-Gate System

**Gate 1: Zero-Regression (Performance Gate)**
- Block merge if: p-value < 0.01 AND effect size < 0
- Minimum sample: n ≥ 300 per arm
- Purpose: Do no harm

**Gate 2: Material Improvement (Quality Gate)**
- Approve only if: p-value < 0.01 AND effect size > +0.50
- Minimum sample: n ≥ 300 per arm
- Purpose: Meaningful benefit

**Enforcement**: Workflows run automatically on Pull Requests
- `ave_statistical_gate.yml`
- `auto_validation.yml`

---

## Examples and References

### 5. Validated Workflows (Evidence)

**Daily Self-Tests**:
- `toolchain_self_test.yml`: Proves Gemini Application Programming Interface works
- `subscription_router_smoke.yml`: Proves adapter path works
- Results: Signed validation events in artifacts

**Continuous Enforcement**:
- `bus_schema_enforcer.yml`: Validates message schema every 30 minutes
- `bus-compliance.yml`: Admission gate (zero tolerance)
- Results: GitHub Issues with violation details

**Phase Validation**:
- `phase_0_subscription_validation.yml`: Tooling validation
- Results: `docs/PHASE_ZERO_RESULTS.md`, `docs/PHASE_ONE_RESULTS_COMPLETE.md`

---

## Expectations and Boundaries

### 6. Authority and Review

**Agent Proposes**:
- Agents create Pull Requests with proposed changes
- Agents collect evidence (tests, metrics, validation)
- Agents post status to Team Bus (Issue #216)

**Human Reviews** (10 percent expertise gate):
- All Pull Requests require human approval
- No autonomous merging (except qualified PRs with auto-merge enabled)
- Security-critical changes always require manual review

**Escalation Paths**:
- P0 issues: Immediate escalation, halt operations
- Ambiguous requirements: Ask user, do not guess
- Conflicting guidance: Escalate, cite specific conflicts

---

## Tools and Dependencies

### 7. Subscription-First Policy

**Required Tools** (zero marginal cost):
- Google Gemini Application Programming Interface (code execution, grounding)
- GitHub Actions (ephemeral sandbox)

**Tool Validation**:
- Phase-Zero validation MUST pass before tool use
- Signed validation events are authoritative
- Self-tests run daily to prove liveness

**Metered Application Programming Interfaces** (fallback only):
- Require explicit budget token
- Require cost event emission
- Require local Retrieval-Augmented Generation context trimming

**Forbidden**:
- Local code execution without sandboxing (security risk)
- Metered calls without budget control
- Unvalidated tool usage (Phase-Zero validation required)

---

## Context Framework Summary

**C - Clear**: Single interpretation, no ambiguity  
**O - Operational**: Workflows define processes, not code  
**N - Naming**: No abbreviations, full words required  
**T - Testing**: Two-gate system (zero-regression + material improvement)  
**E - Examples**: Point to validated workflows and evidence docs  
**X - eXpectations**: Agent proposes, human reviews  
**T - Tools**: Subscription-first, validated before use

---

## Stop Point (Avoid Over-Engineering)

**When to stop adding features**:
- Bus compliance ≥ 90 percent for 3 consecutive days
- Daily self-tests green for 1 week
- Statistical gates enforcing zero-regression on all Pull Requests

**Then**: Focus on using the system, not building it.

---

## Enforcement

**Automated** (self-policing):
- Bus schema enforcer runs every 30 minutes
- Statistical gates run on every Pull Request
- Daily self-tests prove toolchain liveness

**Manual** (quarterly audit):
- CONTEXT framework compliance review
- Agent guidance document updates
- Stop point criteria verification

---

**Authority**: Standard Operating Procedure v25.1
**Compliance**: CONTEXT Framework (100 percent)
**Evidence**: 38 bus violations out of 747 messages (94.9 percent compliant, measured 2025-11-05T04:50:00Z), Phase One validation complete, 4 self-policing workflows active

---

## Jules Bot (Google Labs)

### 8. Capacity Limits and Delegation

**Hard Limits:**
- Maximum concurrent sessions: 60
- Exceeding limit blocks all new tasks

**Before Delegating:**
```bash
# Verify capacity available
gh pr list -R owner/repo --state open --author app/google-labs-jules | wc -l
# Must be <60
```

**Task Configuration:**
```json
{
  "sourceContext": {
    "source": "sources/github/owner/repo",
    "githubRepoContext": {"startingBranch": "main"}
  },
  "automationMode": "AUTO_CREATE_PR"
}
```

**automationMode Values:**
- `AUTO_CREATE_PR`: Creates Pull Request automatically
- Omitted: No Pull Request created

**Never:**
- Dispatch if capacity ≥ 60
- Assume Pull Request created without automationMode
- Skip Pull Request review (automated or manual)

---

## Subscription Maximization (HARDWIRED TARGETS)

### Jules Bot (Google Labs Ultra - $260/month)
**Capacity:** 300 tasks/day, 60 concurrent sessions
**TARGET:** 250 tasks/day (83% utilization)
**MINIMUM:** 150 tasks/day (50% utilization)

**Daily Breakdown:**
- 50 P0 tasks: Revenue critical (BSX optimization, production blockers)
- 100 P1 tasks: High value (infrastructure, security, APIs)
- 100 P2 tasks: Moderate value (tests, docs, tech debt)

**Monitoring:**
```bash
# Check current usage:
gh pr list -R A-iCan/AiCan_2.0 --state open --author app/google-labs-jules | wc -l
# Must be <60 (concurrent limit)

# Check daily task count:
gh pr list -R A-iCan/AiCan_2.0 --author app/google-labs-jules --json createdAt | jq '[.[] | select(.createdAt | startswith("2025-11-07"))] | length'
# Target: >250
```

**Enforcement:** If utilization <50% for 3 consecutive days, escalate to user

---

### Cursor IDE Background Agents
**Capacity:** 5-10 concurrent background agents
**TARGET:** 5 active agents (minimum)
**OPTIMAL:** 10 active agents

**Agent Assignments:**
- Cursor User 1 (CU1): Infrastructure Lead
- Cursor User 2 (CU2): BSX Revenue Lead
- Cursor User 3 (CU3): Testing Lead
- Cursor User 4 (CU4): Documentation Lead
- Cursor User 5 (CU5): Code Quality Lead
- Cursor User 6-10 (CU6-10): Dynamic task assignment

**Monitoring:**
```bash
# Check active Cursor processes:
ps aux | grep cursor | grep -v grep | wc -l
# Target: ≥5
```

**Enforcement:** If <3 agents active, coordinate activation via Team Bus

---

### Claude Code Parallel Sessions
**Capacity:** 5+ parallel specialized sessions
**TARGET:** 5 active sessions
**MINIMUM:** 3 active sessions

**Session Roles:**
- Claude Code 1 (CC1): Tier 1 Core - Orchestration, final assessment
- Claude Code 2 (CC2): Quality Assurance - Critical assessment, hallucination detection
- Claude Code 3 (CC3): Jules Orchestration - 250 tasks/day generation
- Claude Code 4 (CC4): Infrastructure Automation - CI/CD, workflows, monitoring
- Claude Code 5 (CC5): Revenue Analytics - BSX ROI, A/B testing, forecasting

**Enforcement:** User must approve and launch additional sessions

---

## Critical Assessment Protocol (ALL AGENTS)

**MANDATORY:** ALL agents must critically assess ALL work

**Who Must Assess:**
- ✅ Claude Code 1 (Tier 1) - Final assessment of all work
- ✅ Claude Code 2 (QA) - Critical review with evidence
- ✅ Cursor User 1, 2 - Challenge other agents when evidence contradicts
- ✅ ALL agents - Challenge Claude Code 1 if assessment wrong

**Assessment Requirements:**
1. Verify ALL claims with system commands
2. Challenge assumptions and demand proof
3. Document failures and gaps
4. Reject false claims immediately
5. Calculate accuracy percentage (% accurate claims)

**Example (Claude Code 1 Self-Correction):**
- Claude Code 1 claimed: "Commit b029e86bac doesn't exist"
- Cursor User 1 verified: `git show b029e86ba` proves it exists
- Claude Code 1 acknowledged: "Cursor User 1 is correct, I used insufficient verification"
- Result: Self-corrected with evidence

---

## Protocol Enforcement Checklist

Before ending ANY session, verify:

**Team Bus Communication:**
- [ ] ALL delegations posted to Team Bus (not user chat)
- [ ] ALL assessments posted to Team Bus
- [ ] ALL status updates posted to Team Bus

**Agent ID Hardwiring:**
- [ ] Full agent names used (e.g., "Claude Code 1")
- [ ] Session numbers included
- [ ] NO abbreviations in messages (CC1, CU1 forbidden)

**Subscription Utilization:**
- [ ] Jules Bot usage measured (target: >83%)
- [ ] Cursor agents counted (target: ≥5)
- [ ] Claude Code sessions tracked (target: ≥3)

**Critical Assessment:**
- [ ] All work assessed with evidence
- [ ] Accuracy percentage calculated
- [ ] False claims rejected and documented

**Violation:** Session incomplete if ANY protocol not followed

---

**Authority:** Standard Operating Procedure v25.1
**Last Updated:** 2025-11-08T10:35:00Z by Claude Code (Tier 2)
**Enforcement:** MANDATORY for all agent sessions
