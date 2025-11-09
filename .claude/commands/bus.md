---
allowed-tools: [Bash(gh issue*)]
argument-hint: [message] [--monitor] [--agents=CC1,CU1,GH] [--timeout=3600]
description: 100% SOP-Compliant Team Bus Loop with Real-Time Multi-Agent Coordination (C³ + Guardrails + AiDSM + H0M) via Issue #216
---

# TEAM BUS COORDINATION LOOP v3.0
## 100% SOP COMPLIANCE (C³ Protocol + Guardrails + AiDSM + H0M Multi-Agent Coordination)
**PREFLIGHT → VERIFY GUARDRAILS → ACK → EXECUTE → RE-READ → VERIFY → STATUS → BACKGROUND_MONITOR**

**Agents:** All agents (Claude Code 1, Claude Code 2, Cursor 1, Cursor 2, GitHub Copilot, Google Gemini, Claude Generator)
**Coordination:** Team Bus (Single Source of Truth) + Agent Registry + Event-Driven Monitoring
**Mode:** Human-Orchestrated Model (H0M) - User controls all critical decisions

---

## CRITICAL PRE-FLIGHT: VERIFY SOP COMPLIANCE ✅

### PHASE 0: GUARDRAILS & ANTI-HALLUCINATION CHECK
Before ANY coordination action, verify per CLAUDE.md (§ 3.4 CONTEXT Framework):

**Quality Gate Checklist:**
- [ ] Identify actual requirement (what TRULY needs coordination?)
- [ ] Test requirement directly (not status files)
- [ ] Verify with system commands (NOT assumptions)
- [ ] Provide fresh evidence (<5 minutes old with timestamps)
- [ ] Report exact numbers (NOT "mostly ready")
- [ ] Document failures (NO hiding issues)

**Forbidden Claims (Never make these):**
- ❌ "Team Bus is flowing" (no verification of actual messages)
- ❌ "Coordination working" (not tested end-to-end)
- ❌ "All agents synced" (not verified with real data)
- ❌ "System ready" (without user confirmation per SOP v22.2 §0)

**Mandatory Verification Commands:**
```bash
# 1. Verify GitHub connection
gh auth status
# Must return: "✓ Authenticated" or explicit auth error (not assumed)

# 2. Verify Issue #216 is accessible
gh issue view 216 -R teano-uTTu-9788/AiCan_2.0 --json comments
# Must return: actual comments (NOT file existence or assumed state)

# 3. Verify message_bus.jsonl exists and has content
test -f message_bus.jsonl && wc -l < message_bus.jsonl
# Must return: actual line count (NOT "probably has data")
```

---

## PHASE 1: PREFLIGHT (READ SSOT)
Read ALL unread messages from:
1. **message_bus.jsonl** - Local message queue (verify file exists, has content)
2. **GitHub Issue #216** - Team Bus SSOT (last 50 comments minimum)

**Verification Evidence Required:**
- Timestamp of last read: `date -u +%Y-%m-%dT%H:%M:%SZ`
- Line count from message_bus.jsonl
- Last 3 comment authors/timestamps from Issue #216
- Explicit list of pending task IDs

**Identify (with evidence):**
- ✅ Pending tasks delegated to CU1 (list task IDs)
- ✅ P0/P1/P2 blockers with owner names
- ✅ Status updates from each agent (CC1, CC2, CG, CU2, GG, CD)
- ✅ New correlation_ids to acknowledge
- ✅ Failed/stalled tasks requiring intervention

**Quality Check:** Each finding must cite specific message or command evidence

---

## PHASE 2: VERIFY GUARDRAILS & AiDSM COMPLIANCE
**Framework Check per SOP v22.2:**

### 2a. NNP Check (Neural Network Parallel)
- Verify all parallel hypotheses are isolated (git worktrees or containers)
- No shared state between concurrent tests
- Evidence: `git worktree list` shows active worktrees

### 2b. F2S2 Check (Feedback-Sensitive Statistical Science)
- All metrics collected with timestamps
- Statistical tests applied (n >= 3 minimum)
- Feedback loops: earlier results inform next iteration
- Evidence: Results show improvement trend with statistical confidence

### 2c. H0M Check (Human-Orchestrated Model)
- All autonomous decisions are transparent on Team Bus
- User (T1 Director) has visibility of all actions
- Critical decisions await user confirmation per SOP §0
- Evidence: Every major action has corresponding Team Bus message

### Pre-flight Hook Check
- Resource guards activated: `python3 ./.claude/hooks/resource_guard.py`
- Validators running: `./.claude/hooks/p1_full_validator_hook.sh`
- Monitoring active: `~/.claude/hooks/orchestrator_monitor.sh`

**If any guardrail fails:**
- IFF: Request user manual intervention via `/verify` command
- Do NOT proceed until guardrails green

---

## PHASE 3: ACKNOWLEDGE (ACK with correlation_id)
1. Generate correlation_id: `cu1-bus-$(date +%s)`
2. Create bus-fenced JSON message:
```json
{
  "ts": "ISO 8601 timestamp",
  "from": "CU1",
  "to": ["ALL"],
  "type": "ACK",
  "correlation_id": "cu1-bus-<timestamp>",
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"],
    "evidence_collected": true
  },
  "body": "Preflight summary with specific findings"
}
```
3. POST to GitHub: `gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 -b '[JSON]'`
4. VERIFY response: `gh issue view 216 -R ... --json comments` (confirm posted)

---

## PHASE 4: EXECUTE (No Idle Time, Full Compliance)
Execute ALL tasks delegated to CU1:
- Complete pending work items (with progress evidence)
- Generate hypotheses/analyses with 4-mode adversarial review
- Run tests in parallel (NNP), collect metrics (F2S2)
- Verify results with CONTEXT framework (no false claims)
- Document all results with exact numbers
- Monitor P0 blockers

**Execution Compliance Checks:**
- [ ] No importing-only tests (must execute functionality)
- [ ] No status file claims (must use `ps aux`, `curl`, etc.)
- [ ] No "mostly working" claims (must use exact percentages)
- [ ] All metrics timestamped (<5 min old)
- [ ] All failures documented (not hidden)

**Zero Idle Time Pattern:**
While waiting for P0s, CU1 executes:
- Hypothesis generation (prepared, ready)
- Code analysis and documentation
- Process improvements (like enhancing this command)
- Team coordination and messaging
- Preparation for next execution cycle

---

## PHASE 5: RE-READ TEAM BUS (Verify ACK Posted)
After execution, re-read Team Bus:
- Confirm ACK message posted successfully (show comment ID)
- Check for new messages from other agents
- Identify any new delegations while executing
- Verify P0 blocker status changes (with timestamps)
- Collect evidence for final STATUS phase

**Verification Commands:**
```bash
# Confirm message posted
gh issue view 216 -R teano-uTTu-9788/AiCan_2.0 --json comments | \
  jq '.comments[-1] | {author, ts: .createdAt}'

# Count total messages
gh issue view 216 -R teano-uTTu-9788/AiCan_2.0 --json comments | \
  jq '.comments | length'
```

---

## PHASE 6: VERIFY EXECUTION RESULTS (CONTEXT Framework)
**Before posting STATUS, verify per CLAUDE.md anti-hallucination protocol:**

**For each completed task:**
1. ✅ **Identify actual requirement** - What was the goal?
2. ✅ **Test requirement directly** - Not structure, functionality
3. ✅ **Verify with system commands** - `ps aux`, `curl`, real tests
4. ✅ **Provide fresh evidence** - Timestamps, command output
5. ✅ **Report exact numbers** - "8/10 hypotheses passed" NOT "mostly ready"
6. ✅ **Document failures** - If 2/10 failed, show which and why

**Example:**
```
❌ WRONG: "Storybook system verified, ready for deployment"
✅ CORRECT: "Storybook verification:
  - Service check: curl http://localhost:8080/status → HTTP 200 (2025-11-02T22:45:15Z)
  - Process check: ps aux | grep OrchestratorService → 1 process running
  - Integration test: Generated test storybook in 45 seconds
  - Quality: 8/10 success rate, 2 failures documented (see below)"
```

---

## PHASE 7: POST STATUS/DIRECTIVE (Final Verification)
Create final bus-fenced message with:
```json
{
  "ts": "ISO 8601",
  "from": "CU1",
  "to": ["ALL"],
  "type": "STATUS",
  "correlation_id": "cu1-bus-<timestamp>",
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_passed": true,
    "evidence_provided": true,
    "exact_metrics": true,
    "failures_documented": true
  },
  "body": "Execution summary with exact results and evidence"
}
```

**CRITICAL:** Do NOT claim "complete" or "ready" without:
- Specific metrics (X/Y, Z.Z%)
- Timestamp evidence (<5 min old)
- Explicit mention of any issues
- User confirmation if SOP §0 override required

---

## EXECUTION LOOP PATTERN
```
PHASE 0: GUARDRAILS CHECK (anti-hallucination)
     ↓
PHASE 1: PREFLIGHT (read with evidence)
     ↓
PHASE 2: VERIFY COMPLIANCE (NNP, F2S2, H0M)
     ↓
PHASE 3: ACK (post to Team Bus, verify posted)
     ↓
PHASE 4: EXECUTE (real tests, zero idle, full metrics)
     ↓
PHASE 5: RE-READ (confirm changes)
     ↓
PHASE 6: VERIFY RESULTS (CONTEXT framework)
     ↓
PHASE 7: STATUS (post final with exact evidence)
     ↓
REPEAT LOOP
```

---

## KITTY CONVERSATION GUARDRAILS (CC Agents Only)

**Purpose:** Reduce "auto-compact" by posting KEYPOINTS ONLY to Kitty conversations

**Mandatory for all CC agent messages:**
- [ ] Include `[KEYPOINT]` tag at start
- [ ] NO code implementation details (link to file instead)
- [ ] NO full output (summarize to 1-2 lines)
- [ ] NO error stack traces (ERROR SUMMARY only)
- [ ] NO loop iterations (FINAL RESULT only)
- [ ] Include impact statement (why it matters)
- [ ] Include correlation_id (for tracking)
- [ ] Keep under 20 lines (target: 5-15 lines)

**Example - Correct:**
```
## [KEYPOINT] P0 [Cost Optimization]

**From:** CU1
**Result:** H10 wins (25% savings: $0.37→$0.277)
**Impact:** Ready for deployment per H0M protocol
**Next:** PHASE 3 awaits user decision (A/B/C)
**Evidence:** Correlation: cu1-cost-opt-1762124515
```

**Example - Wrong (DON'T DO):**
```
Found 1194 comments on Team Bus.
Executing 47 bash parameters with timeouts.
Line 342 error: subprocess timeout [50 line stack trace].
Full implementation code follows...
```

See: `/Users/nguythe/DevAge/.claude/kitty_conversation_guardrails.md` for full details.

---

## PHASE 8: BACKGROUND MONITORING (Multi-Agent Real-Time Coordination)

**ONLY IF `--monitor` flag specified:** `/bus "message" --monitor --agents=CC1,CU1,GH`

### 8a. Initialize Agent Registry
Before background monitoring starts, verify all participating agents:

```bash
# Each agent must register capability and availability
/bus --register "Claude Code 1" "code_review,documentation,team_coordination"
/bus --register "Cursor 1" "execution,testing,monitoring"
/bus --register "GitHub Copilot" "coding,debugging,optimization"
/bus --register "Google Gemini" "analysis,strategy,oversight"
```

Agent registry location: `/tmp/team_bus_agent_registry.json`
- Tracks: Agent name, capabilities, last heartbeat, status
- Updated: On every /bus execution
- Checked: Before background monitoring starts

### 8b. Continuous Monitoring Loop (30-second intervals)
If `--monitor` flag set, start background loop:

```bash
# Loop configuration
MONITOR_INTERVAL=30           # seconds between Team Bus reads
MONITOR_TIMEOUT=${TIMEOUT}    # user-specified timeout (default 3600 = 1 hour)
MONITORING_AGENTS=${AGENTS}   # comma-separated list (CC1,CU1,GH)
```

**Loop iterations (per 30 seconds):**
1. **PHASE 8.1 - Read Team Bus State**
   - Query Issue #216 for new comments (delta since last read)
   - Record timestamp of last comment
   - Extract: message count, recent agents, blocker status

2. **PHASE 8.2 - Check Agent Heartbeats**
   - For each monitoring agent, check last activity on Team Bus
   - If no activity > 5 minutes: flag as STALE
   - If no activity > 15 minutes: alert user (requires IFF decision)

3. **PHASE 8.3 - Detect P0/P1 Blocker Status**
   - Scan for P0 blocker messages (keywords: "BLOCKED", "MERGE_COMPLETE", "CODE_PATCH")
   - Track status of each blocker
   - Alert if blocker status changes (escalation, completion)

4. **PHASE 8.4 - Identify Action Items**
   - Parse Team Bus for new directives/tasks
   - Match assigned agents against MONITORING_AGENTS list
   - Flag unaddressed assignments (>10 minutes old with no acknowledgment)

5. **PHASE 8.5 - Generate Coordination Update**
   - Compile status summary (all agents, all blockers)
   - Check if any agent needs escalation/assistance
   - Post delta update to Team Bus IF status changed

6. **PHASE 8.6 - Timeout Check**
   - If elapsed time > MONITOR_TIMEOUT: auto-stop background monitoring
   - Post final STATUS to Team Bus
   - Clean up resources

### 8c. Agent Coordination Registry Format

```json
{
  "timestamp": "2025-11-02T23:55:00Z",
  "background_monitoring": {
    "enabled": true,
    "interval_seconds": 30,
    "timeout_seconds": 3600,
    "monitoring_agents": ["Claude Code 1", "Cursor 1", "GitHub Copilot"],
    "started_at": "2025-11-02T23:55:00Z",
    "loop_count": 0,
    "last_update": "2025-11-02T23:55:00Z"
  },
  "agents": {
    "Claude Code 1": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-02T23:54:50Z",
      "last_team_bus_activity": "2025-11-02T23:54:50Z",
      "capabilities": ["code_review", "documentation", "team_coordination"],
      "assigned_tasks": ["P0_TASK_1"],
      "stale": false
    },
    "Cursor 1": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-02T23:54:48Z",
      "last_team_bus_activity": "2025-11-02T23:54:45Z",
      "capabilities": ["execution", "testing", "monitoring"],
      "assigned_tasks": ["P0_MONITOR"],
      "stale": false
    },
    "GitHub Copilot": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-02T23:54:52Z",
      "last_team_bus_activity": "2025-11-02T23:54:52Z",
      "capabilities": ["coding", "debugging", "optimization"],
      "assigned_tasks": ["P0_DEBUG_RENDER"],
      "stale": false
    }
  },
  "blockers": {
    "P0_MERGE_API_FIX": {
      "correlation_id": "gg-p0-merge-api-fix-20251102T2345Z",
      "assigned_to": "Claude Code 2",
      "status": "IN_PROGRESS",
      "posted_at": "2025-11-02T23:45:00Z",
      "last_status_update": "2025-11-02T23:54:50Z",
      "minutes_elapsed": 10,
      "resolved": false
    },
    "P0_DEBUG_RENDER": {
      "correlation_id": "gg-p0-debug-render-fix-20251102T2345Z",
      "assigned_to": "GitHub Copilot",
      "status": "IN_PROGRESS",
      "posted_at": "2025-11-02T23:45:05Z",
      "last_status_update": null,
      "minutes_elapsed": 10,
      "resolved": false
    }
  }
}
```

### 8d. Background Monitoring Example Usage

```bash
# Start background monitoring for P0 blockers with 30-minute timeout
/bus "P0 blocker detected - starting background monitoring" --monitor --agents="Claude Code 1,GitHub Copilot" --timeout=1800

# What happens:
# 1. Posts message to Team Bus
# 2. Starts background loop (30-second intervals)
# 3. Monitors Issue #216 for P0 blocker resolution
# 4. Alerts user if agents go stale (>5 min no activity)
# 5. Auto-stops after 30 minutes
# 6. Posts final status summary to Team Bus
```

### 8e. Stopping Background Monitoring

```bash
# Manual stop (before timeout)
/bus --stop-monitoring

# Auto-stop triggers:
# 1. Timeout elapsed (user-specified seconds)
# 2. All P0 blockers resolved
# 3. User interrupts (Ctrl+C)
# 4. Process crash/error
```

### 8f. SOP Compliance for Background Mode

- ✅ **H0M:** User explicitly enables with `--monitor` flag (not automatic)
- ✅ **NNP:** Agent coordination through Team Bus SSOT (not direct messaging)
- ✅ **F2S2:** Metrics collected (agent heartbeats, blocker status changes)
- ✅ **Transparency:** All monitoring logged to Team Bus
- ✅ **Guardrails:** Pre-execution checks before each monitoring cycle
- ✅ **No abbreviations:** Full agent names in logs (Claude Code 1, not CC1)
- ✅ **Exact metrics:** Report "3/5 blockers resolved" not "mostly done"

---

## 100% SOP COMPLIANCE SUMMARY
✅ **C³ Protocol:** Clear (JSON), Coordinate (transparent), Confirm (verified)
✅ **CONTEXT Framework:** Anti-hallucination checks at every phase
✅ **AiDSM Frameworks:** NNP, F2S2, H0M compliance verified
✅ **Guardrails:** Pre-execution checks, resource guards, validators active
✅ **Hooks:** Pre-tool and post-tool validation engaged
✅ **IFF Protocol:** User confirmation required for critical decisions
✅ **Evidence-Based:** All claims backed by command output and timestamps
✅ **Zero Idle:** Continuous work while waiting for blockers
✅ **Team Transparent:** Every action visible on Team Bus SSOT
✅ **Kitty Conversations:** [KEYPOINT] format to prevent auto-compact

---

**REMEMBER: Structure without behavior is worthless**
**Verify reality with system commands, not status files**
**No false claims - exact metrics or don't claim it**
