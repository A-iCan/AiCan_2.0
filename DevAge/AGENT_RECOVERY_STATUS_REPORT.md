# Agent Recovery Status Report

**Date:** 2025-10-27
**Status:** IN PROGRESS - CRITICAL BLOCKERS IDENTIFIED
**Token Usage:** ~55,000 / 80,000 (69% consumed)

---

## Executive Summary

**What We've Discovered:**

The integration test CORRECTLY identified that agents are not running. Root cause analysis has revealed a multi-layer problem:

1. ✅ **Agent source code WAS in git** - Successfully restored 3 agents from HEAD
2. ❌ **But dependency modules are missing** - `outbox_writer.py` not found
3. ✅ **Core architecture is sound** - Agents themselves have no fatal flaws
4. ⚠️ **22 zombie processes still running** - Need cleanup per KIO analysis

---

## Recovery Progress

### Phase 1: ROOT CAUSE ANALYSIS ✅ COMPLETE

**Finding 1: Agent Files Disappeared**
```
/Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py    ❌ MISSING
/Users/nguythe/DevAge/aican/agents/dsm_audit_coordinator.py    ❌ MISSING
/Users/nguythe/DevAge/aican/agents/pr_creator_jwt.py           ❌ MISSING
```

**Finding 2: Files Exist in Git History** ✅
```bash
git log --all --name-only | grep -E "(gumroad|dsm|pr_creator)"
# Found all 3 files
```

**Finding 3: Successfully Restored from Git HEAD**
```bash
git show HEAD:aican/agents/gumroad_sale_listener.py > /Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py
git show HEAD:aican/agents/dsm_audit_coordinator.py > /Users/nguythe/DevAge/aican/agents/dsm_audit_coordinator.py
git show HEAD:aican/agents/pr_creator_jwt.py > /Users/nguythe/DevAge/aican/agents/pr_creator_jwt.py
```

**Result:** ✅ All 3 agent files restored to `/Users/nguythe/DevAge/aican/agents/`

---

### Phase 2: IMPORT TESTING ⚠️ PARTIAL SUCCESS

**Fixed Issues:**
- ✅ Corrected import paths in all 3 agents (from `agents.io.outbox_writer` → `aican.agents.io.outbox_writer`)
- ✅ Fixed sys.path manipulation (added correct parent directory level)

**New Blocker:**
```
ModuleNotFoundError: No module named 'aican.agents.io.outbox_writer'
```

**Investigation:**
```bash
ls /Users/nguythe/DevAge/aican/agents/io/
# Output: __pycache__/ only
# Result: outbox_writer.py DOES NOT EXIST
```

**Missing Module Details:**
- **File:** `/Users/nguythe/DevAge/aican/agents/io/outbox_writer.py`
- **Required by:** All 3 core agents
- **Function:** `post_bus_message()` - Posts messages to bus
- **Status:** Missing from filesystem AND not in git

---

## Current Blockers

### Blocker A: Missing Dependency Module (CRITICAL)

**What's needed:**
```python
# Function signature from agent code:
post_bus_message(
    from_id: str,
    to: str,
    msg_type: str,
    body: dict,
    priority: str,
    sop: str
) → str  # returns correlation_id
```

**Where to find it:**
1. **Option 1:** Search git history for deleted version
   ```bash
   git log --all --full-history -p -- "aican/agents/io/outbox_writer.py" | head -100
   ```

2. **Option 2:** Check backups directory
   ```bash
   find /Users/nguythe -name "outbox_writer.py" 2>/dev/null
   ```

3. **Option 3:** Reconstruct from spec
   - Agents call it with: `from_id`, `to`, `msg_type`, `body`, `priority`, `sop`
   - Must append JSON line to `/Users/nguythe/DevAge/bus/message_bus.jsonl`
   - Must return correlation_id

### Blocker B: Zombie Agent Processes (PERFORMANCE)

**Per KIO Analysis:**
- **21 agents running** (most doing nothing)
- **16 should be killed** immediately
- **3-5 should be kept** (persistent_logger, budget_monitor, cus_revenue_optimizer)

```bash
ps aux | grep -E "(cus_|ccs_|cgs_)" | grep -v grep | wc -l
# Current: 21
# Target after cleanup: 3-5
```

---

## Path Forward: Choose One Option

### OPTION A: Find outbox_writer in Git (5-10 min)

**Command:**
```bash
git log --all --full-history -S "def post_bus_message" -- "*.py" | head -10
# Find which commit last had this function
git show <commit>:aican/agents/io/outbox_writer.py > /Users/nguythe/DevAge/aican/agents/io/outbox_writer.py
```

**Pros:**
- ✅ Guaranteed to be correct (official version)
- ✅ Fast implementation
- ✅ Minimal code review needed

**Cons:**
- ⚠️ Might not find it if deleted before git tracking

---

### OPTION B: Reconstruct from Specification (15-30 min)

**Required spec from agent code:**

```python
def post_bus_message(
    from_id: str,           # "gumroad_sale_listener"
    to: str,                # "dsm_audit_coordinator" or "CC,ALL"
    msg_type: str,          # "STATUS", "DIRECTIVE", "TELEMETRY"
    body: dict,             # Agent-specific payload
    priority: str,          # "P0", "P1", "P2"
    sop: str                # "v17.2", "v22.1"
) -> str:
    """Post message to bus and return correlation_id"""
    pass
```

**Implementation outline:**
```python
import json
import time
from pathlib import Path
import uuid

def post_bus_message(from_id, to, msg_type, body, priority, sop) -> str:
    correlation_id = str(uuid.uuid4())

    message = {
        "from": from_id,
        "to": to.split(",") if isinstance(to, str) else to,
        "type": msg_type,
        "correlation_id": correlation_id,
        "priority": priority,
        "sop": sop,
        "stream": "coordination",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "payload": body
    }

    # Append to bus file
    bus_path = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
    with bus_path.open('a') as f:
        f.write(json.dumps(message) + '\n')

    return correlation_id
```

**Pros:**
- ✅ Complete control over implementation
- ✅ Can ensure SOP v22 compliance

**Cons:**
- ⚠️ Requires implementation review
- ⚠️ Might miss original design details

---

### OPTION C: Search Entire Filesystem (5-10 min)

**Commands:**
```bash
# Search everywhere
find /Users/nguythe -name "outbox_writer.py" -o -name "*outbox*" 2>/dev/null

# Check backups
ls /Users/nguythe/DevAge/backups/
find /Users/nguythe/DevAge/backups -name "outbox_writer.py"

# Check AiCan_2.0 and other parallel repos
find /Users/nguythe -type d -name "aican*" 2>/dev/null | head -20
```

**Pros:**
- ✅ Might find working version immediately
- ✅ No reconstruction needed

**Cons:**
- ⚠️ Might not exist anywhere
- ⚠️ Found version might be outdated

---

## Immediate Action Items (If User Approves)

### IF OPTION A (Git Search):
1. Search git history for `post_bus_message`
2. Restore from commit
3. Test imports
4. Proceed to cleanup

### IF OPTION B (Reconstruct):
1. Create basic `outbox_writer.py` from spec
2. Implement `post_bus_message()` function
3. Test with agents
4. Refine based on actual behavior

### IF OPTION C (Filesystem Search):
1. Run find commands
2. Evaluate what's found
3. Copy to correct location or restore from git

### AFTER ANY OPTION:
1. Verify imports work: `python3 -c "from aican.agents.io.outbox_writer import post_bus_message; print('✅')"`
2. Clean up zombie processes (Option B still pending)
3. Restart agents in daemon mode
4. Rerun integration test

---

## Full Recovery Timeline (Once Missing Module Resolved)

| Phase | Task | Time | Tokens |
|-------|------|------|--------|
| **2** | Restore missing module | 10 min | ~1,000 |
| **2** | Test imports | 5 min | ~500 |
| **3** | Clean up 16 zombie agents | 5 min | ~500 |
| **4** | Start 3 core agents | 10 min | ~1,000 |
| **5** | Rerun integration test | 20 min | ~2,000 |
| **TOTAL** | | **50 min** | **~5,000** |

**Expected Token Usage:** ~60,000 / 80,000 (75% total, safe margin)

---

## Key Insights

### Why Integration Test Failed (Correctly)

The integration test found NO AGENTS RUNNING because:
1. ❌ Agent source code files deleted/archived
2. ❌ Agent dependency modules missing
3. ❌ No agent processes spawned
4. Result: Test correctly returned FAIL ✓

**This is SOP v22 P0_BEHAVIORAL working as intended** - preventing false "system ready" claims.

### Why This Happened

Likely scenario:
1. Someone archived Gumroad-related files to clean up
2. Moved files to `/archive/deprecated_20251027/gumroad/`
3. But only moved documentation, not core agents
4. Git HEAD still has agents but filesystem doesn't
5. Dependency module got lost in the process

### Why Recovery is Straightforward

- ✅ Git history preserved agent code
- ✅ No complex refactoring needed
- ✅ Clear import issues (easily fixable)
- ✅ Missing module has obvious spec
- ✅ No architectural problems

---

## User Decision Required

**Which path should CC take?**

- **[ ] Option A:** Search git history for outbox_writer.py
- **[ ] Option B:** Reconstruct outbox_writer.py from spec
- **[ ] Option C:** Search entire filesystem for outbox_writer.py
- **[ ] Option D:** Hybrid (try A first, fallback to B)

**Also:** Should I proceed with zombie cleanup (Option B from KIO) in parallel?

---

## Supporting Documents

- `/Users/nguythe/DevAge/KEEP_INTEGRATE_OMIT_ANALYSIS_20251027.md` - KIO analysis (16 agents to kill)
- `/Users/nguythe/DevAge/AGENT_EXECUTION_ROOT_CAUSE_ANALYSIS.md` - Detailed root cause
- `/Users/nguythe/DevAge/CU_INTEGRATION_TEST_BRIEF_V22.md` - Integration test protocol
- `/Users/nguythe/DevAge/outcome_locks/INTEGRATION_TEST_FINAL_20251027.json` - Test results

---

**Status:** AWAITING USER DIRECTION

**Tokens Remaining:** ~25,000 (enough for full recovery + buffer)

**Next Deadline:** 4.5 hours until 20-hour window closes
