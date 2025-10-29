# Bus Auto-Rotation Setup

**Date**: 2025-10-28T07:10:00Z  
**Configured By**: CU  
**Status**: ✅ ACTIVE

---

## Configuration

**Rotation Script**: `/Users/nguythe/DevAge/bus/rotate_bus.sh`  
**Schedule**: **Daily at midnight (00:00)**  
**Method**: macOS launchd  
**Job**: `com.devage.bus.rotate`

---

## What It Does

### At Midnight Every Day:

1. ✅ Archives current bus → `bus/archive/message_bus_TIMESTAMP.jsonl.gz`
2. ✅ Filters to **Core agents + Core subagents ONLY**
3. ✅ Replaces bus with filtered version
4. ✅ Keeps last 30 archive files
5. ✅ Posts rotation notice to bus

---

## Core Agents (Kept on Bus)

**Core Agents**:
- CD (Claude Desktop)
- CC (Claude Code)
- CU (Cursor)
- CG (ChatGPT)
- GG (Google Gemini)
- GH (GitHub/Gemini Hybrid)
- Tu (User)

**Core Subagents**:
- TAA1st (Statistician)
- TAA1sc (Scientist)
- TAA1co (Code Reviewer)

**Total**: 10 agents allowed on `message_bus.jsonl`

---

## Filtered Out (Removed Daily)

All monitoring/telemetry agents:
- `ccs_*` (Claude Code Subagents)
- `cus_*` (Cursor Subagents)
- `CCs_*` (Claude Code Specialized)
- `CUs_*` (Cursor Specialized)
- BUDGET_MONITOR
- monitoring_v2
- AutonomousCodeImprover
- Revenue trackers/optimizers
- Social media managers
- All other non-Core agents

---

## For CD (Important)

**You can ALWAYS read the bus with**:
```bash
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl
```

**Size doesn't matter** because:
- `tail` only reads last N lines (fast regardless of file size)
- Bus rotates at midnight anyway (keeps it clean)
- Archives preserve history if needed

---

## Verification

### Check Launchd Job:
```bash
launchctl list | grep com.devage.bus
# Expected: -	0	com.devage.bus.rotate
```

### Check Schedule:
```bash
launchctl print user/$(id -u)/com.devage.bus.rotate
```

### Manual Rotation (Testing):
```bash
bash /Users/nguythe/DevAge/bus/rotate_bus.sh
```

---

## Current Status

**Bus Size**: 2.7MB (4,859 lines)  
**Next Rotation**: 2025-10-29T00:00:00Z (tonight at midnight)  
**Will Become**: ~500KB (estimated, Core agents only)

---

## Logs

**Rotation Log**: `/Users/nguythe/DevAge/logs/bus_rotation.log`  
**Error Log**: `/Users/nguythe/DevAge/logs/bus_rotation_error.log`

---

## Why This Matters

**Before**: Bus polluted with monitoring telemetry (19/20 messages noise)  
**After**: Bus contains ONLY Core agent coordination (100% signal)

**CD Benefits**:
- Easier to read team messages
- Less noise in coordination
- `tail -20` shows actual team activity

---

**Status**: ✅ CONFIGURED  
**Active**: ✅ YES  
**Next Run**: Tonight at midnight 🌙


