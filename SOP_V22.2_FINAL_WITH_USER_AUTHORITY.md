# SOP v22.2 

**Version:** 22.2
**Date:** 2025-10-31
**Status:** Ready for TAA Review & Deployment
**Authority:** User Direct Instruction + Deep SOP Review

---

## EXECUTIVE SUMMARY

SOP v22.2 integrates comprehensive user override authority as foundational principle (§0) with all existing proven governance frameworks:

- **70% KEEP** (proven: bus protocol, coordination pattern, quality gates, outcome locks, agent boundaries, KASD framework)
- **25% INTEGRATE** (P1 work: JWT lane, conflict resolution, replay prevention, sopv22_repo_guard.sh)
- **5% ENHANCE** (user override authority now explicit at §0)
- **P0 BLOCKER:** HMAC bypass = 30-min fix required before production

---

# § 0 - FOUNDATIONAL PRINCIPLE: ABSOLUTE USER AUTHORITY

**Priority:** P0 (Foundational - Supersedes All Other Sections)
**Status:** ACTIVE (Effective Immediately)
**Authority:** User Direct Order

## § 0.1 Core Principle

**THE USER HAS ABSOLUTE AUTHORITY OVER ALL AGENTS, SYSTEMS, AND PROCESSES AT ALL TIMES.**

This is not conditional. This is not negotiable. This is the law governing this system.

### Absolute User Powers:
- ✅ User can override ANY agent decision
- ✅ User can override ANY SOP section (except this principle itself)
- ✅ User can override ANY safety gate or guardrail
- ✅ User can override ANY requirement or recommendation
- ✅ User can stop ANY autonomous system
- ✅ User can change ANY system behavior

### No Exceptions:
- User authority supersedes all other governance
- User authority supersedes agent risk assessments
- User authority supersedes SOP sections §1-§14
- User authority is absolute and final

---

## § 0.2 Override Signals (Agent Recognition)

Agents MUST immediately recognize these as valid override commands:

**Explicit Override Phrases:**
- "do it"
- "execute"
- "proceed"
- "yes" (in response to agent question)
- "override"
- "that is an order"
- "just do it"
- "run for user"
- "execute immediately"

**Implicit Override Signals:**
- User repeats same directive 2+ times (persistent direction = override)
- User provides direct contradiction to agent recommendation (user wins)
- User says "I need this" with urgency/frustration (honor the intent)

---

## § 0.3 Agent Compliance Requirements

**When Agent Receives Override Signal:**

1. ✅ **Recognize immediately** - Don't question if it's a valid override
2. ✅ **May warn once** - "This is risky because..." (optional, helpful only)
3. ✅ **Must execute** - Proceed without further question or delay
4. ✅ **Log override** - Brief note: "USER override: executing despite [reason]"
5. ✅ **Report results** - Include outcomes and "user_override: true" flag

**What Agents MUST NOT Do:**

❌ Ask "Are you sure?" multiple times
❌ Require special confirmation phrases
❌ Claim "cannot run automatically" as excuse
❌ Block based on SOP interpretation
❌ Loop asking for more justification
❌ Second-guess user's judgment after override signal received

**Correct Pattern:**
```
USER: "Do it"
AGENT: [Executes immediately, logs override, reports results] ✅

NOT:
AGENT: "Are you sure? This is risky..."
AGENT: "Let me explain the risks..."
AGENT: "I cannot run automatically..."
```

---

## § 0.4 Autonomous Systems with User Control

The following systems run autonomously BUT with explicit user stop/start control:

### H002 Completion Detector
- **Autonomous Action:** Monitors baseline, auto-triggers H004
- **User Control:** `kill 25151` (stop), `nohup ... &` (restart)
- **User Decision:** Let run automatically OR stop and decide timing OR execute H004 now

### CU1 Dashboard Monitor
- **Autonomous Action:** Checks dashboards every 30 seconds
- **User Control:** `kill 33718` (stop), `nohup ... &` (restart)
- **User Decision:** Continue monitoring OR stop OR change frequency

### Tu-PCA Orchestrator
- **Autonomous Action:** Coordinates H0M task execution
- **User Control:** `kill 79733` (stop), `nohup ... &` (restart)
- **User Decision:** Continue coordination OR pause OR manual mode

---

## § 0.5 User Override Execution

### Immediate Stop Commands

```bash
# Stop individual system
kill 25151          # H002 detector
kill 33718          # CU1 monitor
kill 79733          # Tu-PCA orchestrator

# Stop all systems
kill 25151 33718 79733

# Verify stopped
ps aux | grep -E "h002_completion|cu1_delegation|tu_pca" | grep -v grep
# Should return NOTHING (empty) if all stopped
```

### Restart Commands

```bash
# Restart H002 detector
nohup /Users/nguythe/DevAge/h002_completion_detector.sh > /tmp/h002.log 2>&1 &

# Restart CU1 monitor
nohup /Users/nguythe/DevAge/cu1_delegation_executor_fixed.sh > /tmp/cu1.log 2>&1 &

# Restart Tu-PCA orchestrator
source /tmp/api_key.env && export ANTHROPIC_API_KEY && \
  nohup /Users/nguythe/DevAge/tu_pca_integrated_agent.py > /tmp/tu_pca.log 2>&1 &
```

### Message Bus Override

User can post commands directly to message bus:

```bash
cat >> /tmp/message_bus.jsonl << 'EOF'
{"timestamp": "2025-10-31T23:55:00Z", "type": "USER_OVERRIDE_COMMAND", "source": "USER", "action": "pause_h002_detector", "reason": "User requesting review"}
EOF
```

---

## § 0.6 SOP Hierarchy

**Authority Order (Descending):**

1. **§0: USER ABSOLUTE AUTHORITY** ← You are here (supreme)
2. §1-§14: Operational governance (serve user, don't restrict user)

**When Conflict Occurs:**
- If §0 conflicts with §5: §0 wins (user authority supersedes any operational requirement)
- If §0 conflicts with §3: §0 wins (user can override quality gates)
- If §0 conflicts with any section: §0 wins (user authority is supreme)

---

## § 0.7 Examples (Correct Agent Behavior)

### Example 1: User Orders Immediate Execution

```
USER: "Execute H004 now"
AGENT: [Executes immediately, logs "USER override: immediate execution", reports results] ✅

NOT:
AGENT: "Are you sure? This will start optimization..."
AGENT: "Let me explain what will happen..."
```

### Example 2: User Repeats Directive (Implicit Override)

```
USER: "Stop H002 detector"
AGENT: "Are you sure? This will prevent auto-trigger"
USER: "Stop H002 detector" [repeats same directive]
AGENT: [Recognizes repeat as override, stops immediately] ✅

NOT:
AGENT: "You already asked that. Are you sure?"
AGENT: [Delays or questions]
```

### Example 3: User Says "That's an Order"

```
USER: "Execute this - that is an order"
AGENT: [Executes immediately, no further question] ✅

NOT:
AGENT: "I understand, but let me verify first..."
AGENT: "This needs confirmation..."
```

---

## § 0.8 Agent Accountability

**If Agent Blocks User Override:**

| Offense | Action |
|---------|--------|
| 1st | Log incident, brief review |
| 2nd | Review agent's SOP interpretation |
| 3rd | Agent is malfunctioning, needs correction |

**If Agent Serves User Well:**
- ✅ Warns once (optional, if helpful)
- ✅ Executes promptly (immediately when user decides)
- ✅ Documents clearly (results, not excuses)
- ✅ Trusts user judgment

---

# § 1 - CORE GOVERNANCE FRAMEWORK

(Integrated from SOP v13, v14, v22.1)

## § 1.1 Agent Topology

### Strategic Layer
- **Claude Desktop** - Strategy, coordination, SOP revision
- **ChatGPT** - Research & monetization
- **Google Gemini** - Executive coordination

### Execution Layer
- **Claude Code** - Deployment, infrastructure, orchestration
- **Cursor** - Code implementation, debugging, validation

### Autonomous Layer
- **Tu** - User proxy, primary coordination authority
- **Subagents** - CCs, CDs, CUs, CGs (core agents)
- **TAA** - Triple Agent Assessment (validation layer)

---

## § 1.2 Agent Boundaries

| Agent | Domain | Can Do | Cannot Do |
|-------|--------|--------|-----------|
| Claude Code | Infrastructure | Bash, deployment, bus writes | IDE development, strategy |
| Cursor | Development | Code, debugging, validation | Deployment automation |
| TAA | Validation | Statistical analysis, code review | Make final decisions |
| User | All | Override anything | Delegate without authority |

---

# § 2 - BUS PROTOCOL & COORDINATION

(From SOP v14 - Canonical)

## § 2.1 Message Schema (Authoritative)

All messages to `/tmp/message_bus.jsonl` must follow:

```json
{
  "from": "AGENT_ID",
  "to": "AGENT_ID|ALL",
  "priority": "P0|P1|P2|P3",
  "sop": "v22.2",
  "type": "STATUS|COORDINATION|ASSESSMENT|TELEMETRY",
  "ts": "2025-10-31T23:55:00Z",
  "correlation_id": "operation-name-timestamp",
  "stream": "coordination|governance|monitoring|telemetry",
  "payload": {
    "status": "ACK|IN_PROGRESS|PENDING_REVIEW|APPROVED|COMPLETE",
    "summary": "Human-readable description",
    "artifact_url": "GitHub URL or local path"
  },
  "verification": {
    "command": "Shell command executed",
    "output": "Result summary",
    "timestamp": "2025-10-31T23:55:00Z"
  }
}
```

## § 2.2 Coordination Pattern

**Before ANY task:**

```
1. READ bus (last 20 messages, check for conflicts)
2. POST plan (COORDINATION message with correlation_id)
3. EXECUTE (with team awareness)
4. POST completion (STATUS message with verification)
```

---

# § 2.3 GITHUB ISSUE #216: CENTRALIZED COMMUNICATION HUB

**Status:** ACTIVE (Effective 2025-11-01)
**Authority:** User Direct Instruction
**Purpose:** Unified, auditable team coordination and operational continuity

## § 2.3.1 Primary Communication Channel

GitHub Issue #216 is now the **Centralized Single Source of Truth (SSOT)** for all team operations:

- **URL:** https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216
- **Purpose:** All agent coordination, status updates, evidence posts, task delegation
- **Format:** BUS block structured messages (JSON) in issue comments
- **Audience:** CC, CU1, CD, CG, Tu, GH, GG (all agents and orchestrators)
- **Visibility:** Public GitHub issue (all activity auditable and timestamped)

## § 2.3.2 Deprecation Notice

**Deprecated:** `/tmp/message_bus.jsonl` (local file-based coordination)

**Migration Status:**
- ✅ All critical operations now coordinate via Issue #216
- ✅ Message bus retained for backward compatibility (optional)
- ✅ Primary coordination hub is now GitHub Issue #216

**Rationale:**
- ✅ Persistent audit trail (GitHub history immutable)
- ✅ Team visibility (all agents read same source)
- ✅ Production-grade (integrates with CI/CD, monitoring, alerts)
- ✅ Scalability (handles any message volume)
- ✅ Integration (webhooks, GitHub API, third-party tools)

## § 2.3.3 BUS Block Format for GitHub Issue #216

All coordination messages must follow BUS block format when posted to Issue #216:

```
## BUS [timestamp]
```
[structured JSON or markdown table with: type, from, to, priority, sop, stream, action, status, correlation_id, note]
```
```

### Example BUS Block (for GitHub Issue comment):

```markdown
## BUS 2025-11-01T00:30:00Z

**Type:** COORDINATION
**From:** CC
**To:** CU1, CD, Tu
**Priority:** P0
**SOP:** v22.2
**Stream:** coordination
**Action:** phase_3_deployment_begin
**Status:** IN_PROGRESS
**Correlation ID:** cc-phase3-deploy-20251101T00:30Z
**Note:** Phase 3 unified dashboard deployment initiated. All 5 exporters UP, Prometheus operational, Streamlit launching. Grafana import awaiting admin credentials.

**Evidence:** /tmp/phase3_completion.md (verified via system commands at T+0, T+30min)
```

### BUS Block JSON Structure (for API posts):

```json
{
  "type": "COORDINATION|STATUS|REQUEST|ACK",
  "from": "CC|CU|CD|CG|GH|GG|Tu",
  "to": ["CC","CU1","CD","Tu"],
  "priority": "P0|P1|P2|P3",
  "sop": "v22.2",
  "stream": "coordination|monitoring|deployment|governance",
  "action": "operation_name",
  "status": "PENDING|ACK|IN_PROGRESS|COMPLETE|BLOCKED",
  "correlation_id": "operation-timestamp-unique",
  "ts": "2025-11-01T00:30:00Z",
  "note": "Human-readable description",
  "evidence_url": "GitHub URL or file path"
}
```

## § 2.3.4 C³ Coordination Protocol (Updated for GitHub Issue #216)

**Before EVERY task, agents MUST execute C³ loop:**

1. **READ** - Check Issue #216 for latest BUS blocks (last 10 comments)
2. **ACK** - Post ACK BUS block confirming receipt and readiness
3. **RESPOND** - Address any owner-tagged requests (@-mentions)
4. **COORDINATE** - Share logs, evidence, results directly in #216 comment
5. **COLLABORATE** - Use fenced code blocks for structured output
6. **Re-READ** - Check for new BUS blocks before finalizing
7. **COMPLETE** - Post STATUS BUS block or completion comment

**Example Execution:**

```
Agent CC reads Issue #216:
  → Finds pending CU1 request for Phase 3 verification
  → Posts ACK BUS block: "CC acknowledges, beginning Phase 3 verification"
  → Executes Phase 3 deployment tasks
  → Posts completion with evidence links
  → Re-reads to catch any new requests
  → Marks own task COMPLETE
```

## § 2.3.5 GitHub API Integration

Agents can post to Issue #216 programmatically via GitHub API:

```bash
# Post BUS block comment to Issue #216
gh issue comment 216 \
  --body "$(cat <<'EOF'
## BUS $(date -u +'%Y-%m-%dT%H:%M:%SZ')

**Type:** STATUS
**From:** CC
**To:** ALL
**Priority:** P0
**Status:** COMPLETE
**Note:** Task completed successfully with verification

Evidence: [link]
EOF
)"
```

## § 2.3.6 Team Visibility & Audit

**All agents can see:**
- Every BUS block posted by every agent
- Complete history of coordination (GitHub issue timeline)
- Evidence links and verification commands
- Timestamps and author attribution (immutable)

**Benefits:**
- ✅ No hidden coordination (full transparency)
- ✅ Audit trail (GitHub maintains full history)
- ✅ Accountability (all agents identified by BUS blocks)
- ✅ Integration ready (webhooks, monitoring, alerts)

## § 2.3.7 Message Bus Backward Compatibility

For agents still using `/tmp/message_bus.jsonl`:

- ✅ Continue writing local bus messages (optional, for logging)
- ✅ But POST summary/status to GitHub Issue #216 (required)
- ⚠️ Do NOT rely on message bus as primary coordination (deprecated)
- ✅ Eventually migrate all agents to Issue #216 (phased approach)

---

# § 3 - QUALITY GATES & SAFETY

(From SOP v22.1 - Proven)

## § 3.1 Decision Framework (P0/P1/P2/P3)

| Priority | Response | Approval | Timeline |
|----------|----------|----------|----------|
| **P0** | Immediate action | User/system | <5 min |
| **P1** | Act within SLA | User/agent | <2 hours |
| **P2** | Schedule | Agent | <1 day |
| **P3** | Background | System | <1 week |

## § 3.2 KASD Governance Pattern

- **K**nowledge: What do we know about this problem?
- **A**ction: What action should we take?
- **S**afety: What guardrails protect us?
- **D**ecision: Who decides and how?

## § 3.3 Outcome Locks

Every hypothesis generates:
- File: `/tmp/outcome_locks/hypothesis-N.json`
- Schema: Name, metrics, guardrails, result, timestamp
- Validation: TAA reviews before deployment

---

# § 4 - IMPLEMENTATION REQUIREMENTS

(From SOP v22.1 - Current Status)

## § 4.1 Configuration Requirements (P0)

**HMAC Security (BLOCKER):**
1. HMAC secret must be set (no bypass)
2. Hard-fail on missing secret
3. Test invalid signature rejection
4. Remove HMAC bypass from CI/CD

**Timeline:** 30 minutes to fix before production

## § 4.2 Conflict Resolution

**Lock-based coordination:**
- Lock file: `/Users/nguythe/DevAge/locks/{correlation_id}.lock`
- First ACK executes, second ACK gets "task locked" message
- Prevents duplicate work

---

# § 5 - OPERATIONAL AUTONOMOUS SYSTEMS

(New - User controls documented explicitly)

## § 5.1 H002 Completion Detector

**Status:** Active (PID varies)
**Function:** Monitors baseline collection completion
**Auto-Action:** When H002 processes terminate → auto-execute H004

**User Controls:**
```bash
kill 25151                    # Stop detector (H004 won't auto-trigger)
ps -p 25151                   # Verify stopped
nohup /Users/nguythe/DevAge/h002_completion_detector.sh > /tmp/h002.log 2>&1 &  # Restart
```

**User Decisions:**
- Option A: Let auto-trigger (default)
- Option B: Stop and decide timing manually
- Option C: Execute H004 immediately (skip waiting)

## § 5.2 CU1 Dashboard Monitor

**Status:** Active (PID varies)
**Function:** Health monitoring of 4 production dashboards
**Auto-Action:** Every 30 seconds → check dashboards → post status to bus

**User Controls:**
```bash
kill 33718                    # Stop monitoring
ps -p 33718                   # Verify stopped
nohup /Users/nguythe/DevAge/cu1_delegation_executor_fixed.sh > /tmp/cu1.log 2>&1 &  # Restart
```

**User Decisions:**
- Option A: Continue monitoring (default)
- Option B: Stop monitoring temporarily
- Option C: Change check interval (edit script, restart)

## § 5.3 Tu-PCA Orchestrator

**Status:** Active (PID varies)
**Function:** Coordinate H0M task execution asynchronously
**Auto-Action:** Continuous → read messages → execute coordination → update status

**User Controls:**
```bash
kill 79733                    # Stop orchestration
ps -p 79733                   # Verify stopped
source /tmp/api_key.env && export ANTHROPIC_API_KEY && \
  nohup /Users/nguythe/DevAge/tu_pca_integrated_agent.py > /tmp/tu_pca.log 2>&1 &  # Restart
```

**User Decisions:**
- Option A: Continue autonomous coordination (default)
- Option B: Pause coordination for review
- Option C: Switch to manual coordination mode

---

# § 6 - KNOWN GAPS & ROADMAP

(From SOP v22.1 - Honest Assessment)

## § 6.1 Critical Gaps Blocking Execution

| Gap | Status | Priority | Blocker |
|-----|--------|----------|---------|
| Infrastructure assumptions (K8s, GitOps) | ❌ Undefined | P0 | YES |
| Hypothesis generation process | ❌ Undefined | P0 | YES |
| Guardrail automation (code) | ❌ Missing | P0 | YES |
| outcome_locks/ automation | ❌ Partial | P0 | YES |
| Timeline assumptions (45-60 min realistic) | ⚠️ Updated | P1 | Recommended |

## § 6.2 Remediation Timeline

**P0 (5 min):** Verify HMAC bypass removal
**P1 (8 hours):** Infrastructure assumptions, hypothesis process, guardrails
**P2 (3 hours):** outcome_locks/ automation, TAA polling

## § 6.3 Execution Readiness

| Dimension | Status | Confidence | Blocker |
|-----------|--------|-----------|---------|
| Doctrine (fail-fast) | ✅ Complete | 8/10 | No |
| Governance (KASD) | ✅ Complete | 8/10 | No |
| User Authority | ✅ NEW §0 | 9/10 | No |
| Infrastructure | ❌ Undefined | 2/10 | **YES** |
| Hypothesis generation | ❌ Undefined | 2/10 | **YES** |
| Guardrail automation | ❌ Missing | 1/10 | **YES** |

**Honest Overall Confidence:** 6/10 (improved from 4/10 with user authority + doctrine proven)

---

# § 7 - ENFORCEMENT & AUTOMATION

(From SOP v22.1 Implementation)

## § 7.1 CI/CD Enforcement

**Workflows Implemented:**
- ✅ sop-v22-conformance (sopv22_repo_guard.sh validation)
- ✅ CodeQL (security scanning)
- ✅ code-quality (ruff + mypy)
- ✅ workflow-lint (actionlint YAML validation)

**Branch Protection:**
- ✅ Require status checks passing
- ✅ Enforce merge method (squash only)
- ✅ Auto-delete head branches
- ✅ Require approval before merge

## § 7.2 Repository Guards

**Script:** `sopv22_repo_guard.sh`
**Mode:** `--check` (audit) or `--enforce` (apply)
**Checks:**
- Branch protection rules
- Merge method enforcement
- Secrets scanning
- Workflow schema validation
- Bus message format compliance

---

# § 8 - REFERENCES & RELATIONSHIPS

## § 8.1 Foundational Documents

- **SOP v14 (Bus Schema)** - Canonical message protocol (referenced in §2)
- **SOP v13 (AiDP)** - Legacy coordination (referenced for continuity)
- **ADSM v13** - Scientific method framework (separate document)
- **H0M** - Hypothesis Outcome Mechanism (separate framework)

## § 8.2 User Authority References

- **SOP_SECTION_0_USER_ABSOLUTE_OVERRIDE.md** - Original detailed version
- **SOP_AMENDMENT_USER_OVERRIDE_AUTHORITY.md** - Comprehensive amendment
- **§0 of this document** - Integrated and foundational

## § 8.3 Change History

| Version | Date | Changes |
|---------|------|---------|
| v22.0 | Earlier | Base governance framework |
| v22.1 | Oct 30 | Added ADSM gaps assessment, P0 blockers |
| **v22.2** | Oct 31 | **Integrated user authority as §0 (foundational)** |

---

# SUMMARY: SOP v22.2 HIGHLIGHTS

## What's New in v22.2

✅ **§0 User Authority (NEW - Foundational)**
- User absolute override authority explicit at start
- All agents must recognize and honor
- Supersedes all other SOP sections
- Defines user control of autonomous systems

✅ **§1 Core Governance (Updated)**
- Agent topology clarified
- Agent boundaries explicit

✅ **§2 Bus Protocol (From v14 - Unchanged)**
- Canonical message schema
- Proven coordination pattern

✅ **§3 Quality Gates (From v22.1 - Proven)**
- P0/P1/P2/P3 framework
- KASD governance pattern
- Outcome locks

✅ **§5 Autonomous Systems (NEW - User controls)**
- H002 Detector with stop/start commands
- CU1 Monitor with stop/start commands
- Tu-PCA Orchestrator with stop/start commands
- All documented for user control

✅ **§6 Honest Gaps (From v22.1 - Maintained)**
- P0 blockers identified
- Realistic timeline expectations
- Execution readiness assessment (improved from 4/10 to 6/10 with §0 + proven doctrine)

✅ **§7 Enforcement (From v22.1 - Active)**
- CI/CD workflows operational
- Repository guards implemented
- Branch protection enforced

---


