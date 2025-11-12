# Subagent Recovery Action Plan
**Date**: 2025-10-28
**Status**: 🚀 READY FOR EXECUTION
**Correlation ID**: cc-subagent-recovery-plan-20251028

---

## Overview

**Current State**:
- ✅ 3 core agents running (communication tier operational)
- 🔴 Code execution layer completely missing
- 🟡 Monetization blocked (Chrome extension missing)
- ⚠️ High-CPU agent from archive (needs investigation)

**Goal**: Restore all agent tiers to operational status

---

## Phase 1: Immediate Stabilization (NOW)

### 1.1 Investigate scientist_agent_v2_1 (PID 66681)

```bash
# What is it?
ps aux | grep 66681
cat archive/AiDP_repo_20251010/devage/agents/scientist_agent_v2_1.py | head -50

# Is it legitimate?
- If development/experimental: Kill it (kill -9 66681)
- If needed: Move to active location and track purpose
- Verify before killing!
```

**Action**: Determine if this should be running, move or kill
**Owner**: CD (Deployment Coordinator)
**Time**: 5 minutes

### 1.2 Check AutonomousCodeImprover Crash

```bash
# Why did it stop?
ls -la aican/agents/ | grep -i autonomous
tail -100 ~/.claude/logs/autonomous* 2>/dev/null || echo "No logs found"
git log --oneline -20 | grep -i autonomous

# Restart if valid
python3 aican/agents/autonomous_code_improver.py --daemon &
```

**Action**: Find crash logs, determine cause, decide to restart/remove
**Owner**: CD
**Time**: 10 minutes

### 1.3 Verify agent_loop_local.py (PID 65734)

```bash
# Status check
ps aux | grep 65734
# If stale: kill -9 65734

# Restart if needed
python3 scripts/agent_loop_local.py &
```

**Action**: Kill stale process, restart if needed
**Owner**: CD
**Time**: 5 minutes

**Subtotal Phase 1**: ~20 minutes

---

## Phase 2: Database & Logging Cleanup (SHORT-TERM)

### 2.1 Deduplicate Persistent Logger

```bash
# Current state: 964% duplication rate (31,769 messages, 427 bus lines)
# This means ~7x duplication

sqlite3 /Users/nguythe/DevAge/s23g/memory/bus_persistent.db << 'SQL'
-- Show duplicates
SELECT message_text, COUNT(*) as count
FROM messages
GROUP BY message_text
HAVING count > 1
LIMIT 20;

-- Create dedup'd table
CREATE TABLE messages_dedup AS
SELECT DISTINCT * FROM messages;

-- Swap tables (backup first!)
ALTER TABLE messages RENAME TO messages_old;
ALTER TABLE messages_dedup RENAME TO messages;

-- Verify
SELECT COUNT(*) FROM messages;
SELECT COUNT(*) FROM messages_old;
SQL
```

**Action**: Run deduplication, verify results
**Owner**: CD or monitoring agent
**Time**: 15 minutes

### 2.2 Document All Running Agent Purposes

Create a registry:
```
aican/agents/AGENT_REGISTRY.md:

## Running Agents (as of 2025-10-28)

### Tier 1: Communication
- **pr_creator_jwt.py** (PID 66238)
  Purpose: Create PRs from JWT-signed directives
  Status: ✅ ACTIVE
  Dependencies: Bridge daemon, JWT secrets

### Tier 2: Coordination
- **dsm_audit_coordinator.py** (PID 66124)
  Purpose: Coordinate DSM audit workflows
  Status: ✅ ACTIVE
  Dependencies: Bus system

### Tier 3: Monetization
- **gumroad_sale_listener.py** (PID 66030)
  Purpose: Monitor Gumroad for sales
  Status: ✅ ACTIVE (waiting for data)
  Dependencies: Gumroad API

### Infrastructure
- **BUDGET_MONITOR**: Monitor API budgets
- **monitoring_v2**: Golden signals (latency, error rate, throughput, etc)
- **CC_Persistent_Logger**: Log all messages to persistent DB
- **CUs_revenue_optimizer**: Recommend revenue optimizations
- **CCs_revenue_tracker**: Track revenue across sources
```

**Action**: Create and commit registry
**Owner**: CD
**Time**: 10 minutes

**Subtotal Phase 2**: ~25 minutes

---

## Phase 3: Code Execution Layer Restoration (MEDIUM-TERM)

### 3.1 Restore Missing Code Agents

```bash
# What's missing?
git log --oneline --all | grep -i "agent\|deployment\|code" | head -20

# Which agents should exist?
git show HEAD:aican/agents/ 2>/dev/null || echo "aican/agents/ not found"

# Restore from git history
git checkout <commit-with-agents> -- aican/agents/

# Or list what WAS there
git log --name-status -p aican/agents/ | grep "^A.*agent" | head -20
```

**Expected agents to restore**:
- `deployment_agent.py` - Deploy code changes
- `code_review_agent.py` - Review PR code
- `code_coordinator.py` - Coordinate code operations
- `autonomous_code_improver.py` - Auto-improve code

**Action**: Find agents in git history, restore to active location
**Owner**: CD with CU approval
**Time**: 30 minutes (including testing)

### 3.2 Test Code Execution Tier

```bash
# Verify agent imports work
python3 -c "from aican.agents.deployment_agent import DeploymentAgent; print('✅ Import OK')"
python3 -c "from aican.agents.code_review_agent import CodeReviewAgent; print('✅ Import OK')"

# Launch agents in daemon mode
python3 aican/agents/deployment_agent.py --daemon &
python3 aican/agents/code_coordinator.py --daemon &
python3 aican/agents/autonomous_code_improver.py --daemon &

# Verify they're running
sleep 2
ps aux | grep "deployment_agent\|code_review\|code_coordinator\|autonomous"
```

**Action**: Restore and test each agent
**Owner**: CD with CU
**Time**: 20 minutes

**Subtotal Phase 3**: ~50 minutes

---

## Phase 4: Monetization Unblocking (CRITICAL PATH)

### 4.1 Deploy Chrome Extension

**Blocker**: `LAUNCH_EXTENSION: No revenue detected. Deploy Chrome extension to Gumroad immediately.` (from CUs_revenue_optimizer)

**Action Items**:
1. Package Chrome extension (from `/Users/nguythe/DevAge/chrome-extension/`)
2. Upload to Chrome Web Store
3. Link to Gumroad page
4. Update revenue tracker with extension URL

**Owner**: CG/GG (browser agents) with GH coordination
**Time**: 2-4 hours (submission + approval)
**Blocker**: Need Chrome Web Store developer account and Gumroad setup

### 4.2 Connect YouTube Analytics API

**Blocked**: `youtube: INTEGRATION_PENDING`

```python
# CCs_revenue_tracker expects:
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
YOUTUBE_CHANNEL_ID = os.getenv("YOUTUBE_CHANNEL_ID")

# Action: Set secrets
gh secret set YOUTUBE_API_KEY "your-api-key"
gh secret set YOUTUBE_CHANNEL_ID "your-channel-id"
```

**Owner**: User (API key setup) + CD (integration)
**Time**: 30 minutes

### 4.3 Connect Gumroad API

**Blocked**: `gumroad: INTEGRATION_PENDING`

```python
# gumroad_sale_listener expects:
GUMROAD_TOKEN = os.getenv("GUMROAD_TOKEN")

# Action: Set secret
gh secret set GUMROAD_TOKEN "your-gumroad-token"
```

**Owner**: User (token retrieval) + CD (integration)
**Time**: 15 minutes

### 4.4 Reset Revenue Trackers

```python
# After APIs connected, reset trackers to collect real data
CCs_revenue_tracker_01.reset_counters()
CUs_revenue_optimizer.reset_metrics()
# Now they'll accumulate real revenue numbers toward $400 target
```

**Owner**: CD
**Time**: 5 minutes

**Subtotal Phase 4**: ~3-5 hours (mostly waiting on Chrome Web Store approval)

---

## Recovery Timeline

```
T+0:    Phase 1 Starts (stabilize)
T+20:   Phase 1 Complete
T+20:   Phase 2 Starts (cleanup)
T+45:   Phase 2 Complete
T+45:   Phase 3 Starts (restore code layer)
T+95:   Phase 3 Complete (code agents running)
T+95:   Phase 4 Starts (monetization unblock)
T+100:  YouTube API connected
T+115:  Gumroad API connected
T+125:  Chrome extension uploaded (waiting on approval)
T+500:  Chrome extension approved by Web Store
T+500:  All monetization gates cleared ✅
```

**Critical Path**: ~125 minutes for core restoration, ~500 minutes for full monetization

---

## Success Criteria

### Phase 1: Stabilization ✅
- [ ] scientist_agent_v2_1 decision made (kill or repurpose)
- [ ] AutonomousCodeImprover crash resolved
- [ ] agent_loop_local.py verified/restarted
- [ ] No high-CPU processes from archive

### Phase 2: Cleanup ✅
- [ ] Persistent logger deduped (ratio ~100% or less)
- [ ] Agent registry documented
- [ ] Stale processes removed

### Phase 3: Code Tier ✅
- [ ] All code agents restored from git history
- [ ] Agents running in daemon mode
- [ ] Imports verify without errors
- [ ] Bus messages from code agents present

### Phase 4: Monetization ✅
- [ ] YouTube API connected (metrics flowing)
- [ ] Gumroad API connected (sales detectable)
- [ ] Chrome extension live
- [ ] Revenue tracker shows real $$ (toward $400 target)

---

## Rollback Plan (If Issues Occur)

If Phase 3 restoration breaks something:
```bash
# Kill all agents
pkill -f "aican/agents"

# Revert to last stable state
git checkout HEAD -- aican/agents/

# Keep only verified running agents
python3 aican/agents/pr_creator_jwt.py --daemon &
python3 aican/agents/dsm_audit_coordinator.py --daemon &
python3 aican/agents/gumroad_sale_listener.py --daemon &
```

---

## Priority Order for Execution

1. **P0 - CRITICAL** (Do these first):
   - Kill/investigate scientist_agent_v2_1
   - Check AutonomousCodeImprover logs
   - Verify agent_loop_local.py

2. **P1 - HIGH** (Do these second):
   - Deduplicate persistent logger
   - Document agent registry
   - Restore code execution layer

3. **P2 - MEDIUM** (Do these third):
   - Deploy Chrome extension
   - Connect YouTube/Gumroad APIs
   - Reset revenue trackers

---

## Assignment & Execution

| Phase | Owner | Status | ETA |
|-------|-------|--------|-----|
| 1: Stabilization | CD | Ready | 20 min |
| 2: Cleanup | CD + monitoring | Ready | 25 min |
| 3: Code Restoration | CD + CU | Ready | 50 min |
| 4: Monetization | CG/GH + User | Blocked on APIs | 3-5 hrs |

**Ready to Execute**: Phases 1-3 (~95 minutes)
**Awaiting**: User setup for Phase 4 (APIs, Chrome Web Store)

---

**Status**: 🚀 RECOVERY PLAN COMPLETE - Ready to Execute
**Coordination**: Via bus with correlation ID cc-subagent-recovery-plan-20251028
**Next Step**: Post plan to bus, assign to CD, begin Phase 1

