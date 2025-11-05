# Agent Guidance for AiCan 2.0 (CONTEXT Framework Compliant)

**Version**: 1.0 (Standard Operating Procedure v24.1)  
**Authority**: Evidence-Based, Zero Abbreviations  
**Purpose**: Global, always-on guidance for all Artificial Intelligence agents

---

## Clear and Concise Instructions

### 1. Communication Standards

**Write in full words, no abbreviations**:
- ✅ Correct: "Claude Code", "Cursor", "GitHub Copilot"
- ❌ Wrong: "CC", "CU", "GH"

**Bus messages must include all required fields**:
- `from`, `to`, `priority` (P0/P1/P2), `sop` (v24.1), `type`, `correlation_id`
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
- Must match pattern: v24.1 (not v24, not 24.1)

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

**Authority**: Standard Operating Procedure v24.1
**Compliance**: CONTEXT Framework (100 percent)
**Evidence**: 38 bus violations out of 747 messages (94.9 percent compliant, measured 2025-11-05T04:50:00Z), Phase One validation complete, 4 self-policing workflows active

---

## Jules Bot Automation Configuration

### 8. Jules Bot (Google Labs) Integration

**Service Limits:**
- Maximum concurrent sessions: 60
- Automation mode: AUTO_CREATE_PR
- Source context: GitHub repository integration

**Configuration Schema:**
```json
{
  "sourceContext": {
    "source": "sources/github/owner/repo",
    "githubRepoContext": {
      "startingBranch": "main"
    }
  },
  "automationMode": "AUTO_CREATE_PR"
}
```

**Automation Modes:**
- `AUTO_CREATE_PR`: Automatically creates Pull Request after task completion
- Default (not set): Manual PR creation required

**Capacity Management:**
- Monitor active sessions: 60/60 indicates capacity limit reached
- Wait for session completion before dispatching new tasks
- Coordinate with other agents to avoid capacity contention

**Integration with Workflow Dispatch:**
When automationMode is set to AUTO_CREATE_PR, Jules bot will:
1. Complete assigned task in ephemeral session
2. Automatically create Pull Request with changes
3. Post PR link to coordination channel
4. Mark task as complete

**Verification:**
```bash
# Check Jules bot open PRs
gh pr list -R owner/repo --state open --author app/google-labs-jules --json number,title
```

**Delegation Protocol:**
- Before dispatching to Jules bot, verify capacity: <60 active sessions
- Specify automation mode in task configuration
- Monitor PR creation (expect within 2-5 minutes of task completion)
- Review automated PRs with same rigor as human-created PRs
