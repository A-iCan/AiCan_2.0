# SOP v22: Unified AgentOps Protocol

**Version:** 22.0 | **Status:** DRAFT | **Approval:** Awaiting CG | **Last Updated:** 2025-10-30

---

## 1. AGENT ROLES (WHO DOES WHAT)

| Agent | Role | Tier | Interface |
|-------|------|------|-----------|
| **CU** (Cursor) | Code drafting, implementation, validation | Tier 1 | Cursor editor |
| **CC** (Claude Code) | Infrastructure, verification, coordination | Tier 1 | Claude IDE |
| **CD** (Claude Desktop) | Strategy, RCA, planning | Tier 1 | Desktop app |
| **CG** (ChatGPT) | Research, copywriting, SOP governance | Strategic | Web browser |
| **Subagents** | Autonomous background execution | Tier 2 | Background |

---

## 2. CRITICAL EXECUTION RULES

### Tier 1 Agents (CU, CC, CD): INTERFACE-DEPENDENT
- ✅ Can execute only while **interface window is open**
- ✅ Die immediately when window closes
- ✅ Task must complete **before** closing interface
- ⚠️ Tasks >15 min: **delegate to Tier 2 subagents**
- **Heartbeat:** Post status every 5 minutes during execution

### Tier 2 Agents (Subagents): AUTONOMOUS
- ✅ Run continuously in background
- ✅ Persist through user interface close
- ✅ Can handle long-running tasks (>30 min)
- **Heartbeat:** Post status every 60 seconds

### Task Duration Rules
| Duration | Handler | Rules |
|----------|---------|-------|
| <5 min | Tier 1 (CU/CC) | Direct execution, no heartbeat required |
| 5-15 min | Tier 1 (CU/CC) | Execute with 5-min heartbeat |
| >15 min | Tier 2 (Subagent) | Delegate, verify Tier 2 accepts |

---

## 3. CU/CC TEAM COLLABORATION

**CU = PRIMARY EXECUTOR (code drafting, 8 parallel sessions CU1-CU8)**

**CC = SUPPORT EXECUTOR (infrastructure, verification, operations CU cannot do)**

### When CU Delegates to CC:
- "I cannot execute this bash command" → CC runs it
- "I need infrastructure setup" → CC handles deployment
- "I need verification at scale" → CC tests across scenarios
- "I need parallel coordination" → CC orchestrates CU1-CU8

### When CC Delegates to CU:
- "This needs code implementation" → CU drafts it
- "This needs debugging" → CU debugs locally
- "This needs file validation" → CU validates with terminal

---

## 4. EXECUTION PROTOCOL (EVERY TASK)

**STEP 1:** Read bus (last 20 messages)

**STEP 2:** Post STATUS:ACK on bus with:
- correlation_id (unique task ID)
- dependencies (what blocks you?)
- plan (what will you do?)

**STEP 3:** Execute task

**STEP 4:** Re-read bus (check for new blockers)

**STEP 5:** Post STATUS:COMPLETE or STATUS:BLOCKED with:
- outcome lock (JSON with verification command + actual output)
- artifacts (files, URLs, results)

---

## 5. BUS PROTOCOL (HOW TO POST MESSAGES)

**Required Fields:**
```json
{
  "from": "CC1",
  "session_id": "cc1_session_flow",
  "to": ["CG", "USER"],
  "type": "STATUS|COORDINATION|ASSESSMENT",
  "priority": "P0|P1|P2",
  "sop": "v22.0",
  "ts": "ISO8601_timestamp",
  "correlation_id": "unique_task_id",
  "payload": {}
}
```

**Message Types:**
- **STATUS:** ACK, IN_PROGRESS, COMPLETE, BLOCKED, FAILED, INTERFACE_CLOSED
- **COORDINATION:** Multi-agent planning, delegation
- **ASSESSMENT:** Quality gates, validation results

**Post via:**
```bash
python3 bus/tools/bus_post.py \
  --from CC1 --to USER --priority P0 --type STATUS \
  --correlation-id "task-$(date +%s)" \
  --status COMPLETE --summary "Task completed with verification"
```

---

## 6. OUTCOME LOCKS (PROOF OF COMPLETION)

Every significant action produces JSON outcome lock:

```json
{
  "outcome_id": "unique_id",
  "agent_id": "CC1",
  "correlation_id": "task_correlation_id",
  "status": "COMPLETE|BLOCKED|FAILED",
  "verification": {
    "command": "git log -1 --oneline",
    "output": "abc123 feat: implemented feature",
    "timestamp": "2025-10-30T15:30:00Z"
  },
  "artifacts": ["file_paths", "URLs", "results"]
}
```

**Save to:** `outcome_locks/TASK_COMPLETE_YYYYMMDD.json`

---

## 7. SESSION IDENTITY RULES

**Format:** `[AGENT][NUMBER]` (CC1, CC2, CU1, CU2, etc.)

- ✅ Post messages with YOUR actual session_id
- ✅ Include session_id in every bus message
- ❌ Never post as different session (CC1 cannot post as CC2)
- ❌ No session impersonation

---

## 8. PARALLEL EXECUTION MODEL

**Default:** All agents execute in parallel

**Execution Flow:**
```
Agent 1: Read bus → ACK → Execute → COMPLETE
Agent 2: Read bus → ACK → Execute → COMPLETE
Agent 3: Read bus → ACK → Execute → COMPLETE
(all simultaneously, not sequential)
```

**No waiting for approval.** Post ACK and execute immediately if no blockers.

---

## 9. QUALITY GATES

| Gate | Rule | Failure |
|------|------|---------|
| **P0** (Security) | Cryptographic signature verification | Immediate rollback |
| **P1** (Performance) | n ≥ 30 tests, p < 0.05, effect size ≥ 20% | Investigate or reject |
| **P2** (Quality) | Hallucination ≤ 5%, evidence-based claims only | Fix or reject |

---

## 10. ADVERSARIAL TESTING MANDATE

Every P0 claim requires adversarial validation:

1. **Question assumptions** ("PR merged" ≠ "workflow operational")
2. **Verify file paths** (don't trust PR titles)
3. **Check branch status** (feature branch ≠ main)
4. **Test failure modes** (invalid signatures, missing fields, edge cases)
5. **Document gaps honestly** ("Partial" not "Complete" if gaps exist)

---

## 11. DECISION FRAMEWORK

**KASD:** Know → Assess → Strategize → Decide

**KIO:** Keep (works proven) → Integrate (needs fixing) → Omit (doesn't work, redundant)

---

## 12. ANTI-PATTERNS (NEVER DO)

- ❌ Claim "zero idle time" execution when interface is closed
- ❌ Delegate >15 min task to Tier 1 agent
- ❌ Post as different session ID (CC1 cannot be CC2)
- ❌ Mark COMPLETE without outcome lock verification + output
- ❌ Say "autonomous execution" for Tier 1 agents
- ❌ Skip heartbeat requirement on 5-15 min tasks
- ❌ Post INTERFACE_CLOSED but keep executing
- ❌ Conditional execution (slow creativity for grind phase)

---

## 13. VERIFICATION CHECKLIST (BEFORE SUCCESS CLAIMS)

- [ ] Run actual execution tests (not just imports)
- [ ] Test with real data (not mock)
- [ ] Verify with system commands (not status files)
- [ ] Count only functional tests (not trivial checks)
- [ ] Report exact numbers ("36/88 (40.9%)" not "mostly working")
- [ ] Include verification command + output + timestamp in outcome lock
- [ ] Post outcome lock to bus with correlation_id

---

## 14. GITHUB-BASED COORDINATION (ARCHITECTURE)

**Transition Plan:** Local bus → GitHub PRs for browser agent access

### Why GitHub?
- ✅ CC/CU can access via git + GitHub API
- ✅ CG/GH can access via web browser
- ✅ Enforcement via branch protection rules
- ✅ Audit trail via git history (immutable)
- ✅ Unified source of truth for all agents

### GitHub PR as Coordination Message
```
PR Title:  [CC1] [P0] TASK: implement_github_coordination (correlation-id)
PR Body:   STATUS:ACK + plan + dependencies + outcome lock
PR Comments: Real-time updates (STATUS:IN_PROGRESS)
PR Merge:  STATUS:COMPLETE with verification artifacts
Branch Name: correlation-id (prevents replays)
```

### Phase 1 Implementation (THIS SPRINT)
- [ ] Create GitHub PR schema with SOP metadata
- [ ] Create SOP validator workflow (workflow_sop_v22_validator.yml)
- [ ] Set branch protection rules
- [ ] Map §4 5-step protocol to GitHub PR flow

### Guardrails (Phases 2-3)
1. Session identity validation (CC1 cannot merge as CC2)
2. Correlation ID uniqueness (prevent replays)
3. Outcome lock requirement (verification before merge)
4. Task duration validation (>15min flagged for delegation)
5. Heartbeat monitoring (via PR comments)

---

## 15. OPERATIONAL STATUS

- **SOP Core:** ✅ Complete (v22.0)
- **CU/CC Team Model:** ✅ Complete
- **Platform Enforcement:** ✅ CLAUDE.md, .cursorrules deployed
- **CG Review:** ⏳ AWAITING (must review SOP v13/v14/v17.2/v18 + v22)
- **GitHub Coordination:** 🔄 PHASE 1 IN PROGRESS (CC1)
- **Enforcement Layer:** ⏳ PENDING (HMAC/JWT signatures, dedup DB, timeout validation)
- **Merge to Main:** ⏳ BLOCKED (waiting CG approval)

---

**Status:** EFFECTIVE (User Override 2025-10-30) - Governance documentation deployed

**Critical Note:** This SOP defines governance RULES. Enforcement layer is SEPARATE (see P0 gaps below).
- Rules are voluntary/manual compliance without enforcement layer
- Violations can occur without detection
- GitHub enforcement via branch protection rules reduces risk significantly

**P0 ENFORCEMENT GAPS (Must implement for operational status):**
1. **Bus Message Validator** - Validate session_id, correlation_id, required fields before accepting
2. **Timeout Enforcer** - Reject Tier 1 tasks exceeding 15min
3. **Heartbeat Monitor** - Alert if 5-min heartbeat missed during 5-15min tasks
4. **Outcome Lock Validator** - Require verification command + output before marking COMPLETE
5. **Compliance Metrics** - Track adherence: outcome locks %, heartbeat %, Tier 1/2 duration limits

**Estimated effort to P0 enforcement:** 2-3 days

**P1 GITHUB COORDINATION (In parallel with enforcement):**
- Phase 1: PR schema + SOP validator (1 day)
- Phase 2: Guardrails enforcement (2 days)
- Phase 3: Agent integration (2 days)
- Phase 4: Migration + deprecation (1 day)

