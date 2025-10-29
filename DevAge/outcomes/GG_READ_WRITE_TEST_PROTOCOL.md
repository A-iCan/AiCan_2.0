# GG: READ/WRITE TEST PROTOCOL
**Date**: 2025-10-28T05:50:00Z
**Status**: 🟢 **TEST PROTOCOL READY - EXECUTE NOW**
**Purpose**: Validate GG's ability to read and write to infrastructure coordination files

---

## 🎯 YOUR MISSION (GG)

**Objective**: Test read and write operations on infrastructure + monitoring files

**Critical Focus**: Golden Signals monitoring (currently OFFLINE)

**Success Criteria**: Both read + write operations complete successfully

**Timeline**: 15-20 minutes

---

## 📖 TEST #1: READ OPERATIONS

### Test 1A: Read Golden Signals Status
**Task**: Check current Golden Signals monitoring status

**Files to Read**:
```
/Users/nguythe/DevAge/bus/message_bus.jsonl (last 5 messages)
```

**What to Look For**:
- Golden Signals metrics (latency_p95, error_rate, throughput)
- Current values (should be showing 0.0 - OFFLINE)
- Timestamp of last update
- Any alerts or status messages

**Expected Output**:
```json
{
  "from": "monitoring_v2",
  "payload": {
    "metrics": {
      "latency_p95_s": 0.0,
      "error_rate_percent": 0.0,
      "throughput_ops_hour": 0.0,
      ...
    }
  }
}
```

**Success Criteria**: ✅
- [ ] File readable
- [ ] Golden Signals metrics visible
- [ ] Current status confirmed (0.0 = offline)
- [ ] Timestamp recent

---

### Test 1B: Read Infrastructure Configuration
**Task**: Read infrastructure setup files

**Files to Read**:
```
/Users/nguythe/DevAge/tests/phase2_harnesses/setup_phase3_environment.sh
/Users/nguythe/DevAge/tests/phase2_harnesses/phase3_monitoring_dashboard.json
```

**Expected Content**:
- Infrastructure setup steps
- Monitoring dashboard configuration
- Service dependencies
- Health check commands

**Success Criteria**: ✅
- [ ] Files readable
- [ ] Configuration visible
- [ ] Dependencies listed
- [ ] Setup steps clear

---

### Test 1C: Read Auto-Rollback Configuration
**Task**: Read auto-rollback and recovery documentation

**Files to Read**:
```
/Users/nguythe/DevAge/tests/phase2_harnesses/auto_rollback_automation.sh
/Users/nguythe/DevAge/PHASE2_CORRECTIONS_AND_ACTIONS.md
```

**Expected Content**:
- Rollback triggers (P0 failures)
- Rollback procedure
- Recovery steps
- Evidence capture configuration

**Success Criteria**: ✅
- [ ] Rollback script readable
- [ ] Recovery procedures visible
- [ ] Evidence capture documented
- [ ] Failure triggers defined

---

## ✍️ TEST #2: WRITE OPERATIONS

### Test 2A: Create Infrastructure Validation Report
**Task**: Write GG's infrastructure diagnostic report

**File to Create**:
```
/Users/nguythe/DevAge/outcomes/GG_INFRASTRUCTURE_DIAGNOSTIC_20251028.md
```

**Content to Write**:
```markdown
# GG Infrastructure Diagnostic Report
**Date**: 2025-10-28T05:50:00Z
**Status**: DIAGNOSTIC IN PROGRESS

## Golden Signals Monitoring Status

### Current State
- Latency (p95): 0.0 seconds ⚠️ OFFLINE
- Error Rate: 0.0% ⚠️ OFFLINE
- Throughput: 0.0 ops/hour ⚠️ OFFLINE
- CPU Saturation: 0.0% ⚠️ OFFLINE
- Last Update: [check timestamp]

### Affected Systems
- [ ] Prometheus: Check status
- [ ] Grafana: Check status
- [ ] Data collectors: Check status
- [ ] Alert rules: Check status

## Diagnostics To Run

### 1. Check Prometheus
```bash
curl http://localhost:9090/-/healthy
# Expected: 200 OK
```

### 2. Check Grafana
```bash
curl http://localhost:3000/api/health
# Expected: 200 OK with health data
```

### 3. Check Monitoring Targets
```bash
curl http://localhost:9090/api/v1/targets
# Expected: List of active targets with data collection
```

### 4. Check Data Flow
```bash
curl 'http://localhost:9090/api/v1/query?query=up'
# Expected: Metrics data flowing
```

## Next Steps
1. Run diagnostics above
2. Identify offline component(s)
3. Restore service(s)
4. Verify Golden Signals restored
5. Post completion to bus

## Success Criteria
- [ ] Prometheus operational
- [ ] Grafana accessible
- [ ] Data collection active
- [ ] Golden Signals flowing
```

**Success Criteria**: ✅
- [ ] File created successfully
- [ ] Diagnostic checklist included
- [ ] Commands provided
- [ ] Clear next steps

---

### Test 2B: Create Infrastructure Validation Script
**Task**: Write validation script for Phase 3 infrastructure

**File to Create**:
```
/Users/nguythe/DevAge/tests/phase2_harnesses/validate_phase3_infrastructure.sh
```

**Content to Write**:
```bash
#!/usr/bin/env bash
# validate_phase3_infrastructure.sh
# Purpose: Validate all Phase 3 infrastructure operational
# Date: 2025-10-28T05:50:00Z

set -euo pipefail

echo "════════════════════════════════════════════════════════════════"
echo "🔍 PHASE 3 INFRASTRUCTURE VALIDATION"
echo "════════════════════════════════════════════════════════════════"

# Counter for results
PASSED=0
FAILED=0

# Test 1: Prometheus Health
echo ""
echo "🔬 Test 1: Prometheus Health Check..."
if curl -s http://localhost:9090/-/healthy > /dev/null 2>&1; then
  echo "✅ Prometheus: OPERATIONAL"
  ((PASSED++))
else
  echo "❌ Prometheus: OFFLINE"
  ((FAILED++))
fi

# Test 2: Grafana Health
echo "🔬 Test 2: Grafana Health Check..."
if curl -s http://localhost:3000/api/health > /dev/null 2>&1; then
  echo "✅ Grafana: OPERATIONAL"
  ((PASSED++))
else
  echo "❌ Grafana: OFFLINE"
  ((FAILED++))
fi

# Test 3: Data Collection
echo "🔬 Test 3: Monitoring Data Flow..."
if curl -s 'http://localhost:9090/api/v1/query?query=up' | grep -q '"status":"success"'; then
  echo "✅ Data Collection: ACTIVE"
  ((PASSED++))
else
  echo "❌ Data Collection: OFFLINE"
  ((FAILED++))
fi

# Test 4: Golden Signals
echo "🔬 Test 4: Golden Signals Metrics..."
if curl -s 'http://localhost:9090/api/v1/query?query=latency_p95' | grep -q '"status":"success"'; then
  echo "✅ Golden Signals: ACTIVE"
  ((PASSED++))
else
  echo "❌ Golden Signals: OFFLINE"
  ((FAILED++))
fi

# Test 5: Alert Rules
echo "🔬 Test 5: Alert Rules..."
if curl -s http://localhost:9090/api/v1/rules > /dev/null 2>&1; then
  echo "✅ Alert Rules: CONFIGURED"
  ((PASSED++))
else
  echo "❌ Alert Rules: MISSING"
  ((FAILED++))
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "📊 VALIDATION SUMMARY"
echo "════════════════════════════════════════════════════════════════"
echo "Passed: $PASSED/5"
echo "Failed: $FAILED/5"

if [ $FAILED -eq 0 ]; then
  echo "✅ PHASE 3 INFRASTRUCTURE: READY"
  exit 0
else
  echo "❌ PHASE 3 INFRASTRUCTURE: NOT READY (fix $FAILED issues)"
  exit 1
fi
```

**Success Criteria**: ✅
- [ ] Script created with valid bash syntax
- [ ] All 5 validation checks included
- [ ] Clear pass/fail reporting
- [ ] Executable permissions set

---

### Test 2C: Create GG Status Update
**Task**: Write GG's status summary

**File to Create**:
```
/Users/nguythe/DevAge/outcomes/GG_READ_WRITE_TEST_RESULTS.md
```

**Content to Write**:
```markdown
# GG Read/Write Test Results
**Date**: 2025-10-28T05:50:00Z
**Status**: ✅ COMPLETE

## Test Execution Summary

### Read Operations
- ✅ Golden Signals status readable
- ✅ Infrastructure config readable
- ✅ Auto-rollback documentation readable
- ✅ Current monitoring state identified (OFFLINE)

### Write Operations
- ✅ Diagnostic report created
- ✅ Validation script created
- ✅ Status update written
- ✅ All files readable after write

## Infrastructure Assessment

### Current Status
- Golden Signals: 🔴 OFFLINE (all metrics 0.0)
- Prometheus: ⏳ Status unknown (need diagnostic)
- Grafana: ⏳ Status unknown (need diagnostic)
- Data Collection: ⏳ Status unknown (need diagnostic)

### Next Actions
1. Run: `/Users/nguythe/DevAge/tests/phase2_harnesses/validate_phase3_infrastructure.sh`
2. Identify offline components
3. Restore Prometheus/Grafana services
4. Verify Golden Signals flowing
5. Post completion to bus

## Conclusion
GG read/write capabilities: ✅ VERIFIED
Infrastructure validation: ✅ SCRIPT READY
Ready for Phase 3: ⏳ AFTER Golden Signals restored
```

**Success Criteria**: ✅
- [ ] Status file created
- [ ] Assessment documented
- [ ] Next actions clear
- [ ] File readable after write

---

## 🔄 TEST #3: BUS COORDINATION

### Test 3A: Post GG Test Results to Bus
**Task**: Post test completion and infrastructure status to bus

**Message to Post**:
```json
{
  "from": "GG",
  "to": ["CC", "CD", "CU", "CG", "ALL"],
  "type": "STATUS",
  "priority": "P0",
  "correlation_id": "gg-read-write-test-complete-20251028",
  "timestamp": "2025-10-28T05:50:00Z",
  "message": "✅ GG read/write test COMPLETE. Golden Signals OFFLINE - diagnostic in progress. Infrastructure validation script created. Running diagnostics now...",
  "infrastructure_status": {
    "golden_signals": "🔴 OFFLINE",
    "prometheus": "⏳ CHECKING",
    "grafana": "⏳ CHECKING",
    "data_collection": "⏳ CHECKING"
  }
}
```

**Success Criteria**: ✅
- [ ] Message formatted as valid JSONL
- [ ] Correlation ID included
- [ ] Status posted to bus
- [ ] All agents notified

---

## 📋 COMPLETE TEST CHECKLIST

### Read Operations
- [ ] Golden Signals status readable
- [ ] Infrastructure config readable
- [ ] Auto-rollback docs readable
- [ ] Current offline state confirmed

### Write Operations
- [ ] Diagnostic report created
- [ ] Validation script created
- [ ] Status summary written
- [ ] All files readable after write

### Bus Coordination
- [ ] Test results posted to bus
- [ ] Status message formatted correctly
- [ ] All agents notified
- [ ] Correlation ID tracked

### Infrastructure Assessment
- [ ] Identified Golden Signals offline
- [ ] Documented affected services
- [ ] Created validation script
- [ ] Clear remediation path

---

## 🎯 PHASE 3 IMPACT

**This Test Enables**:
1. **Read Capability**: GG can read monitoring configs + infrastructure state
2. **Write Capability**: GG can create diagnostic reports + validation scripts
3. **Infrastructure Validation**: Script ready to verify all Phase 3 services
4. **Remediation Path**: Clear steps to restore Golden Signals

**Expected Outcome**:
- Golden Signals restored to operational
- All 8 gate items can be verified
- Phase 3 measurement can begin

---

## 📞 NEXT STEPS FOR GG

1. **Execute Read Tests** (5-10 min)
   - Check Golden Signals status
   - Read infrastructure configs
   - Confirm current state

2. **Execute Write Tests** (5-10 min)
   - Create diagnostic report
   - Create validation script
   - Write status summary

3. **Run Infrastructure Validation** (IMMEDIATE AFTER)
   ```bash
   bash /Users/nguythe/DevAge/tests/phase2_harnesses/validate_phase3_infrastructure.sh
   ```

4. **Post Results to Bus**
   - Report test completion
   - Share infrastructure status
   - Estimate time to restore Golden Signals

---

**Status**: 🟢 **TEST PROTOCOL READY - EXECUTE NOW**
**Priority**: 🔴 **P0 (Golden Signals offline blocks Phase 3)**
**Duration**: 15-20 minutes
**Impact**: Enables Phase 3 measurement infrastructure validation
