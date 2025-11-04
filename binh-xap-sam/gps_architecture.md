# GPS Session Tracking System Architecture
**Version:** 1.0
**Date:** 2025-11-04
**SOP:** v23.0 Compliant

## Problem Statement

**Current Ambiguity:**
- Multiple CC sessions in different Kitty windows → Can't tell which is which
- Multiple Cursor windows → All report as "Cursor User 1"
- Background agents → Don't report parent session
- Cloud agents → No session association
- Team Bus messages → Can't distinguish CC1 window A vs CC1 window B

**Business Impact:**
- Coordination confusion (which CC1 has Task X?)
- Resource conflicts (two CC1s working on same task)
- Audit trail incomplete (which session made change Y?)
- Impossible to debug multi-session issues

---

## Solution: GPS (Global Positioning System) for Agent Sessions

### Core Concept

**Every session gets:**
1. **Unique Session ID** - UUID or timestamp-based
2. **Session Type** - CC1/CC2/CU1/CU2/GH/CG/GG
3. **Environment** - Kitty/Cursor/Background/Cloud
4. **Parent PID** - Terminal/IDE process ID
5. **Started Timestamp** - ISO 8601 UTC
6. **Working Directory** - Current workspace
7. **Hostname** - Machine identifier

**Format:**
```
SESSION_ID="cc1-kitty-<hostname>-<pid>-<timestamp>"
# Example: cc1-kitty-macbook-12345-1762231500
```

---

## Architecture Components

### 1. Session Registry (SSOT)
**File:** `/Users/nguythe/DevAge/bus/session_registry.jsonl`

**Entry Format:**
```json
{
  "session_id": "cc1-kitty-macbook-12345-1762231500",
  "agent_name": "Claude Code 1",
  "environment": "kitty",
  "parent_pid": 12345,
  "started": "2025-11-04T04:45:00Z",
  "working_dir": "/Users/nguythe/DevAge",
  "hostname": "macbook",
  "status": "ACTIVE",
  "last_heartbeat": "2025-11-04T04:50:00Z",
  "tasks_assigned": ["T1.1", "T1.3"],
  "correlation_ids": ["cc1-task-123", "cc1-task-456"]
}
```

### 2. Session Init Script
**File:** `bus/gps_session_init.sh`

**Function:**
- Detects environment (Kitty/Cursor/Terminal)
- Generates unique SESSION_ID
- Registers session in registry
- Exports SESSION_ID to environment
- Posts HELLO message to Team Bus

**Usage:**
```bash
# Add to ~/.zshrc
source /Users/nguythe/DevAge/bus/gps_session_init.sh
```

### 3. Modified AutoBus Hook
**Update:** `~/.claude/hooks/bus_background_monitor.sh`

**Changes:**
- Include SESSION_ID in all Team Bus messages
- Register heartbeat with SESSION_ID
- Track tasks per session
- Enable multi-session coordination

### 4. Background Agent GPS
**Update:** All autonomous agents include SESSION_ID

**Parent Session Tracking:**
```python
# When background agent starts:
self.parent_session_id = os.getenv('SESSION_ID', 'unknown')
self.spawned_by = os.getenv('SPAWNED_BY', 'manual')
```

### 5. Cloud Agent GPS
**Environment Variables:**
- CLOUD_SESSION_ID
- CLOUD_PROVIDER (GitHub Actions/Render/etc)
- CLOUD_RUN_ID
- CLOUD_COMMIT_SHA

---

## Implementation Plan

### Phase 1: Core Infrastructure (30 minutes)
1. Create session_registry.jsonl
2. Write gps_session_init.sh
3. Test session ID generation
4. Verify registry writes

### Phase 2: Integration (45 minutes)
1. Update AutoBus hook with SESSION_ID
2. Update autonomous agents with parent tracking
3. Add SESSION_ID to bus message format
4. Test multi-session scenario

### Phase 3: Global Deployment (15 minutes)
1. Add to ~/.zshrc
2. Add to Cursor init
3. Add to Kitty config
4. Test all environments

### Phase 4: Validation (30 minutes)
1. Start 2 CC sessions in different Kitty windows
2. Start 1 Cursor session
3. Launch background agent
4. Verify all have unique SESSION_IDs
5. Verify Team Bus messages show session attribution
6. Verify no ambiguity in coordination

---

## Success Criteria

**Zero Ambiguity Test:**
```bash
# Scenario: 2 CC1 sessions + 1 CU1 session + 1 background agent
# All 4 should have distinct SESSION_IDs

# Test 1: Session Registry
cat bus/session_registry.jsonl | jq -r '.session_id' | sort | uniq -c
# Expected: 4 unique IDs

# Test 2: Team Bus Attribution
gh issue view 216 --json comments | jq '.comments[-10:]' | grep session_id
# Expected: Each message has unique session_id field

# Test 3: Task Assignment Clarity
grep "T1.3" bus/session_registry.jsonl
# Expected: Shows WHICH session_id has T1.3 assigned
```

**Pass Criteria:**
- 100% sessions have unique IDs
- 100% bus messages include session_id
- 0% ambiguity in task attribution

---

## NNP Assessment

**Value:** 0.9 (eliminates critical coordination ambiguity)
**Cost:** 0.2 (2 hours implementation)
**Reliability:** 0.95 (simple UUID-based system)

**NNP:** 0.88 (KEEP - high value)

---

**Ready to implement?**
