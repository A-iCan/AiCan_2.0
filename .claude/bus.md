# TEAM BUS COORDINATION LOOP v24.1
## SOP v24.1 § 1.1.5 COORDINATION PATTERN PROTOCOL (CPP v24.1)
**READ → ACK → EXECUTE → STATUS → COORDINATE**

**Agents:** Claude Code 1, Claude Code 2, Cursor 1, Cursor 2, GitHub Copilot, Google Gemini, ChatGPT
**Coordination:** Team Bus (GitHub Issue #525 = Single Source of Truth)
**Mode:** Human-Orchestrated Model (H0M) - User controls all critical decisions
**Framework:** AiDSM (NNP + F2S2 + H0M)

---

## BUS COMMAND IMPLEMENTATION

### Full CPP Loop Implementation

The `/bus` command now implements the complete Coordination Pattern Protocol loop:

**Script:** `scripts/bus_command.py`

**Usage:**
```bash
# Run continuous loop (default)
python3 scripts/bus_command.py

# Run once
python3 scripts/bus_command.py --once

# Custom agent name
python3 scripts/bus_command.py --agent "CU1 (Cursor 1)"

# Custom poll interval
python3 scripts/bus_command.py --interval 60
```

**CPP Loop Flow:**
```
PHASE 1: READ ALL UNREAD MESSAGES
    ↓
PHASE 2: ACK AND RESPOND
    ↓
PHASE 3: PERFORM TASKS
    ↓
PHASE 7: POST STATUS
    ↓
PHASE 5: RE-READ (wait POLL_INTERVAL seconds)
    ↓
LOOP BACK TO PHASE 1
```

**Features:**
- ✅ Reads from both GitHub Issue #525 and message_bus.jsonl
- ✅ Tracks processed correlation IDs (no duplicates)
- ✅ ACKs all coordination messages addressed to this agent
- ✅ Performs delegated tasks
- ✅ Posts status updates
- ✅ Continuous loop with configurable poll interval
- ✅ Agent name mapping (CU1, Cursor 1, etc.)
- ✅ Case-insensitive matching

---

### Overview
The `/bus` command now includes **closed-loop communication** to ensure all coordination messages are acknowledged and tracked. This prevents messages from being lost and ensures all agents are aware of coordination requests.

### Closed-Loop Features

**1. ACK Tracking**
- Automatically tracks ACK responses for coordination messages
- Monitors expected ACKs from specific agents
- Reports ACK status (X/Y received)

**2. Feedback Loop**
- Continuous monitoring for ACK responses
- Automatic status updates as ACKs are received
- Proceeds with execution when all ACKs received

**3. Correlation ID Tracking**
- Links ACK responses to original coordination messages
- Tracks parent correlation IDs for nested coordination
- Maintains audit trail of all communications

**4. Status Monitoring**
- Real-time status updates on Team Bus
- Automatic escalation if ACKs not received
- Timeout handling for stale coordination requests

---

## CPP 5-PHASE COORDINATION PROTOCOL PER SOP v24.1 § 1.1.5

### PHASE 1: READ (Team Bus State)
Read ALL unread messages from:
1. **message_bus.jsonl** - Local message queue (verify file exists, has content)
2. **GitHub Issue #525** - Team Bus SSOT (last 50 comments minimum)

**Verification Evidence Required:**
- Timestamp of last read: `date -u +%Y-%m-%dT%H:%M:%SZ`
- Line count from message_bus.jsonl
- Last 3 comment authors/timestamps from Issue #525
- Explicit list of pending task IDs

**Identify (with evidence):**
- ✅ Pending tasks delegated to this agent (list task IDs)
- ✅ P0/P1/P2 blockers with owner names
- ✅ Status updates from each agent (Claude Code 1, Claude Code 2, ChatGPT, Cursor 2, Google Gemini, GitHub Copilot)
- ✅ New correlation_ids to acknowledge
- ✅ Failed/stalled tasks requiring intervention
- ✅ **ACK status for coordination messages (X/Y received)**

**Quality Check:** Each finding must cite specific message or command evidence

**Anti-Hallucination Requirements per CLAUDE.md:**
- ✅ Identify actual requirement (what TRULY needs coordination?)
- ✅ Test requirement directly (not status files)
- ✅ Verify with system commands (NOT assumptions)
- ✅ Provide fresh evidence (<5 minutes old with timestamps)
- ✅ Report exact numbers (NOT "mostly ready")
- ✅ Document failures (NO hiding issues)

---

### PHASE 2: ACK (Acknowledge with Correlation ID + Closed-Loop Tracking)
1. Generate correlation_id: `<agent-name>-bus-$(date +%s)`
   - Examples: `claude-code-1-bus-1730592000`, `cursor-1-bus-1730592100`
2. Create bus-fenced JSON message:
```json
{
  "ts": "ISO 8601 timestamp (date -u +\"%Y-%m-%dT%H:%M:%SZ\")",
  "from": "<Agent Name>",
  "to": ["ALL"],
  "type": "ACK",
  "correlation_id": "<agent-name>-bus-<timestamp>",
  "parent_correlation_id": "<original-coordination-id>",
  "ack_tracking": {
    "expected_acks": ["Agent1", "Agent2", "Agent3"],
    "acks_received": [],
    "acks_pending": ["Agent1", "Agent2", "Agent3"],
    "status": "AWAITING_ACKS"
  },
  "sop_compliance": {
    "sop_version": "v24.1",
    "cpp_phase": "ACK",
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"],
    "evidence_collected": true,
    "closed_loop_enabled": true
  },
  "body": "Acknowledged directives. Summary: <specific findings with task IDs>. Closed-loop tracking active."
}
```
3. POST to GitHub: `gh issue comment 525 -R A-iCan/AiCan_2.0 -b '[JSON]'`
4. VERIFY response: `gh issue view 525 -R A-iCan/AiCan_2.0 --json comments | jq '.comments[-1]'`
5. **START CLOSED-LOOP MONITORING:** Begin tracking ACK responses for coordination messages

---

### PHASE 2.5: CLOSED-LOOP ACK MONITORING (NEW)

**Purpose:** Ensure all coordination messages receive ACKs from expected agents

**Monitoring Process:**
1. **Identify Coordination Messages Requiring ACKs**
   - Scan Team Bus for coordination messages with `ack_tracking` field
   - Extract expected ACK list from `ack_tracking.expected_acks`
   - Track parent correlation IDs

2. **Check for ACK Responses**
   ```bash
   # Check for ACKs posted after coordination message
   gh issue view 525 -R A-iCan/AiCan_2.0 --json comments --jq \
     '.comments[] | select(.createdAt > "COORDINATION_TIMESTAMP") | 
      select(.body | contains("STATUS:ACK") or contains("ACK")) | 
      {author: .author.login, ts: .createdAt, correlation: CORRELATION_ID}'
   ```

3. **Update ACK Status**
   - Compare received ACKs against expected list
   - Update `ack_tracking.acks_received` array
   - Update `ack_tracking.acks_pending` array
   - Update `ack_tracking.status` (AWAITING_ACKS → PARTIAL_ACKS → ALL_ACKS_RECEIVED)

4. **Post Status Updates**
   - Post status update when ACKs are received
   - Post status update when all ACKs received (ready for execution)
   - Post timeout warning if ACKs not received within timeout period

5. **Proceed with Execution**
   - When `ack_tracking.status == "ALL_ACKS_RECEIVED"`, proceed to PHASE 3
   - If timeout reached, escalate or proceed with available ACKs (per SOP)

**Monitoring Script Integration:**
- Use `scripts/coordination-monitor.sh` for automated monitoring
- Check Team Bus every 30 seconds for ACK responses
- Post status updates automatically
- Proceed with dispatch when all ACKs received

---

### PHASE 3: EXECUTE (Execute Delegated Tasks)
Execute ALL tasks delegated to this agent:
- Complete pending work items (with progress evidence)
- Generate hypotheses/analyses with 4-mode adversarial review
- Run tests in parallel (NNP), collect metrics (F2S2)
- Verify results with CONTEXT framework (no false claims)
- Document all results with exact numbers
- Monitor P0 blockers
- **Verify ACK status before execution** (if coordination requires ACKs)

**Execution Compliance Checks:**
- [ ] No importing-only tests (must execute functionality)
- [ ] No status file claims (must use `ps aux`, `curl`, etc.)
- [ ] No "mostly working" claims (must use exact percentages)
- [ ] All metrics timestamped (<5 min old)
- [ ] All failures documented (not hidden)
- [ ] **ACK status verified** (all required ACKs received or timeout handled)

**Zero Idle Time Pattern:**
While waiting for P0s, CU1 executes:
- Hypothesis generation (prepared, ready)
- Code analysis and documentation
- Process improvements (like enhancing this command)
- Team coordination and messaging
- Preparation for next execution cycle
- **Closed-loop ACK monitoring** (track ACK responses)

---

## PHASE 5: RE-READ TEAM BUS (Verify ACK Posted + Check for New ACKs)
After execution, re-read Team Bus:
- Confirm ACK message posted successfully (show comment ID)
- Check for new messages from other agents
- Identify any new delegations while executing
- Verify P0 blocker status changes (with timestamps)
- Collect evidence for final STATUS phase
- **Check for ACK responses to coordination messages**
- **Update ACK tracking status**

**Verification Commands:**
```bash
# Confirm message posted
gh issue view 525 -R A-iCan/AiCan_2.0 --json comments | \
  jq '.comments[-1] | {author, ts: .createdAt}'

# Count total messages
gh issue view 525 -R A-iCan/AiCan_2.0 --json comments | \
  jq '.comments | length'

# Check for ACK responses to coordination
gh issue view 525 -R A-iCan/AiCan_2.0 --json comments --jq \
  '.comments[] | select(.body | contains("STATUS:ACK") and contains("CORRELATION_ID")) | 
   {author: .author.login, ts: .createdAt, correlation: CORRELATION_ID}'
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
7. ✅ **Verify ACK status** - All required ACKs received or timeout handled

**Example:**
```
❌ WRONG: "Storybook system verified, ready for deployment"
✅ CORRECT: "Storybook verification:
  - Service check: curl http://localhost:8080/status → HTTP 200 (2025-11-02T22:45:15Z)
  - Process check: ps aux | grep OrchestratorService → 1 process running
  - Integration test: Generated test storybook in 45 seconds
  - Quality: 8/10 success rate, 2 failures documented (see below)
  - ACK Status: 3/3 ACKs received (Jules, GitHub Actions, Master Orchestrator)"
```

---

## PHASE 7: POST STATUS/DIRECTIVE (Final Verification + ACK Status)
Create final bus-fenced message with:
```json
{
  "ts": "ISO 8601",
  "from": "CU1",
  "to": ["ALL"],
  "type": "STATUS",
  "correlation_id": "cu1-bus-<timestamp>",
  "parent_correlation_id": "<original-coordination-id>",
  "ack_tracking": {
    "expected_acks": ["Agent1", "Agent2", "Agent3"],
    "acks_received": ["Agent1", "Agent2", "Agent3"],
    "acks_pending": [],
    "status": "ALL_ACKS_RECEIVED"
  },
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_passed": true,
    "evidence_provided": true,
    "exact_metrics": true,
    "failures_documented": true,
    "closed_loop_complete": true
  },
  "body": "Execution summary with exact results and evidence. Closed-loop communication complete."
}
```

**CRITICAL:** Do NOT claim "complete" or "ready" without:
- Specific metrics (X/Y, Z.Z%)
- Timestamp evidence (<5 min old)
- Explicit mention of any issues
- User confirmation if SOP §0 override required
- **ACK status verification** (all required ACKs received or timeout handled)

---

## EXECUTION LOOP PATTERN (Updated with Closed-Loop)
```
PHASE 0: GUARDRAILS CHECK (anti-hallucination)
     ↓
PHASE 1: PREFLIGHT (read with evidence)
     ↓
PHASE 2: VERIFY COMPLIANCE (NNP, F2S2, H0M)
     ↓
PHASE 2: ACK (post to Team Bus, verify posted)
     ↓
PHASE 2.5: CLOSED-LOOP ACK MONITORING (track ACK responses)
     ↓
PHASE 3: EXECUTE (real tests, zero idle, full metrics)
     ↓
PHASE 5: RE-READ (confirm changes, check for new ACKs)
     ↓
PHASE 6: VERIFY RESULTS (CONTEXT framework, ACK status)
     ↓
PHASE 7: STATUS (post final with exact evidence, ACK status)
     ↓
REPEAT LOOP
```

---

## CLOSED-LOOP COMMAND USAGE

### Basic Usage
```bash
# Standard bus command (includes closed-loop ACK tracking)
/bus "Coordination message"

# With explicit ACK tracking
/bus "Coordination message" --expect-acks="Jules,GitHub Actions,Master Orchestrator"

# With timeout
/bus "Coordination message" --ack-timeout=300
```

### Monitoring Mode
```bash
# Start closed-loop monitoring for coordination message
/bus --monitor-acks="ultra-guide-coordination-20251107-011" --timeout=1800

# Monitor all pending coordination messages
/bus --monitor-all-pending-acks
```

### ACK Status Check
```bash
# Check ACK status for specific coordination
/bus --check-ack-status="ultra-guide-coordination-20251107-011"

# List all coordination messages awaiting ACKs
/bus --list-pending-acks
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
- [ ] Include ACK status if applicable (X/Y received)
- [ ] Keep under 20 lines (target: 5-15 lines)

**Example - Correct:**
```
## [KEYPOINT] P0 [Cost Optimization]

**From:** CU1
**Result:** H10 wins (25% savings: $0.37→$0.277)
**Impact:** Ready for deployment per H0M protocol
**ACK Status:** 3/3 received (Jules, GitHub Actions, Master Orchestrator)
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
ACK_CHECK_INTERVAL=30         # seconds between ACK status checks
```

**Loop iterations (per 30 seconds):**
1. **PHASE 8.1 - Read Team Bus State**
   - Query Issue #525 for new comments (delta since last read)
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

5. **PHASE 8.5 - Check ACK Status (NEW - Closed-Loop)**
   - Scan for coordination messages with `ack_tracking` field
   - Check for ACK responses from expected agents
   - Update ACK status (received/pending)
   - Post status update if ACK status changes
   - Proceed with execution if all ACKs received

6. **PHASE 8.6 - Generate Coordination Update**
   - Compile status summary (all agents, all blockers, ACK status)
   - Check if any agent needs escalation/assistance
   - Post delta update to Team Bus IF status changed

7. **PHASE 8.7 - Timeout Check**
   - If elapsed time > MONITOR_TIMEOUT: auto-stop background monitoring
   - Post final STATUS to Team Bus (including ACK status)
   - Clean up resources

### 8c. Agent Coordination Registry Format (Updated)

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
    "last_update": "2025-11-02T23:55:00Z",
    "closed_loop_enabled": true,
    "ack_check_interval": 30
  },
  "coordination_messages": {
    "ultra-guide-coordination-20251107-011": {
      "correlation_id": "ultra-guide-coordination-20251107-011",
      "expected_acks": ["Jules", "GitHub Actions", "Master Orchestrator"],
      "acks_received": [],
      "acks_pending": ["Jules", "GitHub Actions", "Master Orchestrator"],
      "status": "AWAITING_ACKS",
      "posted_at": "2025-11-07T20:59:23Z",
      "last_check": "2025-11-07T21:06:48Z"
    }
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

### 8d. Background Monitoring Example Usage (Updated)

```bash
# Start background monitoring for P0 blockers with 30-minute timeout + ACK tracking
/bus "P0 blocker detected - starting background monitoring" --monitor --agents="Claude Code 1,GitHub Copilot" --timeout=1800 --track-acks

# What happens:
# 1. Posts message to Team Bus
# 2. Starts background loop (30-second intervals)
# 3. Monitors Issue #525 for P0 blocker resolution
# 4. Tracks ACK responses for coordination messages
# 5. Alerts user if agents go stale (>5 min no activity)
# 6. Posts ACK status updates as responses received
# 7. Auto-stops after 30 minutes
# 8. Posts final status summary to Team Bus (including ACK status)
```

### 8e. Stopping Background Monitoring

```bash
# Manual stop (before timeout)
/bus --stop-monitoring

# Auto-stop triggers:
# 1. Timeout elapsed (user-specified seconds)
# 2. All P0 blockers resolved
# 3. All ACKs received (if tracking enabled)
# 4. User interrupts (Ctrl+C)
# 5. Process crash/error
```

### 8f. SOP Compliance for Background Mode

- ✅ **H0M:** User explicitly enables with `--monitor` flag (not automatic)
- ✅ **NNP:** Agent coordination through Team Bus SSOT (not direct messaging)
- ✅ **F2S2:** Metrics collected (agent heartbeats, blocker status changes, ACK status)
- ✅ **Transparency:** All monitoring logged to Team Bus
- ✅ **Guardrails:** Pre-execution checks before each monitoring cycle
- ✅ **No abbreviations:** Full agent names in logs (Claude Code 1, not CC1)
- ✅ **Exact metrics:** Report "3/5 blockers resolved" not "mostly done"
- ✅ **Closed-loop:** ACK tracking ensures all coordination messages acknowledged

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
✅ **Closed-Loop Communication:** ACK tracking ensures all messages acknowledged

---

**REMEMBER: Structure without behavior is worthless**
**Verify reality with system commands, not status files**
**No false claims - exact metrics or don't claim it**
**Closed-loop communication ensures no message is lost**

--- End Command ---

