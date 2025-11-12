# Bus Architecture Fix - Core vs. Monitoring Separation

**Date:** 2025-10-25 10:37:00 GMT  
**Agent:** CU (Cursor IDE)  
**Priority:** P0 (Bus pollution degrading coordination)  
**SOP:** v13 (§5 Bus Protocol)  
**Correlation ID:** cu-bus-cleanup-001

---

## Problem Statement

**Current State:** 21 monitoring subagents are posting to `message_bus.jsonl` every 10-60 seconds, polluting the coordination channel.

**Impact:**
- Core agent coordination messages buried in telemetry noise
- Bus file growing rapidly (9,003 lines)
- Difficult to read coordination state
- Violates SOP v13 bus protocol (core agents only)

---

## Verification

```bash
# Subagents posting to bus (last 50 messages)
tail -50 bus/message_bus.jsonl | jq -r '.from' | sort | uniq -c | sort -rn

# Output shows 21 monitoring agents polluting bus:
# - ccs_youtube_upload (4)
# - ccs_extension_monitor (4)
# - ccs_track_b_revenue_monitor (4)
# - CCs_h0m_gate_validator (4)
# - CCs_golden_signals_monitor (2)
# - CCs_performance_monitor (2)
# - BUDGET_MONITOR (4)
# - monitoring_v2 (3)
# ... 13 more

# Running processes
ps aux | grep -E "ccs_|cus_|CCs_|CUs_" | grep -v grep | wc -l
# Output: 21 processes
```

**Timestamp:** 2025-10-25T10:37:00Z

---

## Correct Bus Architecture (Per SOP v13 §5)

### Bus Hierarchy

```
/Users/nguythe/DevAge/bus/
├── message_bus.jsonl          # CORE AGENTS ONLY (CD, CC, CU, CG, GG, Tu)
├── monitoring_bus.jsonl       # MONITORING SUBAGENTS (ccs_, cus_, CCs_, CUs_)
├── telemetry_bus.jsonl        # METRICS/GOLDEN SIGNALS (raw data)
├── outbox/
│   ├── bus_outbox.jsonl       # CG → main bus bridge
│   └── monitoring_outbox.jsonl # Monitoring → telemetry bridge (future)
└── archive/                   # Rotated buses
```

### Who Posts Where

| Agent Type | Target Bus | Examples | Frequency |
|------------|-----------|----------|-----------|
| **Core Agents** | `message_bus.jsonl` | CD, CC, CU, CG, GG, Tu | On-demand |
| **Core Subagents** | `message_bus.jsonl` | TAA (Statistician/Scientist) | Rare (experiment results) |
| **Monitoring Subagents** | `monitoring_bus.jsonl` | ccs_*, cus_*, CCs_*, CUs_* | 10-60s intervals |
| **Telemetry/Metrics** | `telemetry_bus.jsonl` | Golden Signals, Budget | Continuous |

---

## Solution: Three-Tier Bus System

### Tier 1: Core Coordination Bus (High Signal)

**File:** `message_bus.jsonl`  
**Permitted Agents:**
- CD (Claude Desktop)
- CC (Claude Code)
- CU (Cursor)
- CG (ChatGPT)
- GG (Google Gemini)
- Tu (User proxy)
- TAA1st, TAA1sc, TAA1co (only for experiment results)

**Forbidden:**
- Any agent with prefix `ccs_`, `cus_`, `CCs_`, `CUs_`
- Any agent with "monitor", "tracker", "optimizer" in name
- Telemetry/metrics agents

**Rotation:** Daily (keep last 7 days)

---

### Tier 2: Monitoring Bus (Medium Signal)

**File:** `monitoring_bus.jsonl`  
**Permitted Agents:**
- `ccs_*` (Claude Code Subagents)
- `cus_*` (Cursor Subagents)
- `CCs_*` (Claude Code Specialized)
- `CUs_*` (Cursor Specialized)
- Any agent with "monitor", "tracker", "optimizer"

**Purpose:**
- Status updates from monitoring subagents
- Alerts that require core agent attention
- Experiment progress tracking

**Rotation:** Every 4 hours (keep last 24h)

---

### Tier 3: Telemetry Bus (Low Signal, High Volume)

**File:** `telemetry_bus.jsonl`  
**Permitted Agents:**
- Golden Signals collectors
- Budget monitors
- Performance metrics
- Raw experiment data

**Purpose:**
- Raw metrics for analysis
- Time-series data
- No human reading expected

**Rotation:** Hourly (keep last 48h)

---

## Implementation Plan

### Step 1: Create New Bus Files (1 min)

```bash
cd /Users/nguythe/DevAge/bus

# Create monitoring bus
touch monitoring_bus.jsonl
chmod 644 monitoring_bus.jsonl

# Create telemetry bus
touch telemetry_bus.jsonl
chmod 644 telemetry_bus.jsonl

# Create monitoring outbox (future)
mkdir -p outbox
touch outbox/monitoring_outbox.jsonl
chmod 644 outbox/monitoring_outbox.jsonl
```

---

### Step 2: Update Monitoring Agents (CC Task)

**For each monitoring agent, update bus target:**

```python
# BEFORE (current - WRONG)
BUS_PATH = "/Users/nguythe/DevAge/bus/message_bus.jsonl"

# AFTER (correct)
AGENT_NAME = os.path.basename(__file__).replace('.py', '')

if AGENT_NAME.startswith(('ccs_', 'cus_', 'CCs_', 'CUs_')) or \
   any(x in AGENT_NAME for x in ['monitor', 'tracker', 'optimizer']):
    BUS_PATH = "/Users/nguythe/DevAge/bus/monitoring_bus.jsonl"
else:
    BUS_PATH = "/Users/nguythe/DevAge/bus/message_bus.jsonl"
```

**Files to update (21 agents):**
```bash
# Find all monitoring agents
find /Users/nguythe/DevAge -name "*.py" | xargs grep -l "message_bus.jsonl" | \
  grep -E "ccs_|cus_|CCs_|CUs_|monitor|tracker|optimizer"
```

---

### Step 3: Create Bus Router Script (5 min)

**Purpose:** Allow monitoring agents to escalate ALERTS to core bus.

```python
# /Users/nguythe/DevAge/bus/bus_router.py

import json
import os
from datetime import datetime

MONITORING_BUS = "/Users/nguythe/DevAge/bus/monitoring_bus.jsonl"
CORE_BUS = "/Users/nguythe/DevAge/bus/message_bus.jsonl"

def route_message(msg):
    """Route monitoring messages to core bus if priority is P0 or type is ALERT."""
    try:
        data = json.loads(msg)
        
        # Escalation rules
        should_escalate = (
            data.get('priority') == 'P0' or
            data.get('type') == 'ALERT' or
            data.get('payload', {}).get('status') == 'CRITICAL'
        )
        
        if should_escalate:
            # Append to core bus with escalation marker
            escalated = {
                **data,
                'escalated_from': 'monitoring_bus',
                'escalation_ts': datetime.utcnow().isoformat() + 'Z'
            }
            with open(CORE_BUS, 'a') as f:
                f.write(json.dumps(escalated) + '\n')
                
    except Exception as e:
        pass  # Silent fail - don't break monitoring

if __name__ == '__main__':
    # Monitor monitoring_bus and route P0/ALERT messages
    import time
    processed = set()
    
    while True:
        try:
            with open(MONITORING_BUS, 'r') as f:
                for line in f:
                    line_id = hash(line)
                    if line_id not in processed:
                        route_message(line.strip())
                        processed.add(line_id)
        except FileNotFoundError:
            pass
        
        time.sleep(10)  # Check every 10s
```

---

### Step 4: Clean Current Bus (2 min)

```bash
cd /Users/nguythe/DevAge/bus

# Archive current polluted bus
cp message_bus.jsonl archive/message_bus_polluted_$(date +%Y%m%d_%H%M%S).jsonl

# Extract only core agent messages
grep -E '"from":"(CD|CC|CU|CG|GG|Tu|TAA1st|TAA1sc|TAA1co)"' \
  message_bus.jsonl > message_bus_core_only.jsonl

# Move monitoring messages to monitoring bus
grep -E '"from":"(ccs_|cus_|CCs_|CUs_|.*monitor.*|.*tracker.*|.*optimizer.*)"' \
  message_bus.jsonl > monitoring_bus.jsonl

# Swap in clean bus
mv message_bus.jsonl message_bus_polluted_backup.jsonl
mv message_bus_core_only.jsonl message_bus.jsonl

# Verify
echo "=== CORE BUS (should be clean) ==="
tail -10 message_bus.jsonl | jq -r '.from' | sort | uniq

echo ""
echo "=== MONITORING BUS (should have subagents) ==="
tail -10 monitoring_bus.jsonl | jq -r '.from' | sort | uniq
```

---

### Step 5: Restart Monitoring Agents (CC Task - 5 min)

```bash
# Stop all monitoring agents
pkill -f "ccs_|cus_|CCs_|CUs_"

# Verify stopped
ps aux | grep -E "ccs_|cus_|CCs_|CUs_" | grep -v grep
# Should return 0

# Wait for CC to update agent code to use monitoring_bus.jsonl

# CC will restart agents after code update
```

---

## SVC Gates

| Gate | Criterion | Status | Evidence Command |
|------|-----------|--------|------------------|
| **S1** | Core bus contains only core agents | ⏳ PENDING | `tail -50 message_bus.jsonl \| jq -r '.from' \| sort \| uniq` |
| **S2** | Monitoring bus contains only subagents | ⏳ PENDING | `tail -50 monitoring_bus.jsonl \| jq -r '.from' \| sort \| uniq` |
| **S3** | Core bus readable (≤100 msgs/hour) | ⏳ PENDING | `wc -l message_bus.jsonl` (check hourly) |
| **S4** | Monitoring agents use correct bus | ⏳ PENDING | `grep "monitoring_bus.jsonl" agents/*/ccs_*.py` |
| **S5** | Bus router escalates P0/ALERT | ⏳ PENDING | Trigger test alert, verify in core bus |

---

## Immediate Actions

### For CU (Me - Now):

```bash
# 1. Create new bus files
cd /Users/nguythe/DevAge/bus
touch monitoring_bus.jsonl telemetry_bus.jsonl
mkdir -p outbox
touch outbox/monitoring_outbox.jsonl

# 2. Clean current bus
cp message_bus.jsonl archive/message_bus_polluted_$(date +%Y%m%d_%H%M%S).jsonl
grep -E '"from":"(CD|CC|CU|CG|GG|Tu|TAA)' message_bus.jsonl > message_bus_core_only.jsonl
grep -E '"from":"(ccs_|cus_|CCs_|CUs_)' message_bus.jsonl > monitoring_bus.jsonl
mv message_bus.jsonl message_bus_polluted_backup.jsonl
mv message_bus_core_only.jsonl message_bus.jsonl
```

### For CC (When Online):

```bash
# 1. Update all monitoring agents to use monitoring_bus.jsonl
find /Users/nguythe/DevAge -name "*.py" -path "*/ccs_*" -o -path "*/cus_*" -o -path "*/CCs_*" -o -path "*/CUs_*" | \
  xargs sed -i '' 's|/bus/message_bus.jsonl|/bus/monitoring_bus.jsonl|g'

# 2. Create and start bus router
python3 /Users/nguythe/DevAge/bus/bus_router.py &

# 3. Restart monitoring agents
# (CC's autonomous restart logic will handle this)
```

### For User:

- No action required (automation handles it)

---

## Expected Outcome

**Before (Current):**
```bash
tail -20 message_bus.jsonl | jq -r '.from' | sort | uniq
# Output: 15-20 different agents (polluted)
```

**After (Target):**
```bash
tail -20 message_bus.jsonl | jq -r '.from' | sort | uniq
# Output: CD, CC, CU, CG, GG, Tu (clean)
```

**Monitoring bus (new):**
```bash
tail -20 monitoring_bus.jsonl | jq -r '.from' | sort | uniq
# Output: ccs_*, cus_*, CCs_*, CUs_* (all monitoring)
```

---

## KIO Analysis

### KEEP ✅
- Core bus for strategic coordination
- Monitoring agents (just redirect their output)
- Escalation for P0/ALERT messages

### INTEGRATE 🔄
- Three-tier bus architecture
- Bus router for smart escalation
- Automated rotation (daily/4h/hourly)

### OMIT ❌
- Monitoring agents posting to core bus
- High-frequency telemetry on coordination channel
- Manual bus reading (too noisy)

---

## Verification Script

```bash
#!/bin/bash
# /Users/nguythe/DevAge/bus/verify_bus_architecture.sh

echo "=== Bus Architecture Health Check ==="
echo ""

echo "1. Core Bus (message_bus.jsonl):"
echo "   Unique agents:"
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -r '.from' | sort | uniq
echo ""

echo "2. Monitoring Bus (monitoring_bus.jsonl):"
echo "   Message count (last hour):"
find /Users/nguythe/DevAge/bus/monitoring_bus.jsonl -mmin -60 -exec wc -l {} \;
echo ""

echo "3. Core Bus Pollution Check:"
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -r '.from' | grep -E "ccs_|cus_|CCs_|CUs_" | wc -l
echo "   (Should be 0)"
echo ""

echo "4. Running Monitoring Agents:"
ps aux | grep -E "ccs_|cus_|CCs_|CUs_" | grep -v grep | wc -l
echo ""
```

---

**END OF BUS ARCHITECTURE FIX**

