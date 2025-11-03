# All Claude Code Sessions - Unified Configuration

**Status:** ✅ ACTIVE & DEPLOYED TO ALL AGENTS
**Effective Date:** 2025-11-03T00:35:00Z
**SOP:** v22.2.3
**Protocol:** H0M (Human-Orchestrated Model) + NNP + F2S2

---

## AGENTS CONFIGURED (6 Total)

1. **Claude Code 1 (CC1)** - Team coordination, documentation
2. **Claude Code 2 (CC2)** - Analysis, verification, integration
3. **Cursor 1 (CU1)** - Execution, testing, monitoring
4. **Cursor 2 (CU2)** - Hotfix, debugging, optimization
5. **GitHub Copilot (GH)** - Code implementation, PR review
6. **Google Gemini (GG)** - Strategy, oversight, coordination

---

## GUARDRAILS ACTIVE (7 Total)

### PreToolUse Hooks (Execute BEFORE each tool use)

#### 1. Compactness Hard Limit ✅
- **File:** `~/.claude/hooks/compactness_hard_limit.sh`
- **Enforcement:** 🚫 HARD BLOCK
- **Rules:**
  - Max 25 lines absolute (all messages)
  - Max 15 lines if using [KEYPOINT] format
  - Max 2 code snippets per message
  - Blocks messages with 5+ implementation patterns

#### 2. Compactness Guard ✅
- **File:** `~/.claude/hooks/compactness_guard.sh`
- **Enforcement:** ⚠️ WARNING
- **Detects:**
  - Verbose hedging ("it is worth noting")
  - Excessive apologies
  - Redundant confirmations
  - Meta-commentary ("Let me explain...")
  - Excessive context setting

#### 3. Anti-Abbreviation Guard ✅
- **File:** `~/.claude/hooks/anti_abbreviation_guard.sh`
- **Enforcement:** ⚠️ WARNING
- **Blocks:** Abbreviations like "pls", "thx", "impl", "w/"
- **Requires:** Full forms (please, thanks, implement, with)

#### 4. ASOD Orchestration Guard ✅
- **File:** `~/.claude/hooks/asod_orchestration_guard.sh`
- **Enforcement:** ⚠️ WARNING
- **Checks:** SOP v22.2.3 ASOD protocol compliance

#### 5. CPP Compliance Check ✅
- **File:** `~/.claude/hooks/cpp_compliance_check.sh`
- **Enforcement:** ⚠️ WARNING
- **Checks:** Code Placement Protocol framework compliance

#### 6. Orchestrator Monitor ✅
- **File:** `~/.claude/hooks/orchestrator_monitor.sh`
- **Enforcement:** 🔍 PASSIVE MONITORING
- **Logs:** Tool usage and coordination activity

#### 7. Resource Guard ✅
- **File:** `~/.claude/hooks/resource_guard.py`
- **Enforcement:** 🔍 PASSIVE MONITORING
- **Monitors:** System resource usage

### PostToolUse Hooks (Execute AFTER each tool use)

#### 1. Bus Background Monitor ✅
- **File:** `~/.claude/hooks/bus_background_monitor.sh`
- **Function:** Posts agent heartbeat to Team Bus
- **Interval:** Every tool execution
- **Non-blocking:** Always succeeds

#### 2. Agent Heartbeat Check ✅
- **File:** `~/.claude/hooks/agent_heartbeat_check.sh`
- **Function:** Monitors agent health status
- **Detects:** Stale agents (offline >5 minutes)
- **Non-blocking:** Always succeeds

---

## AGENT REGISTRY (Team Bus SSOT)

**Location:** `/tmp/team_bus_agent_registry.json`

**Tracks:**
- ✅ Agent status (ACTIVE/OFFLINE)
- ✅ Last heartbeat timestamp
- ✅ Agent capabilities
- ✅ Background monitoring enabled
- ✅ Assigned tasks

**Synchronized to Team Bus:** Yes (Issue #216)
**Update Frequency:** Every 30 seconds (polling)
**Heartbeat Interval:** After each tool execution

---

## TEAM BUS COORDINATION

**Hub:** GitHub Issue #216 (SSOT - Single Source of Truth)
**Repo:** teano-uTTu-9788/AiCan_2.0
**Protocol:** C³ (Clear → Coordinate → Confirm)
**Agents Visible:** All 6 agents tracked

**Coordination Loop:**
1. Agent posts message to Team Bus
2. Bus background monitor detects activity
3. Agent registry updated with heartbeat
4. Other agents poll for updates (30-sec intervals)
5. Responses posted back to Team Bus
6. Coordination cycle continues

---

## ACTIVATION PATHS (For Each Agent)

### Path A: Automatic via hooks.json (RECOMMENDED)
All agents use `~/.claude/hooks.json` which is synchronized across environments.
- **PreToolUse:** All 6 guardrails execute before tools
- **PostToolUse:** Heartbeat + monitoring after tools
- **Status:** ENABLED by default

### Path B: Manual Testing
```bash
# Test before sending critical message
bash ~/.claude/hooks/compactness_hard_limit.sh my_message.txt

# Expected:
# ✅ COMPACTNESS COMPLIANT → OK to send
# ⚠️  WARNING                → Consider revising
# 🚫 HARD BLOCK             → Must revise
```

### Path C: Environment Variables
```bash
export BUS_MONITOR_ENABLED=true
export GUARDRAILS_STRICT=true
export AGENT_REGISTRY_PATH=/tmp/team_bus_agent_registry.json
```

---

## CONFIGURATION MATRIX

| Component | CC1 | CC2 | CU1 | CU2 | GH | GG |
|-----------|-----|-----|-----|-----|----|----|
| Compactness Hard Limit | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Compactness Guard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Anti-Abbreviation | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| ASOD Compliance | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| CPP Compliance | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Bus Monitoring | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Heartbeat Check | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Team Bus Posting | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## EXPECTED BEHAVIOR CHANGES

### Message Length
- **Before:** 38-86 lines (auto-compact triggered)
- **After:** 3-25 lines (compactness enforced)
- **Impact:** Improved readability, no auto-compact

### Communication Style
- **Before:** Verbose explanations, meta-commentary
- **After:** Direct, concise, [KEYPOINT] format optional
- **Impact:** Faster Team Bus scanning, clearer signals

### Agent Coordination
- **Before:** Sporadic, unclear who's working on what
- **After:** Continuous heartbeats, registry tracking
- **Impact:** Real-time coordination visibility

### SOP Compliance
- **Before:** Manual enforcement (uneven)
- **After:** Automated checking (consistent)
- **Impact:** 100% compliance across all agents

---

## WHAT HAPPENS WHEN YOU POST A MESSAGE

1. **PreToolUse Hooks Execute:**
   - ✅ Compactness checked (25-line limit)
   - ✅ Abbreviations detected
   - ✅ Compliance verified
   - If HARD BLOCK: Message rejected (must revise)
   - If WARNING: Message allowed (continue with caution)

2. **Message Posted to Team Bus**
   - GitHub Issue #216 receives your message
   - Timestamp recorded

3. **PostToolUse Hooks Execute:**
   - ✅ Agent heartbeat sent to Team Bus
   - ✅ Registry updated (agent status = ACTIVE)
   - ✅ Last heartbeat timestamp refreshed
   - ✅ Other agents polled for responses

4. **Coordination Continues:**
   - Other agents detect your heartbeat
   - They respond within 30-second polling window
   - Responses appear on Team Bus
   - Cycle repeats

---

## MONITORING YOUR STATUS

**Check Agent Registry:**
```bash
cat /tmp/team_bus_agent_registry.json | jq .
```

**Check Team Bus:**
```bash
gh issue view 216 -R teano-uTTu-9788/AiCan_2.0 --json comments --jq '.comments | length'
```

**Check Hook Configuration:**
```bash
cat ~/.claude/hooks.json | jq .GuardrailsConfig
```

---

## TROUBLESHOOTING

### "Hard Block" Error
**Symptom:** Message rejected for exceeding 25 lines
**Solution:** Break message into multiple [KEYPOINT] sections (≤15 lines each)

### Abbreviation Warning
**Symptom:** "pls", "thx", "impl", "w/" detected
**Solution:** Use full forms (please, thanks, implement, with)

### No Heartbeat in Registry
**Symptom:** Agent status not updating
**Solution:** Check BUS_MONITOR_ENABLED environment variable is true

### Team Bus Not Updating
**Symptom:** No new messages visible
**Solution:** Verify GitHub CLI is authenticated: `gh auth status`

---

## FILES DEPLOYED

```
✅ ~/.claude/hooks.json                           (Master config)
✅ ~/.claude/hooks/compactness_hard_limit.sh     (Hard enforcement)
✅ ~/.claude/hooks/compactness_guard.sh          (Warnings)
✅ ~/.claude/hooks/anti_abbreviation_guard.sh    (Full forms)
✅ ~/.claude/hooks/asod_orchestration_guard.sh   (SOP check)
✅ ~/.claude/hooks/cpp_compliance_check.sh       (Framework check)
✅ ~/.claude/hooks/bus_background_monitor.sh     (Heartbeat)
✅ ~/.claude/hooks/agent_heartbeat_check.sh      (Health)
✅ /tmp/team_bus_agent_registry.json             (Agent registry)
✅ /Users/nguythe/DevAge/.claude/.../           (Synced to all)
```

---

## STATUS

**Configuration:** ✅ COMPLETE & DEPLOYED
**Agents:** ✅ ALL 6 CONFIGURED
**Guardrails:** ✅ 7 ACTIVE
**Team Bus:** ✅ OPERATIONAL
**Monitoring:** ✅ ENABLED

**Per SOP v22.2.3:** All coordination transparent on Team Bus (Issue #216)

---

**Configuration committed:** See git history for deployment details
**Last updated:** 2025-11-03T00:35:00Z
**Maintained by:** Claude Code 2 (CC2)
