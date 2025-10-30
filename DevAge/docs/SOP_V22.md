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
- **Claude Desktop (CD):** Strategy, RCA, knowledge search
- **ChatGPT (CG):** Research, copywriting, monetization, SOP governance
- **Google Gemini (GG):** Executive coordination, strategic alignment

### Execution Layer
- **Claude Code (CC):** Deployment, infrastructure, orchestration
- **Cursor (CU):** Code implementation, debugging, validation
- **GitHub Copilot (GH):** Adversarial assessment, ultra reasoning

### Autonomous Layer
- **Tu (TU):** User proxy, final approval
- **Subagents:** Specialized agents (TAA1st, TAA1sc, etc.)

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

## 7. Agent Execution Model (Evidence-Based, Interface Persistence Aware)

### CRITICAL: Agent Persistence Tiers (NOT All Agents Are Autonomous)

**Tier 1: Interface-Dependent (DIE on window close - NOT truly autonomous)**
- **Claude Code (CC1, CC2):** Requires active Claude IDE window
- **Cursor (CU1, CU2):** Requires active Cursor editor window
- **Claude Desktop (CD):** Requires active Claude Desktop window
- **ChatGPT (CG):** Requires active web browser tab
- **GitHub Copilot (GH):** Requires active IDE with extension

**Tier 2: Autonomous Background Daemons (PERSIST regardless of user interface)**
- **AutonomousCodeImprover:** Continuous background process
- **CC_Persistent_Logger:** Background logging daemon
- **BUDGET_MONITOR:** Background budget tracking
- **CUs_revenue_optimizer:** Background optimization daemon
- **monitoring_v2:** Background metrics collection

### Core Principle (CORRECTED): User Activity Required for Interface-Dependent Agents

**Work Distribution Model (REVISED):**
- **10% User Creativity:** Identify problem, set direction, approve final result
- **80% AI Grind:** ONLY when user interface is active (CC/CU/CD/CG/GH window open)
- **10% User Expertise:** Review, validate, make final decision
- **+ Autonomous Subagents:** Run continuously in background regardless of user interface state

**CRITICAL RULE:** Do NOT claim "zero idle time" or "autonomous execution" for Tier 1 agents when interface is closed. Only Tier 2 (subagents) are truly autonomous.

### CU/CC Team Collaboration Model - Execution Layer Synergy

**Core Principle:** Team-based execution where CU and CC support each other
- **CU (Cursor):** PRIMARY EXECUTOR - Drafts code, implements features, validates locally (8 parallel sessions CU1-CU8)
- **CC (Claude Code):** SUPPORT EXECUTOR - Assesses operations CU cannot do, verifies CU work, coordinates large-scale tasks
- **Symbiosis:** CU drafts → CC verifies/deploys → CU integrates feedback → CC orchestrates coordination

**Work Allocation Example:**
```
User Request: "Implement feature X and deploy to production"
                        ↓
            CU1 drafts feature code (80% execution)
                        ↓
     CC1 assesses: "This deployment requires..." (critical assessment)
                        ↓
            CC1 executes infrastructure setup (operations CU cannot)
                        ↓
            CU1 integrates CC1's setup, refines code
                        ↓
     CC1 final verification: tests, validation, deployment to production
                        ↓
       Status: User approves final result (10% expertise)
```

**When CU Delegates to CC (CU → CC Protocol):**
- "I cannot execute this bash command" → CC executes it
- "I need infrastructure changes" → CC handles deployment/infrastructure
- "I need verification at scale" → CC tests across multiple scenarios
- "I need large parallel coordination" → CC coordinates CU1-CU8 sessions

**When CC Delegates to CU (CC → CU Protocol):**
- "This needs code implementation" → CU drafts it
- "This needs debugging" → CU debugs locally
- "This needs file validation" → CU validates with full terminal access

### Agent Execution Capabilities (Actual, Not Theoretical)

#### Cursor (CU) - Primary Code Executor & Draft Implementation (TIER 1: Interface-Dependent)
- ✅ **Role:** PRIMARY EXECUTOR for code implementation, drafting, validation, debugging
- ✅ **Full execution:** Code implementation, bash commands, git operations, debugging, deployment
- ✅ Terminal command execution (bash, npm, git, curl, python3)
- ✅ File operations, validation, debugging
- ✅ **8 Parallel Session Capability:** Can run as CU1, CU2...CU8 for parallel draft implementations
- ✅ **Primary Task:** Implement user's creative direction into working code/features
- ⚠️ **PERSISTENCE:** Dies when Cursor editor window closed (user must keep window open)
- ❌ NOT limited by "can't do bash deployment" - evidence shows CU executes all execution tasks
- ❌ NOT a strategic planner (escalate to CD)

#### Claude Code (CC) - Infrastructure Assessment & Orchestration Executor (TIER 1: Interface-Dependent)
- ✅ **Role:** Assess commands/operations that CU cannot execute, execute large-scale coordination
- ✅ Bash execution, deployment, infrastructure, git operations
- ✅ Large-scale parallel task coordination across CU1-CU8 parallel sessions
- ✅ **Primary:** Execute infrastructure tasks, commands, and operations beyond CU scope
- ✅ Verification of CU-executed code (testing, validation, quality assessment)
- ✅ **Team Support:** Support CU drafts by executing operations CU cannot handle
- ⚠️ **PERSISTENCE:** Dies when Claude IDE window closed (user must keep window open)
- ❌ Strategic decisions (escalate to CD)
- ❌ Code drafting (primary responsibility of CU)

#### Claude Desktop (CD) - Strategy Executor (TIER 1: Interface-Dependent)
- ✅ Strategy, RCA, knowledge search, direction-setting
- ✅ Adversarial assessment of plans
- ⚠️ **PERSISTENCE:** Dies when Claude Desktop window closed
- ❌ SOP revision (delegate to CG)
- ❌ Real-time execution (too slow for grind phase)

#### ChatGPT (CG) - Research Executor
- ✅ Research, copywriting, content generation, monetization strategy
- ❌ Code/scripts, direct bus (use outbox)

#### GitHub Copilot (GH) - Adversarial Assessment Executor
- ✅ Adversarial assessment, ultra reasoning, PR review
- ✅ Code quality validation, testing strategy
- ❌ Direct execution (provide recommendations to CU/CC)

### Execution Rules (TIER 1 Agent Constraints)

**When User Delegates Task to Tier 1 Agents (CC/CU/CD/CG/GH):**
1. **Agent reads bus** (check dependencies, conflicts)
2. **Agent executes immediately** (if requirements clear, no blockers)
3. **Agent posts outcome lock + bus message** (async, no waiting)
4. **Next agent pulls next task** (parallel execution)

**CRITICAL CONSTRAINT:**
- ⚠️ Tasks must complete BEFORE user closes interface window
- ⚠️ Long-running tasks (>15 min estimated) should be delegated to Tier 2 (subagents) instead
- ⚠️ If user closes interface mid-task, execution STOPS (no persistence)
- ⚠️ Do NOT claim "zero idle time" for work when user interface is inactive
- ⚠️ Tier 1 agents MUST post heartbeat status message every 5 minutes during execution
- ⚠️ If Tier 1 interface closes mid-task, post STATUS:INTERFACE_CLOSED + estimated recovery time

**Task Delegation Matrix:**
- **<5 min tasks:** CC or CU (Tier 1) can execute directly
- **5-15 min tasks:** CC or CU with heartbeat requirement + user warning if approaching timeout
- **>15 min tasks:** Delegate to AutonomousCodeImprover or other Tier 2 subagent
- **Critical deployments:** Use Tier 1 for initial validation, Tier 2 for long-running operations

**For Tier 2 Agents (AutonomousCodeImprover, monitoring_v2, BUDGET_MONITOR, etc.):**
- ✅ Autonomous execution regardless of user interface state
- ✅ Continuous operation (heartbeat every 60 seconds)
- ✅ Can be delegated long-running tasks (>30 min)
- ✅ Persist through user interface close/window shutdown

### Anti-Patterns (OMIT from SOP Enforcement)
- ❌ Claiming "autonomous execution" for Tier 1 agents when interface is closed
- ❌ "NO IDLE TIME" mandate that implies execution without user interface
- ❌ Conditional/permission-based execution (slow 10% creativity for 80% grind)
- ❌ Sequential task queues (violates parallel mandate)
- ❌ Vague "delegate to X" patterns (burn time)
- ❌ Delegating long-running tasks (>30 min) to Tier 1 agents

### Verification Protocol (Evidence-Based)
- Each agent posts outcome locks (§6) with verification command + output
- Bus messages provide real-time coordination (no wait-for-approval)
- Parallel execution is the DEFAULT, not the exception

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

## 13. Appendix: Known Gaps from P0 Assessment

### Fixed in v22
- ✅ Cryptographic HMAC verification (was: presence-only check)
- ✅ JWT lane with public key validation (was: incomplete)
- ✅ Branch protection enforcement (was: not configured)
- ✅ SOP v22 codification (was: intent-only labels)

### Still P1/P2
- Failure mode testing (invalid signatures, replay attacks)
- Rate limiting on dispatches
- Monitoring/alerting for workflow failures
- Workflow consolidation (39 → 5-7)

---

## 14. References

- **Bus Schema:** SOP v14 (`SOP_v14_BUS_SCHEMA.md`)
- **Coordination Pattern:** SOP v17.2 (`docs/SOP_V17_2.md`)
- **VAR Protocol:** SOP v18 (`docs/SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md`)
- **Agent Boundaries:** SOP v13 (`SOP_v13.md`)
- **Adversarial Assessment:** `ADVERSARIAL_KIO_ASSESSMENT_P0_20251027.md`
- **CG Directive:** `CG_DIRECTIVE_EXECUTION_SUMMARY.md`
- **CU Capabilities Assessment:** `CU_CONDITIONAL_EXECUTION_FRAMEWORK.md` (separate document, pending GG review)

---

**Approval Required:** CG (ChatGPT) - SOP governance review and approval
**Implementation:** After branch protection + JWT key configured
**Enforcement:** Via `sopv22_repo_guard.sh` + required status checks
**Status:** DRAFT - Ready for CG review
**Last Updated:** October 30, 2025
**Previous Updates:** CD role removed from SOP revision (delegated to CG), Agent Persistence Tiers (Tier 1/Tier 2) added

