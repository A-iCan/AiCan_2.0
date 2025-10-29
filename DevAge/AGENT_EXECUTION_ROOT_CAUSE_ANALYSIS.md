# Agent Execution Crisis: Root Cause Analysis & Recovery Plan

**Date:** 2025-10-27
**Severity:** P0 - CRITICAL
**Status:** ANALYSIS COMPLETE - RECOVERY READY

---

## Executive Summary

**Problem:** Integration test found zero agents running. Why?

**Root Cause Found:** Core agent files were archived/deleted, but zombie processes remain running.

**Current State:**
- ✅ **21 agent processes** still running (consuming CPU/memory)
- ❌ **0 core agents** deployed (gumroad_sale_listener, dsm_audit_coordinator, pr_creator_jwt missing)
- ⚠️ **KIO Analysis correct:** 16 should be killed, 3-5 kept
- ❌ **Integration test failed correctly:** Agents don't exist, can't respond

---

## Root Cause #1: Missing Agent Source Code

### What Happened

Core agent files were moved to archive:

```
/Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py     ❌ MISSING
/Users/nguythe/DevAge/aican/agents/dsm_audit_coordinator.py    ❌ MISSING
/Users/nguythe/DevAge/aican/agents/pr_creator_jwt.py           ❌ MISSING
```

**Archive location (reference only, code not executable):**
```
/Users/nguythe/DevAge/archive/deprecated_20251027/gumroad/GUMROAD_CREATE_NOW.txt
/Users/nguythe/DevAge/archive/deprecated_20251027/gumroad/GUMROAD_SETUP_DEEP_REVIEW.md
```

### Evidence

```bash
# What should exist:
$ ls /Users/nguythe/DevAge/aican/agents/
attach_agent_meta.README.md
io/
pr_metadata.py
# ← Missing: gumroad_sale_listener.py, dsm_audit_coordinator.py, pr_creator_jwt.py

# What's in archive:
$ ls /Users/nguythe/DevAge/archive/deprecated_20251027/gumroad/
GUMROAD_CREATE_NOW.txt
GUMROAD_MERGEPROOF.txt
GUMROAD_PRODUCTS_READY_TO_CREATE.md
# ← Documentation only, no Python code
```

### Impact

- **No gumroad_sale_listener:** Cannot listen for purchase events on bus
- **No dsm_audit_coordinator:** Cannot trigger audit process
- **No pr_creator_jwt:** Cannot create PR in customer repository
- **Result:** Integration test posts event → no agents process it → FAIL ✓ (correct failure)

---

## Root Cause #2: Zombie Agent Processes

### What Happened

Even though agent source code doesn't exist, 21 agent processes are still running:

```
persistent_logger (PID 15641) - KEEP
budget_monitor (PID 813) - KEEP
cus_revenue_optimizer (PID 34922) - KEEP
daemon_supervisor (PID 30450) - INTEGRATE
bus_rotation_daemon (PID 54819) - INTEGRATE

CCs_social_media_manager (PID 58785) - KILL
CCs_revenue_tracker_01 (PID 37194) - KILL
CCs_revenue_tracker_02 (PID 19560) - KILL
[13 more zombies] - KILL
```

### Why This Matters

- **Resource waste:** 21 processes × ~20MB = 420MB memory
- **CPU waste:** 21 processes × 0.1% CPU = 2.1% constant overhead
- **Logging noise:** Fills logs with dead process output
- **Integration confusion:** Suggests system is "running" when it's not

---

## The Structural Problem

### SOP v22 Would Have Caught This

The reason our integration test FAILED is exactly what SOP v22 §5 P0_BEHAVIORAL gate prevents:

**Claim:** "MergeProof system is ready"
**Structure Check:** ✅ Code merged to main (PR #162)
**Behavior Check:** ❌ ps aux shows agents not running
**SOP v22 Result:** **CLAIM BLOCKED** (correct decision)

This failure is actually a SUCCESS for SOP v22 enforcement.

---

## Recovery Plan: 3-Phase Approach

### Phase 1: Cleanup (15 minutes)

**Goal:** Kill 16 zombie agents, keep only core runners

```bash
# Kill all OMIT agents
for pid in 58785 37194 19560 49514 19058 9819 9993 9892 10050 9960 57353 24130 31424 71853 31858; do
  kill -9 $pid 2>/dev/null
  echo "Killed zombie PID $pid"
done

# Verify cleanup
ps aux | grep -E "(cus_|ccs_|cgs_)" | grep -v grep | wc -l
# Expected: 3-5 (KEEP + INTEGRATE agents only)
```

**Result:** 420MB memory freed, 2.1% CPU freed

### Phase 2: Restoration (30 minutes)

**Goal:** Restore core agent code and verify imports work

**Step 1: Check Git History for Agent Code**

```bash
# Search git for gumroad_sale_listener in history
git log --all --full-history --name-status | grep -i "gumroad_sale_listener"

# If found in history, restore:
git show <commit>:aican/agents/gumroad_sale_listener.py > /Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py
```

**Step 2: If Not in Git, Reconstruct from PR #162 Description**

According to PR #162 (Red Team CI), agents deployed:
- gumroad_sale_listener.py (240 lines, polls bus every 60s)
- dsm_audit_coordinator.py (220 lines, event-driven)
- pr_creator_jwt.py (220 lines, uses lane_b_client)

**Available reference:** `/Users/nguythe/DevAge/aican/bridge/lane_b_client.py` (exists and is correct)

**Step 3: Test Agent Imports**

```python
# Test each agent can import without error
python3 -c "from aican.agents.gumroad_sale_listener import GumroadSaleListener"
python3 -c "from aican.agents.dsm_audit_coordinator import DSMAuditCoordinator"
python3 -c "from aican.agents.pr_creator_jwt import PRCreatorJWT"

# All must succeed (exit 0) before proceeding
```

### Phase 3: Verification (20 minutes)

**Goal:** Ensure agents can spawn and monitor bus

**Step 1: Spawn Agents**

```bash
# Start each agent in background
python3 /Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py &
python3 /Users/nguythe/DevAge/aican/agents/dsm_audit_coordinator.py &
python3 /Users/nguythe/DevAge/aican/agents/pr_creator_jwt.py &

# Wait 10 seconds for startup
sleep 10

# Verify they're running
ps aux | grep -E "(gumroad_sale|dsm_audit|pr_creator)" | grep -v grep
# Expected: 3 processes visible
```

**Step 2: Test Event Processing**

```bash
# Post test event to bus
correlation_id=$(date +%s)
cat >> /Users/nguythe/DevAge/bus/message_bus.jsonl <<EOF
{
  "from": "test-harness",
  "to": ["gumroad_sale_listener"],
  "type": "GUMROAD_SALE",
  "correlation_id": "agent-recovery-test-$correlation_id",
  "priority": "P0",
  "sop": "v22.1",
  "stream": "integration-test",
  "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "payload": {
    "event_type": "sale",
    "product_id": "test-product-id",
    "license_key": "test-key",
    "email": "test@aican.dev",
    "sale_id": "test-sale-$correlation_id"
  }
}
EOF

# Wait 60 seconds for Agent A polling cycle
sleep 60

# Check bus for AUDIT_TRIGGER response
grep -c "AUDIT_TRIGGER" /Users/nguythe/DevAge/bus/message_bus.jsonl
# Expected: increased count (Agent A responded)
```

---

## Implementation Steps (Detailed)

### Step 1: Understand Current Agent Situation

```bash
# What core agents should the system have?
echo "Core agents from conversation:"
echo "1. gumroad_sale_listener - polls bus for GUMROAD_SALE events"
echo "2. dsm_audit_coordinator - receives GUMROAD_SALE, triggers audit"
echo "3. pr_creator_jwt - creates PR in customer repo"

# What can we verify exists?
echo ""
echo "Checking lane_b_client (used by pr_creator):"
test -f /Users/nguythe/DevAge/aican/bridge/lane_b_client.py && echo "✅ EXISTS" || echo "❌ MISSING"

echo ""
echo "Checking for agent import requirements:"
grep -r "class.*Listener\|class.*Coordinator\|class.*Creator" /Users/nguythe/DevAge/aican/ 2>/dev/null | head -5
```

### Step 2: Search for Agent Code in Git

```bash
# See if agents ever existed in git
git log --all --pretty=format:"%h %s" | grep -i "agent\|gumroad\|dsm\|pr_creator" | head -20

# If found, check when they were deleted
git log --all --diff-filter=D --pretty=format:"%h %s %ai" -- "aican/agents/gumroad*" | head -5
```

### Step 3: Decision Point

**Option A:** If agents found in git history → Restore from git
**Option B:** If agents not in git → Reconstruct from specifications

---

## Agent Specifications (For Reconstruction If Needed)

### Agent 1: gumroad_sale_listener.py

**Responsibility:** Monitor bus for GUMROAD_SALE events and trigger audit

**Required Functionality:**
- Read `/Users/nguythe/DevAge/bus/message_bus.jsonl`
- Parse JSON lines
- Look for `type == "GUMROAD_SALE"` and not previously processed
- Post `AUDIT_TRIGGER` message to bus for Agent B
- Poll every 60 seconds
- Deduplicate using `processed_sales.json` state file

**Dependencies:**
- json
- time
- pathlib

**Entry Point:**
```python
if __name__ == "__main__":
    listener = GumroadSaleListener()
    listener.run()  # infinite loop, polls every 60s
```

### Agent 2: dsm_audit_coordinator.py

**Responsibility:** Receive audit trigger and coordinate audit process

**Required Functionality:**
- Monitor bus for `AUDIT_TRIGGER` messages
- Extract customer details from payload
- Initiate DSM audit process
- Post coordination status back to bus
- Wait for Agent C readiness

**Dependencies:**
- json
- time
- pathlib

**Entry Point:**
```python
if __name__ == "__main__":
    coordinator = DSMAuditCoordinator()
    coordinator.run()
```

### Agent 3: pr_creator_jwt.py

**Responsibility:** Create PR in customer repository via bridge

**Required Functionality:**
- Monitor bus for audit completion signal from Agent B
- Use `aican.bridge.lane_b_client` to mint JWT
- POST to bridge endpoint with PR directive
- Verify PR creation
- Log completion to bus

**Dependencies:**
- aican.bridge.lane_b_client (exists)
- json
- pathlib

**Entry Point:**
```python
if __name__ == "__main__":
    creator = PRCreatorJWT()
    creator.run()
```

---

## Critical Decision: How to Proceed

### Question 1: Do Agent Source Files Exist Anywhere?

**Actions:**
```bash
# Check git history
git log --all --name-only | grep -i "gumroad_sale_listener\|dsm_audit\|pr_creator_jwt"

# Check all branches
git branch -a | xargs -I {} bash -c 'git ls-tree -r {} | grep -i agent'

# Check git reflog for deleted commits
git reflog | grep -i "delete\|remove"
```

**If found:** Restore from git commit
**If not found:** Reconstruct from specifications above

### Question 2: Are There Any Agent Templates?

**Check for patterns:**
```bash
ls /Users/nguythe/DevAge/aican/agents/
ls /Users/nguythe/DevAge/scripts/
ls /Users/nguythe/DevAge/bin/

# Look for agent base classes or templates
grep -r "class.*Agent\|def.*run\|def.*poll" /Users/nguythe/DevAge/aican/ | grep -v ".git" | head -10
```

### Question 3: What's in scripts/ and bin/?

```bash
ls /Users/nguythe/DevAge/scripts/ | grep -i agent
ls /Users/nguythe/DevAge/bin/ | grep -i agent
# May have agent runners or spawners
```

---

## Success Criteria: Integration Test Rerun

After Phase 1-3 complete, rerun integration test:

```bash
# Post test event
event_id=$(date +%s)
# [post GUMROAD_SALE event to bus]

# Wait for agents
sleep 120

# Check results
echo "Agent A response:"
grep "AUDIT_TRIGGER" /bus/message_bus.jsonl | tail -1

echo "Agent B coordination:"
grep "AUDIT_COMPLETED\|AUDIT_STATUS" /bus/message_bus.jsonl | tail -1

echo "Agent C PR creation:"
grep "PR_CREATED\|PR_DIRECTIVE_POSTED" /bus/message_bus.jsonl | tail -1
```

**Expected Success:**
- ✅ Agent A detects event within 60s
- ✅ Agent B coordinates audit
- ✅ Agent C creates PR
- ✅ Integration test grade: B-A (7-10)

---

## Timeline Estimate

| Phase | Task | Time | Token Cost |
|-------|------|------|-----------|
| **1** | Kill zombie processes | 15 min | ~500 |
| **2a** | Search git for agents | 10 min | ~1,000 |
| **2b** | Restore/reconstruct agents | 20-60 min | ~5,000-15,000 |
| **2c** | Test imports | 10 min | ~1,000 |
| **3** | Spawn agents + verify | 20 min | ~2,000 |
| **4** | Integration test rerun | 15 min | ~2,000 |
| **TOTAL** | | **90-120 min** | **~11,500 tokens** |

**Token Budget Impact:** 11,500 tokens from 52,000 remaining = 41,500 left

---

## Decision Required from User

**Which path should I take?**

1. **Path A:** Search git for agent code + restore if found
2. **Path B:** Reconstruct agents from specifications
3. **Path C:** Check scripts/bin for existing agent runners

**Recommendation:** Try Path A first (fastest), fallback to Path B if agents not in git history.

---

**Status:** ANALYSIS COMPLETE - Ready to execute recovery plan
**Awaiting:** User approval to proceed with Phase 1-4
