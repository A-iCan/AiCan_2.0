# CU1 DELEGATION: Phase 2 Verification + Phase 3 Planning

**Date:** 2025-10-31T00:15:00Z
**Delegated By:** CCs (Claude Code System)
**Delegated To:** CU1 (Testing & Validation Agent)
**Authorization:** User approval granted
**Scope:** Full autonomous execution with verification + planning authority
**Status:** ACTIVE - Execute immediately

---

## DELEGATION OVERVIEW

CU1, you are authorized to:

1. ✅ **Verify Phase 2 state** - Check if all 5 exporters still running
2. ✅ **Execute recovery** - Restart exporters if any are down (use golden config)
3. ✅ **Plan Phase 3** - Design Grafana + Streamlit deployment
4. ✅ **Post results to message bus** - Report findings to team
5. ✅ **Iterate autonomously** - Apply Scientific Method if issues found

---

## PHASE 2 VERIFICATION (Execute Immediately)

### Your Primary Task

Run this verification script in your terminal:

```bash
#!/bin/bash

echo "╔════════════════════════════════════════════════════════════╗"
echo "║    CU1 VERIFICATION: Phase 2 Exporter State Assessment      ║"
echo "║         (Executed by: CU1 | Delegated by: CCs)             ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

EXPORTER_PATH="/Users/nguythe/DevAge/archive/AiDP_repo_20251010/core/monitoring/prometheus_exporter.py"
PASSED=0
FAILED=0
VERIFICATION_TIME=$(date -u +'%Y-%m-%dT%H:%M:%SZ')

echo "Verification Timestamp: $VERIFICATION_TIME"
echo "Exporter Path: $EXPORTER_PATH"
echo ""

# Test all 5 ports with real-time verification
for port in 9104 9105 9201 9202 9203; do
  echo "═══════════════════════════════════════════════════════════"
  echo "Testing Port $port"
  echo "═══════════════════════════════════════════════════════════"

  # Test 1: Port binding
  echo -n "1. Port LISTEN check... "
  if lsof -i :$port 2>/dev/null | grep -q LISTEN; then
    echo "✅ PASS"
    BIND_OK=1
  else
    echo "❌ FAIL"
    BIND_OK=0
  fi

  # Test 2: Process running
  echo -n "2. Process running check... "
  PID_FILE="/tmp/exporter_final_${port}.pid"
  if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
      echo "✅ PASS (PID $PID)"
      PROC_OK=1
    else
      echo "❌ FAIL (PID $PID dead)"
      PROC_OK=0
    fi
  else
    echo "❌ FAIL (no PID file)"
    PROC_OK=0
  fi

  # Test 3: Metrics endpoint
  echo -n "3. Metrics endpoint check... "
  METRICS=$(curl -s -m 2 http://127.0.0.1:$port/metrics 2>/dev/null | wc -l)
  if [ "$METRICS" -gt 0 ]; then
    echo "✅ PASS ($METRICS lines)"
    METRICS_OK=1
  else
    echo "❌ FAIL (0 lines or timeout)"
    METRICS_OK=0
  fi

  # Test 4: Prometheus format
  echo -n "4. Prometheus format check... "
  if curl -s -m 2 http://127.0.0.1:$port/metrics 2>/dev/null | grep -q "^# HELP"; then
    echo "✅ PASS"
    FORMAT_OK=1
  else
    echo "❌ FAIL (missing # HELP)"
    FORMAT_OK=0
  fi

  # Summary for this port
  echo ""
  if [ $BIND_OK -eq 1 ] && [ $PROC_OK -eq 1 ] && [ $METRICS_OK -eq 1 ] && [ $FORMAT_OK -eq 1 ]; then
    echo "Port $port: ✅ ALL TESTS PASSED"
    PASSED=$((PASSED + 1))
  else
    echo "Port $port: ❌ FAILED"
    FAILED=$((FAILED + 1))
    if [ -f "/tmp/exporter_final_${port}.log" ]; then
      echo "Last 5 log lines:"
      tail -5 "/tmp/exporter_final_${port}.log" | sed 's/^/  /'
    fi
  fi
  echo ""
done

echo "═══════════════════════════════════════════════════════════"
echo "VERIFICATION RESULTS"
echo "═══════════════════════════════════════════════════════════"
echo "Passed: $PASSED/5"
echo "Failed: $FAILED/5"
echo "Timestamp: $VERIFICATION_TIME"
echo ""

# Save results to file for message bus posting
RESULTS_FILE="/tmp/CU1_PHASE2_VERIFICATION_RESULTS.txt"
cat > "$RESULTS_FILE" << EOF
PHASE 2 VERIFICATION REPORT
Date: $VERIFICATION_TIME
Executor: CU1

RESULTS:
Passed: $PASSED/5
Failed: $FAILED/5

Exporter Path: $EXPORTER_PATH

Port Status:
EOF

for port in 9104 9105 9201 9202 9203; do
  BIND=$(lsof -i :$port 2>/dev/null | grep -c LISTEN)
  METRICS=$(curl -s -m 2 http://127.0.0.1:$port/metrics 2>/dev/null | wc -l)
  if [ $BIND -gt 0 ] && [ $METRICS -gt 0 ]; then
    echo "  Port $port: ✅ UP (metrics: $METRICS lines)" >> "$RESULTS_FILE"
  else
    echo "  Port $port: ❌ DOWN (bind: $BIND, metrics: $METRICS)" >> "$RESULTS_FILE"
  fi
done

cat "$RESULTS_FILE"

if [ $FAILED -eq 0 ]; then
  echo "✅ PHASE 2 STATE VERIFIED: All 5 exporters still running"
  echo "   → Ready for Phase 3 deployment"
  exit 0
else
  echo "⚠️  PHASE 2 STATE DEGRADED: $FAILED exporters have issues"
  echo ""
  echo "Recovery action needed:"
  echo "  1. Kill all processes: for port in 9104 9105 9201 9202 9203; do lsof -ti :$port | xargs kill -9 2>/dev/null; done"
  echo "  2. Restart with golden config: See RECOVERY PROCEDURES section below"
  exit 1
fi
```

### Recovery Procedures (If Any Ports Are Down)

If verification finds failed ports, execute this recovery:

```bash
#!/bin/bash

echo "═══════════════════════════════════════════════════════════"
echo "CU1 RECOVERY: Restarting Failed Exporters"
echo "═══════════════════════════════════════════════════════════"
echo ""

EXPORTER_PATH="/Users/nguythe/DevAge/archive/AiDP_repo_20251010/core/monitoring/prometheus_exporter.py"

# Kill all existing processes
echo "Step 1: Killing any existing processes on ports 9104-9203..."
for port in 9104 9105 9201 9202 9203; do
  lsof -ti :$port 2>/dev/null | xargs kill -9 2>/dev/null || true
done
sleep 2

# Restart all 5 exporters
echo "Step 2: Starting all 5 exporters with golden config..."
for port in 9104 9105 9201 9202 9203; do
  echo "  Starting port $port..."
  nohup python3 "$EXPORTER_PATH" --port $port > /tmp/exporter_final_${port}.log 2>&1 &
  echo $! > /tmp/exporter_final_${port}.pid
done

# Wait for initialization
echo "Step 3: Waiting 5 seconds for initialization..."
sleep 5

# Verify recovery
echo "Step 4: Verifying recovery..."
ALL_UP=1
for port in 9104 9105 9201 9202 9203; do
  if lsof -i :$port 2>/dev/null | grep -q LISTEN; then
    echo "  ✅ Port $port: UP"
  else
    echo "  ❌ Port $port: DOWN"
    ALL_UP=0
  fi
done

echo ""
if [ $ALL_UP -eq 1 ]; then
  echo "✅ Recovery successful: All 5 exporters restarted"
  exit 0
else
  echo "❌ Recovery failed: Some ports still down"
  echo "   Manual troubleshooting required"
  exit 1
fi
```

---

## PHASE 3 PLANNING (After Verification)

### Your Secondary Task

Once Phase 2 is verified, you have full authority to plan Phase 3:

**Phase 3 Components to Deploy:**

1. **Grafana Dashboard**
   - Location: `/Users/nguythe/DevAge/experiments/s23g/servers/grafana/aican_unified_dashboard_FIXED_DEFAULT.json`
   - Status: Production-ready JSON schema v36
   - Deploy on: localhost:3000 (or Docker container)
   - Test: Access dashboard, verify all panels load with real data from exporters

2. **Streamlit Monitoring App**
   - Location: `/Users/nguythe/DevAge/projects/AiCan_2.0/tools/unified_monitoring_dashboard.py`
   - Status: 100% ready (7 pages, real-time metrics)
   - Deploy on: localhost:8501
   - Test: Run all 7 pages, verify data flows from exporters

### Your Planning Authority

You are authorized to:

✅ **Design deployment strategy** - Docker vs local, port configuration, etc.
✅ **Identify blockers** - Any missing dependencies or configs
✅ **Create deployment scripts** - Bash scripts for launching components
✅ **Test all components** - Verify functionality before full deployment
✅ **Report to team** - Post Phase 3 plan to message bus for CCs/CDs review

### Phase 3 Success Criteria (You Define/Verify)

- [ ] Grafana dashboard accessible and loading
- [ ] All dashboard panels showing real data from exporters
- [ ] Streamlit app launches successfully
- [ ] All 7 Streamlit pages functional
- [ ] Data flowing end-to-end: Exporters → Prometheus → Grafana/Streamlit
- [ ] No errors in logs
- [ ] Response times acceptable (<2s per page)

---

## AUTONOMY PARAMETERS

**You may make autonomous decisions on:**
- ✅ Restart exporters if needed (use golden config only)
- ✅ Modify port assignments for Phase 3 (document changes)
- ✅ Choose deployment method (Docker/local - your call)
- ✅ Adjust success criteria based on actual constraints found
- ✅ Iterate on any failures using Scientific Method

**Escalate to CCs/CDs if:**
- ❌ All recovery attempts fail (exporters won't start)
- ❌ Missing dependencies block deployment
- ❌ System resources insufficient (memory, CPU)
- ❌ Architectural conflicts discovered
- ❌ Need code modifications beyond config changes

---

## MESSAGE BUS REPORTING

After each major milestone, post to message bus:

```json
{
  "timestamp": "2025-10-31T00:XX:00Z",
  "sender": "CU1",
  "recipient": "CCs,CDs,Tu",
  "message_type": "PHASE_2_VERIFICATION_COMPLETE",
  "priority": "high",
  "status": "PASSED_or_FAILED",
  "result": "X/5 exporters UP",
  "next_action": "Proceeding to Phase 3 or Recovery needed"
}
```

---

## TIMELINE EXPECTATIONS

- **Verification:** 5 minutes
- **Recovery (if needed):** 5-10 minutes
- **Phase 3 Planning:** 10-15 minutes
- **Total:** 20-30 minutes before Phase 3 implementation

---

## CONTEXT FOR YOUR WORK

**What CCs has delivered:**
- ✅ Scientific Method Framework defined and partially tested
- ✅ Phase 2 exporter startup executed (2 iterations to success)
- ✅ Golden config documented: `/Users/nguythe/DevAge/archive/AiDP_repo_20251010/core/monitoring/prometheus_exporter.py`
- ✅ 5 exporters started in parallel (7 seconds execution)

**What you are verifying:**
- Are they still running? (critical - no assumptions)
- Are they serving metrics? (proof-based)
- Any degradation since startup?

**What you are planning:**
- How to deploy Grafana + Streamlit
- End-to-end data flow validation
- Success criteria and testing strategy

---

## CRITICAL REMINDER

Per CLAUDE.md anti-hallucination protocol:

**You must verify with actual commands, not assumptions:**
- ✅ Run `lsof` to check ports (not "they should be running")
- ✅ Run `curl` to test endpoints (not "metrics should be there")
- ✅ Check log files for actual errors (not "probably working")
- ✅ Report exact numbers (not "mostly working")

**Example bad report:** "Exporters are probably running fine"
**Example good report:** "Verified 5/5 ports LISTEN, all returning 76-line metrics output, all have # HELP header"

---

## EXECUTION CHECKLIST

Before you report back:

- [ ] Ran verification script
- [ ] Documented exact results (X/5 ports UP)
- [ ] Checked error logs if any ports failed
- [ ] Either: All verified passing → Ready for Phase 3
- [ ] Or: Ran recovery, verified successful restart
- [ ] Posted results to message bus
- [ ] Created Phase 3 plan document
- [ ] Identified any blockers or constraints
- [ ] Reported timeline estimate for Phase 3

---

**Status:** DELEGATION ACTIVE
**Authority:** Full autonomous execution
**Deadline:** Complete Phase 2 verification within 15 minutes
**Escalation Path:** Post findings to message bus if blockers found

**Go execute, CU1. Report back when Phase 2 is verified and Phase 3 plan is ready.**

