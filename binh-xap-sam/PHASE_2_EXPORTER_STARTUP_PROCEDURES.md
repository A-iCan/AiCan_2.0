# Phase 2: Exporter Startup Procedures
**Date:** 2025-10-31T23:50:00Z
**Status:** READY FOR EXECUTION (Awaiting Tu Approval)
**Lead:** CDs (Claude Developer)
**Validator:** CU1 (Testing & Validation)

---

## EXPORTER STARTUP ROADMAP

### Found Exporter Files

**Primary Exporter (Active AiCan_2.0):**
```
Location: /Users/nguythe/DevAge/projects/AiCan_2.0/aican/monitoring/metrics_exporter.py
Type: Prometheus Metrics Exporter
Purpose: Comprehensive metrics export for monitoring
Status: ✅ READY
```

**Archive Exporter (Reference):**
```
Location: /Users/nguythe/DevAge/archive/AiDP_repo_20251010/core/monitoring/prometheus_exporter.py
Type: Alternative Prometheus Exporter
Purpose: Legacy/reference implementation
Status: 🔄 Available if needed
```

---

## EXPORTER ANALYSIS

### Metrics Exporter Architecture

**Key Components:**
- `MetricType` enum: Counter, Gauge, Histogram, Info
- `MetricDefinition`: Metric schema with labels and buckets
- `BaseMetricsCollector`: Abstract base interface
- `WorkflowMetricsCollector`: Workflow execution metrics
- Prometheus client integration with fallback support

**Features:**
- ✅ Prometheus prometheus_client library support
- ✅ Auto-install of dependencies if missing
- ✅ Mock implementations for when prometheus_client unavailable
- ✅ Abstract collector interface for extensibility
- ✅ Workflow metrics collection (total_workflows, completion times, etc.)

**Dependencies:**
```python
# Required:
- prometheus_client (auto-installed if missing)

# Optional (for workflow metrics):
- workflow_executor (injected at runtime)
```

---

## STARTUP PROCEDURES

### Pre-Startup Checklist

**Before starting ANY exporter:**

- [ ] Python 3.8+ available: `python3 --version`
- [ ] Prometheus running: `curl -s http://127.0.0.1:9090/api/v1/targets`
- [ ] Required ports free:
  ```bash
  # Check ports 9104, 9105, 9201-9203
  netstat -an | grep -E "9104|9105|920[1-3]"
  # Should show no LISTEN entries (ports free)
  ```
- [ ] prometheus_client installed: `python3 -c "from prometheus_client import CollectorRegistry; print('✅ installed')"`

**If prometheus_client missing:**
```bash
pip3 install prometheus-client
```

---

### Procedure 1: Start Unified Agents Exporter (Port 9104)

**Purpose:** CC, CD, TAA agent metrics

**File:** `/Users/nguythe/DevAge/projects/AiCan_2.0/aican/monitoring/metrics_exporter.py`

**Startup Command:**
```bash
# Option A: Direct Python (debug mode - see all output)
cd /Users/nguythe/DevAge/projects/AiCan_2.0
python3 aican/monitoring/metrics_exporter.py --port 9104 --name "unified_metrics"

# Option B: Background mode (recommended for production)
cd /Users/nguythe/DevAge/projects/AiCan_2.0
nohup python3 aican/monitoring/metrics_exporter.py --port 9104 --name "unified_metrics" \
  > /tmp/exporter_9104.log 2>&1 &
echo $! > /tmp/exporter_9104.pid
```

**Expected Output:**
```
Starting Prometheus exporter on port 9104
Listening on 127.0.0.1:9104/metrics
Ready for Prometheus scraping
```

**Verification (CU1):**
```bash
# 1. Check port binding
lsof -i :9104
# Should show: python (or your process)

# 2. Test metrics endpoint
curl -s http://127.0.0.1:9104/metrics | head -20
# Should return Prometheus format metrics

# 3. Check Prometheus sees it
curl -s http://127.0.0.1:9090/api/v1/targets | \
  jq '.data.activeTargets[] | select(.labels.job == "aican_unified_agents") | .health'
# Should return: "up" (not "down")
```

---

### Procedure 2: Start Validators Exporter (Port 9105)

**Purpose:** Validator agent health metrics

**Startup Command:**
```bash
# Option A: Direct Python
python3 aican/monitoring/metrics_exporter.py --port 9105 --name "validators_metrics"

# Option B: Background mode
nohup python3 aican/monitoring/metrics_exporter.py --port 9105 --name "validators_metrics" \
  > /tmp/exporter_9105.log 2>&1 &
echo $! > /tmp/exporter_9105.pid
```

**Expected Behavior:**
- Starts validator agent metrics collection
- Responds on port 9105/metrics
- Prometheus scrapes every 5 seconds

**Verification (CU1):**
```bash
# Port binding
lsof -i :9105

# Metrics endpoint
curl -s http://127.0.0.1:9105/metrics | head -20

# Prometheus integration
curl -s 'http://127.0.0.1:9090/api/v1/targets' | \
  jq '.data.activeTargets[] | select(.labels.job == "comprehensive_agents_validators") | .health'
```

---

### Procedure 3: Start S2 Agents Exporters (Ports 9201-9203)

**Purpose:** S2 system agent monitoring (3 instances)

**Startup Commands:**
```bash
# Instance 1 (Port 9201)
nohup python3 aican/monitoring/metrics_exporter.py --port 9201 --name "s2_agents_1" \
  > /tmp/exporter_9201.log 2>&1 &
echo $! > /tmp/exporter_9201.pid

# Instance 2 (Port 9202)
nohup python3 aican/monitoring/metrics_exporter.py --port 9202 --name "s2_agents_2" \
  > /tmp/exporter_9202.log 2>&1 &
echo $! > /tmp/exporter_9202.pid

# Instance 3 (Port 9203)
nohup python3 aican/monitoring/metrics_exporter.py --port 9203 --name "s2_agents_3" \
  > /tmp/exporter_9203.log 2>&1 &
echo $! > /tmp/exporter_9203.pid
```

**Expected Behavior:**
- 3 independent exporter instances
- Each on separate port (9201, 9202, 9203)
- Prometheus scrapes all 3 concurrently

**Verification (CU1):**
```bash
# Check all 3 ports binding
netstat -an | grep -E "920[1-3]"

# Test all 3 metrics endpoints
for port in 9201 9202 9203; do
  echo "=== Port $port ==="
  curl -s http://127.0.0.1:$port/metrics | head -5
done

# Prometheus target health
curl -s http://127.0.0.1:9090/api/v1/targets | \
  jq '.data.activeTargets[] | select(.labels.job == "s2_agents") | {instance: .labels.instance, health: .health}'
```

---

## COMPLETE STARTUP SCRIPT

**For CDs to execute (all exporters in sequence):**

```bash
#!/bin/bash

echo "╔════════════════════════════════════════════════════════════╗"
echo "║     PHASE 2: AGENT METRICS EXPORTERS STARTUP                ║"
echo "║         Starting all 5 exporter instances...                ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

cd /Users/nguythe/DevAge/projects/AiCan_2.0 || {
  echo "❌ FAILED: Cannot cd to AiCan_2.0"
  exit 1
}

# Pre-startup checks
echo "🔍 Pre-startup validation..."
python3 -c "from prometheus_client import CollectorRegistry; print('✅ prometheus_client available')" || {
  echo "⚠️  Installing prometheus_client..."
  pip3 install prometheus-client
}

# Start all exporters
echo ""
echo "🚀 Starting exporters..."

# 1. Unified Agents (9104)
echo "1️⃣  Starting unified_agents exporter on port 9104..."
nohup python3 aican/monitoring/metrics_exporter.py --port 9104 --name "unified_metrics" \
  > /tmp/exporter_9104.log 2>&1 &
PID_9104=$!
echo $PID_9104 > /tmp/exporter_9104.pid
echo "   Started with PID: $PID_9104"

# 2. Validators (9105)
echo "2️⃣  Starting validators exporter on port 9105..."
nohup python3 aican/monitoring/metrics_exporter.py --port 9105 --name "validators_metrics" \
  > /tmp/exporter_9105.log 2>&1 &
PID_9105=$!
echo $PID_9105 > /tmp/exporter_9105.pid
echo "   Started with PID: $PID_9105"

# 3. S2 Agents (9201-9203)
echo "3️⃣  Starting s2_agents exporters on ports 9201-9203..."
for port in 9201 9202 9203; do
  nohup python3 aican/monitoring/metrics_exporter.py --port $port --name "s2_agents_$port" \
    > /tmp/exporter_${port}.log 2>&1 &
  PID=$!
  echo $PID > /tmp/exporter_${port}.pid
  echo "   Port $port started with PID: $PID"
done

# Wait for startup
echo ""
echo "⏳ Waiting 5 seconds for exporters to initialize..."
sleep 5

# Verify
echo ""
echo "🔍 Verifying exporters..."
for port in 9104 9105 9201 9202 9203; do
  if lsof -i :$port > /dev/null 2>&1; then
    echo "✅ Port $port: LISTENING"
  else
    echo "❌ Port $port: NOT LISTENING"
  fi
done

echo ""
echo "📊 Testing metrics endpoints..."
for port in 9104 9105 9201 9202 9203; do
  metrics_count=$(curl -s http://127.0.0.1:$port/metrics 2>/dev/null | wc -l)
  if [ $metrics_count -gt 0 ]; then
    echo "✅ Port $port: Returning metrics ($metrics_count lines)"
  else
    echo "❌ Port $port: No metrics returned"
  fi
done

echo ""
echo "════════════════════════════════════════════════════════════"
echo "✅ STARTUP COMPLETE"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "All exporters started. Prometheus will scrape every 5 seconds."
echo ""
echo "Log files:"
echo "  - /tmp/exporter_9104.log (Unified Agents)"
echo "  - /tmp/exporter_9105.log (Validators)"
echo "  - /tmp/exporter_920[1-3].log (S2 Agents)"
echo ""
echo "PID files:"
echo "  - /tmp/exporter_910[45].pid"
echo "  - /tmp/exporter_920[1-3].pid"
echo ""
echo "Next: CU1 to run full validation test suite"
```

---

## SHUTDOWN PROCEDURES

**If exporters need to be stopped:**

```bash
#!/bin/bash

echo "Stopping all exporters..."

# Kill by PID
for port in 9104 9105 9201 9202 9203; do
  if [ -f /tmp/exporter_${port}.pid ]; then
    PID=$(cat /tmp/exporter_${port}.pid)
    kill $PID 2>/dev/null && echo "✅ Port $port (PID $PID): Stopped"
  fi
done

# Fallback: kill by port
for port in 9104 9105 9201 9202 9203; do
  fuser -k ${port}/tcp 2>/dev/null && echo "✅ Port $port: Force killed"
done

echo "✅ All exporters stopped"
```

---

## CU1 TESTING PLAN

Once exporters are running, CU1 executes:

### Test 1: Port Binding Verification
```bash
# All 5 ports must be LISTENING
netstat -an | grep -E "910[45]|920[1-3]" | grep LISTEN
# Expected: 5 LISTEN entries
```

### Test 2: Metrics Endpoint Verification
```bash
# Each port must return Prometheus format metrics
for port in 9104 9105 9201 9202 9203; do
  curl -s http://127.0.0.1:$port/metrics | grep -q "# HELP"
  if [ $? -eq 0 ]; then
    echo "✅ Port $port: Valid Prometheus metrics"
  else
    echo "❌ Port $port: Invalid metrics format"
  fi
done
```

### Test 3: Prometheus Integration
```bash
# Prometheus must see all targets as "up"
curl -s http://127.0.0.1:9090/api/v1/targets | \
  jq '.data.activeTargets[] | select(.labels.job | test("aican|s2")) |
  {job: .labels.job, instance: .labels.instance, health: .health}'
# Expected: All showing "health": "up"
```

### Test 4: Metric Availability
```bash
# Key metrics must be available
curl -s 'http://127.0.0.1:9090/api/v1/query?query=aican_agent_info' | \
  jq '.data.result | length'
# Expected: count > 0
```

### Test 5: Data Flow End-to-End
```bash
# Verify metrics flowing: Agent → Exporter → Prometheus → Query
# Should show agent info with labels
curl -s 'http://127.0.0.1:9090/api/v1/query?query=aican_agent_info' | \
  jq '.data.result[0]'
```

---

## SUCCESS CRITERIA

**Phase 2 Complete when:**
- [ ] All 5 exporters running on correct ports
- [ ] All 5 ports showing LISTEN status
- [ ] Prometheus seeing all targets as "up"
- [ ] Metrics available in Prometheus queries
- [ ] Data flowing end-to-end
- [ ] CU1 validation complete
- [ ] Status posted to message bus

---

## APPROVAL & EXECUTION GATE

**This document is READY but BLOCKED on:**
1. ✋ **Tu approval** - Explicit signal to proceed with Phase 2
2. ⏳ **Awaiting directive** - User confirmation to start exporters

**When approval received:**
- CDs executes complete startup script (all 5 exporters)
- CU1 runs validation test suite (all 5 tests)
- Upon passing: Phase 3 (Grafana/Streamlit deployment)

---

**Document Status:** ✅ READY FOR EXECUTION
**Next Action:** Await Tu approval → CDs executes → CU1 validates → Phase 3 begins

