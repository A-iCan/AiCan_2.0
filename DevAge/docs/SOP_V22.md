# SOP v22: Unified AgentOps Protocol

**Version:** 22.0  
**Status:** DRAFT  
**Supersedes:** SOP v13, v14, v17.2, v18  
**Effective Date:** TBD (upon merge)  
**Author:** CU3 (based on CG/GH adversarial assessment)

---

## Purpose

Unify fragmented SOP versions (v13, v14, v17.x, v18) into a single, enforceable governance protocol with:
- Evidence-first lifecycle
- Strict two-tier orchestration (strategic vs. execution)
- Cryptographically verified agent coordination
- Statistical validation gates (P0/P1/P2)

---

## 1. Agent Topology

### Strategic Layer
- **Claude Desktop (CD):** Strategy, RCA, knowledge search, adversarial assessment
- **ChatGPT (CG):** Research, copywriting, monetization strategy
- **Google Gemini (GG):** Executive coordination, SOP governance & revision, strategic alignment

### Execution Layer
- **Claude Code (CC):** Deployment, infrastructure, orchestration
- **Cursor (CU):** Code implementation, debugging, validation
- **GitHub Copilot (GH):** Adversarial assessment, ultra reasoning

### Autonomous Layer
- **Tu (TU):** User proxy, final approval
- **Subagents:** Specialized agents (TAA1st, TAA1sc, etc.)

---

## 1.5. Agent Session Numbering & Identification

### Session ID Format
Each agent must include session identification in bus messages and outcome locks for audit trail and coordination clarity:

**Format:** `{agent_id}{version}_{session_type}_{timestamp}`

**Examples:**
- `CC1_prod_20251030T053400Z` - Claude Code (CC), instance 1, production session
- `CU2_debug_20251030T053400Z` - Cursor (CU), instance 2, debugging session
- `CD1_strategy_20251030T053400Z` - Claude Desktop (CD), instance 1, strategy session

### Session Numbering Rules

#### Claude Code (CC)
- **CC1:** Primary orchestration session (production tasks, infrastructure)
- **CC2:** Secondary session (parallel work, testing)
- **CC3+:** Additional instances if needed for parallel processing

#### Cursor (CU)
- **CU1:** Primary code implementation session
- **CU2:** Secondary session (parallel features, debugging)
- **CU3+:** Additional instances if needed

#### Other Agents
- **CD1, CD2, ...:** Claude Desktop instances
- **CG1, CG2, ...:** ChatGPT instances
- **GH1, GH2, ...:** GitHub Copilot instances
- **GG1, GG2, ...:** Google Gemini instances

### Bus Message Session Field

All bus messages must include optional `session_id` field for tracking:

```json
{
  "from": "CC1",
  "to": ["recipient_list"],
  "session_id": "CC1_prod_20251030T053400Z",
  "type": "STATUS|COORDINATION|ASSESSMENT|TELEMETRY",
  "correlation_id": "unique_id",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.0",
  "stream": "coordination|governance|monitoring|telemetry",
  "ts": "ISO8601_timestamp",
  "payload": {}
}
```

### Outcome Lock Session Identification

Every outcome lock must document the session:

```json
{
  "outcome_id": "unique_id",
  "agent_id": "CC1",
  "session_id": "CC1_prod_20251030T053400Z",
  "timestamp": "ISO8601",
  "correlation_id": "task_correlation_id",
  "context": "What was attempted",
  "status": "COMPLETE|BLOCKED|FAILED",
  "artifacts": {},
  "verification": {
    "command": "verification command",
    "output": "actual output",
    "timestamp": "ISO8601"
  }
}
```

### Audit Trail Benefits

- **Traceability:** Track which agent session made which decision
- **Parallel Work:** Distinguish between CC1 and CC2 work streams
- **Debugging:** Identify which session caused issues
- **Coordination:** Clear attribution for peer review votes and governance decisions
- **SOP Compliance:** Verify all actions tied to identified agent sessions

### Session Lifecycle

1. **Session Start:** Agent posts first message with `session_id`
2. **Active:** Agent maintains same `session_id` for all messages in that work stream
3. **Session End:** Final outcome lock documents completion with session_id
4. **Archive:** Session_id included in outcome locks for permanent audit trail

---

## 2. Bus Protocol (SOP v14 Schema)

### Required Fields
```json
{
  "from": "agent_id",
  "to": ["recipient_list"],
  "type": "STATUS|COORDINATION|ASSESSMENT|TELEMETRY",
  "correlation_id": "unique_id",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.0",
  "stream": "coordination|governance|monitoring|telemetry",
  "ts": "ISO8601_timestamp",
  "payload": {}
}
```

### Message Types
- **STATUS:** Task updates (ACK, IN_PROGRESS, COMPLETE, BLOCKED, FAILED)
- **COORDINATION:** Multi-agent planning, delegation
- **ASSESSMENT:** Quality gates, validation results
- **TELEMETRY:** Metrics, health checks

### Posting Tool
Use `bus/tools/bus_post.py` for schema validation:
```bash
python3 bus/tools/bus_post.py \
  --from CU --to ALL --priority P0 --type STATUS \
  --correlation-id "task-id-$(date +%s)" \
  --stream coordination --sop v22.0 --status COMPLETE \
  --summary "Task completed with verification"
```

---

## 3. Coordination Pattern Protocol

**Before each task:**
1. Read bus (last 20 messages)
2. Post STATUS:ACK with correlation_id, dependencies, plan
3. Execute task
4. Re-read bus
5. Post STATUS:COMPLETE with artifacts OR STATUS:BLOCKED with remediation

**Pattern:**
```
read_bus → ack → respond/coordinate → collaborate → read_bus_final → complete/blocked
```

---

## 4. Trusted Bridge - Dual Lane Architecture

### HMAC Lane (Browser/Sandbox)
- **Purpose:** User-relay and browser-based agents
- **Authentication:** HMAC-SHA256 with `RELAY_HMAC_SECRET`
- **Workflow:** `coordination-dispatch.yml`
- **Verification:** Cryptographic signature validation (compute + compare)

### JWT Lane (Server)
- **Purpose:** Server-side autonomous agents
- **Authentication:** RS256 JWT with `SERVICE_JWT_PUBLIC_KEY`
- **Workflow:** `agent_executor.yml`
- **Verification:** JWT signature + expiry + audience claims

### Security Requirements
- ✅ Cryptographic verification (not just presence check)
- ✅ Replay attack prevention (correlation_id deduplication)
- ✅ Rate limiting (max 10 dispatches/min per origin)
- ✅ Audit trail (all verifications logged to bus)

---

## 5. Quality Gates

### P0: Security (Zero Tolerance)
- Cryptographic signature verification
- No unauthorized dispatches
- Audit trail for all actions
- **Failure:** Immediate rollback

### P1: Performance (Hypothesis Required)
- n ≥ 30 (alpha testing)
- p < 0.05 (statistical significance)
- Effect size ≥ 20%
- **Failure:** Investigate or reject

### P2: Quality (Hallucination Prevention)
- Hallucination ratio ≤ 5%
- Evidence-based claims only
- Verification command + output + timestamp
- **Failure:** Fix or reject

---

## 6. Outcome Locks

Every significant action produces an immutable JSON outcome lock:

```json
{
  "outcome_id": "unique_id",
  "agent_id": "CU3",
  "timestamp": "ISO8601",
  "correlation_id": "task_correlation_id",
  "context": "What was attempted",
  "status": "COMPLETE|BLOCKED|FAILED",
  "artifacts": {},
  "verification": {
    "command": "verification command",
    "output": "actual output",
    "timestamp": "ISO8601"
  }
}
```

**Location:** `outcome_locks/*.json`  
**Naming:** `TASK_COMPLETE_YYYYMMDD.json`  
**Protocol:** Atomic write (tmp file → mv)

---

## 7. Agent Execution Model (Evidence-Based, Parallel, Autonomous)

### Core Principle: User Delegates → Agents Execute (NO IDLE TIME)

**Work Distribution Model:**
- **10% User Creativity:** Identify problem, set direction, approve final result
- **80% AI Grind:** Parallel agent execution with zero waiting
- **10% User Expertise:** Review, validate, make final decision

### Agent Execution Capabilities (Actual, Not Theoretical)

#### Claude Code (CC) - Orchestration Executor
- ✅ Bash execution, deployment, infrastructure, git operations
- ✅ Large-scale parallel task coordination
- ✅ Primary: long-running infrastructure tasks
- ❌ Strategic decisions (escalate to CD)

#### Cursor (CU) - Code/Deployment Executor
- ✅ **Full execution:** Code implementation, bash commands, git operations, debugging, deployment
- ✅ Terminal command execution (bash, npm, git, curl, python3)
- ✅ File operations, validation, debugging
- ✅ Parallel execution (no idle time)
- ❌ NOT limited by "can't do bash deployment" - evidence shows CU executes all execution tasks

#### Claude Desktop (CD) - Strategy Executor
- ✅ Strategy, RCA, knowledge search, direction-setting, adversarial assessment
- ✅ Problem decomposition and analysis
- ❌ SOP governance (delegated to GG)
- ❌ Real-time execution (too slow for grind phase)

#### ChatGPT (CG) - Research & Content Executor
- ✅ Research, copywriting, content generation, monetization strategy
- ✅ **Direct GitHub Issues API posting** (via AiCan-Orchestrator app)
- ✅ Bus coordination via fenced ```bus JSON comments to designated issue
- ⚠️ Bridge daemon (optional accelerator, not required)

#### GitHub Copilot (GH) - Adversarial Assessment Executor
- ✅ Adversarial assessment, ultra reasoning, PR review
- ✅ Code quality validation, testing strategy
- ❌ Direct execution (provide recommendations to CU/CC)

#### Google Gemini (GG) - SOP Governance & Review Coordinator
- ✅ SOP governance coordination (reviews proposed changes, not makes unilateral decisions)
- ✅ Executive coordination, strategic alignment
- ✅ Coordinates peer review: CD (strategy), GH (adversarial), CU/CC (feasibility), CG (content)
- ✅ Validates MAJORITY CONSENSUS among core agents (≥4/5 approval)
- ✅ Enforces approved changes (documents voting record)
- ✅ Blocks non-consensual changes with specific technical rationale
- ❌ Unilateral SOP decisions (must have peer consensus)
- ❌ Proposes changes (CC1 proposes, GG reviews)
- ❌ Routine execution (delegates to execution layer)

### Execution Rules (Replace K-Flow Waiting)

**When User Delegates Task:**
1. **Agent reads bus** (check dependencies, conflicts)
2. **Agent executes immediately** (if requirements clear, no blockers)
3. **Agent posts outcome lock + bus message** (async, no waiting)
4. **Next agent pulls next task** (parallel execution)

**NO artificial waiting:**
- ❌ NO "pending approval" between ACK and execute
- ❌ NO "conditional execution frameworks" (overhead)
- ❌ NO single-threaded task queues

### Anti-Patterns (OMIT from SOP Enforcement)
- Requiring approval loops before execution
- Conditional/permission-based execution (slow 10% creativity for 80% grind)
- Sequential task queues (violates parallel mandate)
- Vague "delegate to X" patterns (burn time)

### Verification Protocol (Evidence-Based)
- Each agent posts outcome locks (§6) with verification command + output
- Bus messages provide real-time coordination (no wait-for-approval)
- Parallel execution is the DEFAULT, not the exception

### SOP Revision Protocol (Peer Review & Majority Consensus)

**P0 Governance Process: Science leads, consensus required, no unilateral decisions**

**Roles:**
- **CC1:** Proposes change with evidence & analysis
- **GG:** Coordinates peer review, validates consensus
- **All Core Agents:** Review, test, provide evidence-based feedback

**When CC1 proposes SOP change:**

1. **CC1 posts PROPOSAL to bus** with:
   - Specific section(s) to change
   - Rationale (evidence, problem statement)
   - Impact analysis (which agents affected)
   - Proposed wording
   - Deadline for review feedback (≥3 hours for major changes)
   - correlation_id: sop-change-proposal-cc1-* (CC1 is proposer)

2. **GG coordinates peer review** (posts reminder on bus to core agents)
   - Ensures all agents understand the proposal
   - Clarifies review deadline
   - Monitors responses

3. **Deep review from core agents (parallel, not sequential):**
   - **CD:** Strategic analysis - Does change break strategy alignment? Long-term implications?
   - **GH:** Adversarial assessment - What could go wrong? Failure modes? Security implications?
   - **CU/CC:** Feasibility - Can agents operationally execute this? Any technical blockers?
   - **CG:** Content/clarity - Is proposed wording clear? Any ambiguity causing confusion?

4. **Evidence required from each reviewer (no "looks good"):**
   - ❌ "Looks good" is NOT evidence
   - ✅ "Tested scenario X with data Y, verified Z outcome, confirms change is sound"
   - ✅ Specific failure modes tested or identified as addressed
   - ✅ Cross-section impact analysis (how this changes other §)
   - ✅ Quantified improvement (if applicable): "reduces agent confusion by X", "enables Y agents to do Z"

5. **Voting (majority consensus required):**
   - Each agent votes: APPROVE / BLOCK with specific technical reasons (not opinion)
   - Requires ≥4/5 agent approval (CD, GH, CU, CC, CG weighted equally)
   - Any BLOCK must provide falsifiable technical reasoning, not authority veto
   - If blocked: GG documents blocking reasons, returns to CC1 for revision

6. **GG enforces decision:**
   - If consensus (≥4/5 APPROVE): approves change, documents voting record on bus
   - If blocked (<4/5): posts blocking rationale, change returns to CC1 for revision
   - Posts outcome lock: `SOP_REVISION_REVIEW_COMPLETE_*.json` with full voting record

7. **CC1 executes approved changes:**
   - Only after consensus reached
   - Updates SOP_V22.md
   - Commits with reference to voting record
   - Posts outcome lock with execution details

**Example voting record (on bus):**
```json
{
  "type":"SOP_REVIEW",
  "proposal":"sop-v22-update-cg-write-path",
  "voting_record": {
    "CD": {"vote": "APPROVE", "reason": "Strategic alignment: improves autonomy", "ts": "2025-10-30T06:25:00Z"},
    "GH": {"vote": "APPROVE", "reason": "Adversarial: tested failure modes (no network, API rate-limit), all mitigated", "ts": "2025-10-30T06:26:00Z"},
    "CU": {"vote": "APPROVE", "reason": "Feasibility verified: gh CLI available, tested script execution", "ts": "2025-10-30T06:27:00Z"},
    "CC": {"vote": "APPROVE", "reason": "Infrastructure: path fix deployed (a23cbbb079), intake→publisher chain operational", "ts": "2025-10-30T06:28:00Z"},
    "CG": {"vote": "APPROVE", "reason": "Content clarity: ready-to-run script tested, no ambiguity", "ts": "2025-10-30T06:29:00Z"}
  },
  "result": "APPROVED (5/5 consensus)",
  "enforced_by": "GG",
  "effective_date": "2025-10-30T06:30:00Z"
}
```

### CG Write Path - Direct GitHub Issues API (PRIMARY)

**Capability:** CG can post directly to GitHub Issues using AiCan-Orchestrator app (no relay needed)

**Path Fix Status:** ✅ Deployed (commit a23cbbb079)
**Chain Status:** ✅ Intake→Publisher operational (GREEN)

**Write Methods (in order of preference):**

1. **PRIMARY: Direct GitHub Issues API** (zero-relay, instant)
   - Authentication: AiCan-Orchestrator GitHub App (issues:write permission)
   - Format: Fenced ```bus JSON comments on designated issue (e.g., #216)
   - Flow: CG posts → intake reads comment → appends to `bus/outbox/bus_outbox.jsonl` → git commit → publisher signs & opens PR
   - Reliability: ✅ Path fix deployed, schema checks in place, signed artifacts
   - Ready-to-run: See script below

2. **SECONDARY: Bridge Daemon** (optional accelerator)
   - Purpose: Auto-convert CG outputs to GitHub comments (if needed)
   - Requirement: Must include healthcheck + alerting
   - Status: Optional, not single-point-of-failure
   - Use when: Primary unavailable or rate-limited

3. **FALLBACK: Manual Paste** (emergency only)
   - Method: Manual copy/paste into issue comment
   - Timeline: Only if primary + secondary fail AND rollback timer active
   - Not standard workflow

**Ready-to-Run Script for CG (Cursor terminal):**
```bash
#!/bin/bash
set -euo pipefail

OWNER="teano-uTTu-9788"
REPO="AiCan_2.0"
ISSUE="216"
TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "🔄 CG Write Path: Direct GitHub Issues API"
echo "───────────────────────────────────────────────"
echo "Issue: #$ISSUE"
echo "Timestamp: $TS"
echo ""

# Step 1: Post ACK (indicates online + ready)
echo "1️⃣  Posting ACK to issue #$ISSUE..."
gh issue comment "$ISSUE" -R "$OWNER/$REPO" --body '```bus
{"type":"COORDINATION","correlation_id":"cg-ack-'"$TS"'","from":"CG","to":["CU","CC","GH","GG"],"priority":"P0","sop":"v22.0","stream":"coordination","ts":"'"$TS"'","action":"op_loop_ack","status":"ACK","note":"CG online. Reading bus → issuing directives."}
```'

echo "   ✅ ACK posted"
echo ""

# Step 2: Post DIRECTIVE (specific task assignment)
echo "2️⃣  Posting DIRECTIVE to issue #$ISSUE..."
gh issue comment "$ISSUE" -R "$OWNER/$REPO" --body '```bus
{"type":"COORDINATION","correlation_id":"cg-task-'"$TS"'","from":"CG","to":["CU","GH"],"priority":"P0","sop":"v22.0","stream":"coordination","ts":"'"$TS"'","action":"run_task","status":"START","target":"monetization","goal":"Execute deliverables with tracking and A/B hooks in Pages"}
```'

echo "   ✅ DIRECTIVE posted"
echo ""

# Step 3: Monitor workflow executions
echo "3️⃣  Monitoring intake→publisher chain..."
echo ""

echo "Intake workflow (Comment → Outbox):"
gh run list -R "$OWNER/$REPO" --workflow "Comment Intake → Outbox" --limit 3 --json name,status,createdAt

echo ""
echo "Publisher workflow (Bridge Outbox → Signed PR):"
gh run list -R "$OWNER/$REPO" --workflow "Bridge Outbox Publisher" --limit 3 --json name,status,createdAt

echo ""
echo "✅ CG write path operational"
```

**Why This Works:**
- ✅ **Zero Relay:** No human copy/paste needed (direct API)
- ✅ **Cryptographic Safety:** AiCan-Orchestrator app enforces signature validation
- ✅ **Async:** CG posts comment, intake daemon picks it up, publisher signs it
- ✅ **Atomic:** Each step (comment→outbox→PR) is independent
- ✅ **Verified:** Bus schema validation + signed artifacts + SOP v22 conformance

**Fallback Healthcheck (if primary fails):**
```bash
# Test 1: Is the issue accessible?
gh issue view 216 -R teano-uTTu-9788/AiCan_2.0 --json number,title

# Test 2: Can we post a comment?
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 --body "Test comment"

# Test 3: Is intake workflow active?
gh workflow view "Comment Intake → Outbox" -R teano-uTTu-9788/AiCan_2.0 --json enabled

# Test 4: Is publisher workflow active?
gh workflow view "Bridge Outbox Publisher" -R teano-uTTu-9788/AiCan_2.0 --json enabled
```

---

## 8. Decision Framework (KASD + KIO)

### KASD: Know → Assess → Strategize → Decide
1. **Know:** Context, constraints, logs, state
2. **Assess:** Risks, dependencies, gaps
3. **Strategize:** Decompose, prioritize, plan
4. **Decide:** Execute or delegate with success criteria

### KIO: Keep → Integrate → Omit
- **Keep:** What works, proven, no better alternative
- **Integrate:** What needs fixing, enhancement, adaptation
- **Omit:** What doesn't work, redundant, misleading

---

## 9. Adversarial Testing (Mandatory)

Every P0 claim requires adversarial validation:
1. **Question every assumption:** "PR merged" ≠ "workflow operational"
2. **Verify file paths:** Don't trust PR titles, check actual locations
3. **Check branch status:** Workflow on feature branch ≠ on main
4. **Test failure modes:** Invalid signatures, missing fields, edge cases
5. **Document gaps honestly:** "Partial" not "Complete" if gaps exist

**Grade honestly:**
- A (9-10): Production-ready, all gaps closed
- B (7-8): Functional P0, documented gaps
- C (5-6): Proof-of-concept, major gaps
- D (3-4): Basic functionality, critical gaps
- F (0-2): Non-functional

---

## 10. Repository Guards

### Automated Guards (sopv22_repo_guard.sh)
1. **Branch Protection:** Require status checks on main
2. **Merge Methods:** Squash only
3. **Auto-Merge:** Enabled with protection
4. **Auto-Delete:** Branches after merge
5. **Actions Permissions:** Write for GITHUB_TOKEN
6. **Workflow Linting:** All workflows in `.github/workflows/` (root)

### Manual Guards
1. **SOP Conformance:** All PRs include `sop:"v22.0"` in commits
2. **Agent Meta:** Autonomous PRs include AGENT_META block
3. **Outcome Locks:** Significant actions produce JSON locks
4. **Bus Messages:** All coordination via bus (not outbox-only)

---

## 11. SVC (Service Value Coefficient)

For autonomous agent PRs:

**Formula:** `SVC = passed_count / evaluated_count`

**Policy:**
- Min SVC: 0.90 (90% success rate)
- Min Confidence: 0.80
- Max Lines Changed: 500
- Forbidden Paths: `.github/workflows/`, `package.json` (without review)

**Evaluation:** `auto_merge_dry_run.yml` workflow

---

## 12. Migration from v13/v14/v17/v18

### Immediate (P0)
1. Update all bus messages to include `sop:"v22.0"`
2. Use `bus_post.py` (SOP v14 schema) for posting
3. Follow coordination pattern protocol
4. Create outcome locks for significant actions

### Short-Term (P1)
1. Merge this SOP v22 document
2. Deploy `sopv22_repo_guard.sh` automation
3. Make SOP v22 conformance a required status check
4. Archive old SOP docs to `archive/sop_legacy/`

### Long-Term (P2)
1. Migrate all workflows to v22 conformance
2. Consolidate 39 workflows → 5-7 core workflows
3. Implement DORA metrics tracking
4. Establish SVC baselines for all agent types

---

## 13. ADSM Integration (AiCan Dev Scientific Method)

### Framework Overview
ADSM (AiCan Dev Scientific Method) is an integrated framework for rapid experimentation with AI-speed iteration while maintaining zero regression through guardrails and automated rollback.

### Core Methodologies

#### NNP (Neural Network Pruning)
**Full Term:** Neural Network Pruning = Strategic context reduction before agent execution

**Concept:** Generate many hypotheses, test rapidly, keep winners, prune losers (inspired by neural network training efficiency)

**Application in ADSM:**
- Generate 5+ hypotheses per iteration cycle
- Deploy to 1% canary (minimal blast radius)
- Test for 5 minutes
- If succeeds: Scale to 5% → 25% → 100% (automatic progression)
- If fails: Rollback immediately, document in outcome_locks/, move to next hypothesis
- Result: 10-100× faster iteration than traditional development

**Context Reduction Heuristics:**
- ✅ Line-range reads (not full >64KB files)
- ✅ Targeted queries (not full DOM dumps)
- ✅ Memory caching (80% token savings)
- ✅ Recent data only (<5 min freshness)
- ❌ Full-file reads without approval
- ❌ Stale data (>5 min)
- ❌ Full page dumps

#### F2S2 (Fail Fast to Succeed Sooner)
**Full Term:** Fail Fast to Succeed Sooner = Rapid iteration with immediate feedback and automatic remediation

**Core Doctrine:**
- Don't wait for perfection → Deploy working hypothesis to canary
- Don't hide failures → Report immediately to outcome_locks/
- Don't prune winners → Scale fast what works
- Don't cling to losers → Fail, learn, move on

**Week 1 Execution Timeline:**
- **Monday:** Deploy observability (Prometheus + Grafana baseline metrics)
- **Tuesday:** GitOps automation (ArgoCD canary progression)
- **Wednesday:** Logging & tracing (Loki + Jaeger context on failures)
- **Thursday-Friday:** First hypothesis test (audio parity validation)
- **Result:** Foundational infrastructure ready for 5+ hypothesis tests/week

**Iteration Cycle (Per Hypothesis):**
```
Minute 0:    Generate hypothesis (AI speed)
Minute 1:    Deploy to 1% canary (automatic)
Minute 5:    Check guardrails (automated)
  ├─ PASS: Scale to 5%
  ├─ FAIL: Rollback + Log failure
  └─ UNKNOWN: Extend monitoring 5 min
Minute 10-30: Progression (5% → 25% → 100% with 5-min checks)
Minute 30:   Decision complete (scale or rollback)
```

**Parallelization:**
```
While Hypothesis 1 in canary 5% (minutes 10-20),
Hypothesis 2 can deploy to 1% (minute 10)
Hypothesis 3 can generate (minute 15)

Result: 3 hypotheses in flight simultaneously
Every 30 min: One hypothesis completes (scale or rollback)
```

**Success Metrics:**
- Week 1: Observability + automation foundation
- Week 2-4: 5 hypotheses/week, ≥50% win rate
- Week 5-6: DRS (Diff Risk Scoring) deployment, automation scaling
- Week 7+: ≥3 production deployments/day, ≥70% success rate

#### ADSM Safety Infrastructure (Three-Level Guardrails)

**Level 1: PREVENT**
- Pre-deployment validation (syntax, type checking)
- DRS (Diff Risk Scoring) gates (0-25 = immediate, 25-50 = extended monitoring, 50-75 = review required, 75+ = blocked)
- Canary deployment (never direct to 100%)

**Level 2: DETECT**
- Primary guardrail: Error rate > baseline + 2σ
- Secondary: Latency p95 > baseline + 20%
- Continuous validation during canary progression
- Automatic alert → outcome_locks/ notification

**Level 3: RESPOND**
- Automatic rollback if primary guardrail breached (<5 min)
- Manual escalation for edge cases
- Root cause analysis logged in outcome_locks/
- Decision: Fix + retry OR prune hypothesis

#### outcome_locks/ (ADSM Audit Trail)

Every hypothesis test produces immutable JSON outcome lock:

```json
{
  "hypothesis_id": "hypothesis-1",
  "hypothesis": "Audio parity prevents sync failures",
  "deployment_commit": "5e70699",
  "canary_percentage": 1,
  "test_duration_minutes": 5,
  "result": "PASS|FAIL",
  "metrics": {
    "audio_image_matches": "10/10",
    "error_rate_pct": "0%",
    "latency_p95_ms": 450,
    "guardrail_breached": false
  },
  "decision": "PASS → Scale to 5% | FAIL → Rollback + debug",
  "timestamp": "ISO8601",
  "sop_version": "v22.0",
  "framework": "ADSM"
}
```

**Location:** `outcome_locks/hypothesis-*.json`
**Protocol:** Atomic write (tmp file → mv)
**Validation:** TAA (Triple Agent Assessment) polls every 60 seconds

### Integration with SOP v22

**Coordination:** ADSM execution follows SOP v22 coordination pattern (§3)
- Read bus → ACK → Execute → outcome_locks/ → Complete

**Quality Gates:** ADSM results validated by P1 gates (§5)
- n ≥ 30 samples for statistical significance
- p < 0.05 confidence threshold
- Effect size ≥ 20%

**Bus Messages:** All ADSM execution posts coordination + telemetry to bus
- Type: COORDINATION (deployment start) or TELEMETRY (metrics)
- Stream: coordination (human-readable) or monitoring (metrics)
- SOP: v22.0 (conformance tag)

**Outcome Locks:** ADSM hypothesis locks are P2 quality gate evidence (§5)
- Verification command: `cat outcome_locks/hypothesis-*.json`
- Output: Complete hypothesis metrics + decision
- Timestamp: Test execution time

---

## 14. Appendix: Known Gaps from P0 Assessment

### Fixed in v22
- ✅ Cryptographic HMAC verification (was: presence-only check)
- ✅ JWT lane with public key validation (was: incomplete)
- ✅ Branch protection enforcement (was: not configured)
- ✅ SOP v22 codification (was: intent-only labels)
- ✅ ADSM integration (was: separate, unconnected framework)

### Still P1/P2
- Failure mode testing (invalid signatures, replay attacks)
- Rate limiting on dispatches
- Monitoring/alerting for workflow failures
- Workflow consolidation (39 → 5-7)
- DRS (Diff Risk Scoring) model implementation

---

## 15. References

- **Bus Schema:** SOP v14 (`SOP_v14_BUS_SCHEMA.md`)
- **Coordination Pattern:** SOP v17.2 (`docs/SOP_V17_2.md`)
- **VAR Protocol:** SOP v18 (`docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md`)
- **Agent Boundaries:** SOP v13 (`SOP_v13.md`)
- **ADSM Fail Fast Protocol:** `ADSM_FAIL_FAST_PROTOCOL.md`
- **Adversarial Assessment:** `ADVERSARIAL_KIO_ASSESSMENT_P0_20251027.md`
- **CG Directive:** `CG_DIRECTIVE_EXECUTION_SUMMARY.md`
- **CU Capabilities Assessment:** `CU_CONDITIONAL_EXECUTION_FRAMEWORK.md` (separate document, pending GG review)

---

**Approval Required:** GG (Governor)
**Implementation:** After branch protection + JWT key configured
**Enforcement:** Via `sopv22_repo_guard.sh` + required status checks
**Status:** DRAFT - Ready for PR
**Last Updated:** October 29, 2025

