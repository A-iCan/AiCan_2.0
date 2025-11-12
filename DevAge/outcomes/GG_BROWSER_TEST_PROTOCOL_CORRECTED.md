# GG: BROWSER-APPROPRIATE TEST PROTOCOL (CORRECTED)
**Date**: 2025-10-28T05:55:00Z
**Status**: 🟢 **CORRECTED FOR BROWSER AGENT CONSTRAINTS**
**Important**: Previous filesystem-based protocols are NOT executable for browser agents

---

## ⚠️ CRITICAL CORRECTION

**Previous Assumption**: GG can read/write local files and execute bash scripts
**Reality**: Browser agents **CANNOT access local filesystem or execute bash** (browser sandbox)
**Impact**: Previous test protocols are invalid for browser agents

**This Protocol**: Uses HTTP endpoints for infrastructure diagnostics (available to browser)

---

## 🎯 YOUR MISSION (GG Browser Agent)

**Objective**: Test GG's infrastructure diagnostic capabilities via HTTP (not filesystem)

**Critical Focus**: Golden Signals monitoring status (currently OFFLINE)

**Success Criteria**: HTTP health checks complete + diagnostics generated

**Timeline**: 10-15 minutes

---

## ✅ TEST #1: INFRASTRUCTURE HEALTH CHECKS (HTTP)

### Test 1A: Prometheus Health Check
**Task**: Check Prometheus operational status via HTTP

**HTTP Request**:
```bash
GET http://localhost:9090/-/healthy
```

**Expected Response**:
- Status: 200 OK
- Body: (empty or health confirmation)

**What to Verify**:
- ✅ Endpoint accessible
- ✅ 200 response = operational
- ✅ Any 5xx = offline

**Success Criteria**: ✅
- [ ] Endpoint reachable
- [ ] Response code checked
- [ ] Status confirmed (up or down)

---

### Test 1B: Grafana Health Check
**Task**: Check Grafana operational status via HTTP

**HTTP Request**:
```bash
GET http://localhost:3000/api/health
```

**Expected Response**:
```json
{
  "database": "ok",
  "status": "ok"
}
```

**What to Verify**:
- ✅ Endpoint accessible
- ✅ 200 response = operational
- ✅ Status field shows "ok" or failure

**Success Criteria**: ✅
- [ ] Endpoint reachable
- [ ] Response parsed
- [ ] Status determined (ok or error)

---

### Test 1C: Prometheus Data Collection Status
**Task**: Verify Prometheus is collecting data

**HTTP Request**:
```bash
GET http://localhost:9090/api/v1/targets
```

**Expected Response**:
```json
{
  "status": "success",
  "data": {
    "activeTargets": [
      {
        "labels": {"job": "..."},
        "health": "up|down"
      }
    ]
  }
}
```

**What to Verify**:
- ✅ API accessible
- ✅ Status: "success"
- ✅ activeTargets array not empty = data collecting
- ✅ Target health status visible

**Success Criteria**: ✅
- [ ] API responds
- [ ] Status is "success"
- [ ] Active targets > 0
- [ ] Target health visible

---

### Test 1D: Golden Signals Metrics Query
**Task**: Check if Golden Signals metrics are flowing

**HTTP Request**:
```bash
GET http://localhost:9090/api/v1/query?query=up
```

**Expected Response** (if metrics flowing):
```json
{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": [
      {
        "metric": {...},
        "value": [timestamp, "1"]
      }
    ]
  }
}
```

**Expected Response** (if metrics NOT flowing):
```json
{
  "status": "success",
  "data": {
    "result": []
  }
}
```

**What to Verify**:
- ✅ API responds (even if no data)
- ✅ Status: "success"
- ✅ Result array: empty = NO metrics, populated = metrics flowing
- ✅ If result is `[]` = Golden Signals OFFLINE (confirmed)

**Success Criteria**: ✅
- [ ] API reachable
- [ ] Status: "success"
- [ ] Result status checked
- [ ] Metrics flowing status determined

---

## 📊 TEST #2: DIAGNOSTIC REPORT GENERATION

### Test 2A: Create Infrastructure Status Report (In-Browser)
**Task**: Generate diagnostic report using HTTP test results

**JavaScript Report Generation** (in browser):
```javascript
const diagnosticReport = {
  timestamp: new Date().toISOString(),
  tests: {
    prometheus_health: {
      endpoint: "http://localhost:9090/-/healthy",
      status: prometheusResponse.status,
      operational: prometheusResponse.status === 200
    },
    grafana_health: {
      endpoint: "http://localhost:3000/api/health",
      status: grafanaResponse.statusCode,
      database: grafanaResponse.database || "unknown",
      operational: grafanaResponse.status === "ok"
    },
    data_collection: {
      endpoint: "http://localhost:9090/api/v1/targets",
      status: targetsResponse.status,
      activeTargets: targetsResponse.data.activeTargets.length,
      collecting: targetsResponse.data.activeTargets.length > 0
    },
    golden_signals: {
      endpoint: "http://localhost:9090/api/v1/query?query=up",
      status: metricsResponse.status,
      metricsFlowing: metricsResponse.data.result.length > 0,
      result: metricsResponse.data.result.length === 0 ? "OFFLINE" : "OPERATIONAL"
    }
  },
  summary: {
    prometheus: "up|down",
    grafana: "up|down",
    data_collection: "active|inactive",
    golden_signals: "ONLINE|OFFLINE"
  }
};

// Convert to JSON and store/display
const reportJSON = JSON.stringify(diagnosticReport, null, 2);
console.log(reportJSON);
```

**Report Output** (example):
```json
{
  "timestamp": "2025-10-28T05:55:00Z",
  "tests": {
    "prometheus_health": {
      "status": 200,
      "operational": true
    },
    "grafana_health": {
      "status": 200,
      "operational": true
    },
    "data_collection": {
      "activeTargets": 5,
      "collecting": true
    },
    "golden_signals": {
      "status": "success",
      "metricsFlowing": false,
      "result": "OFFLINE"
    }
  },
  "summary": {
    "prometheus": "up",
    "grafana": "up",
    "data_collection": "active",
    "golden_signals": "OFFLINE"
  }
}
```

**Success Criteria**: ✅
- [ ] Report generated in browser
- [ ] JSON format valid
- [ ] All 4 tests summarized
- [ ] Overall status clear

---

## 🔄 TEST #3: BUS COORDINATION (If API Available)

### Test 3A: Post Diagnostic Results to Bus
**Task**: If coordination API available, post infrastructure diagnostics

**HTTP Request**:
```bash
POST http://localhost:3000/api/coordination/message
OR
POST https://coordination-api.example.com/message

Body:
{
  "from": "GG",
  "to": ["CC", "CD", "CU", "CG", "ALL"],
  "type": "STATUS",
  "priority": "P0",
  "correlation_id": "gg-browser-diagnostic-20251028",
  "timestamp": "2025-10-28T05:55:00Z",
  "message": "GG infrastructure diagnostic complete",
  "infrastructure_status": {
    "prometheus": "up|down",
    "grafana": "up|down",
    "data_collection": "active|inactive",
    "golden_signals": "ONLINE|OFFLINE"
  },
  "findings": {
    "critical": "Golden Signals OFFLINE - requires remediation",
    "actions": [
      "Verify Prometheus data retention",
      "Check metric ingestion pipeline",
      "Verify Grafana datasource configuration"
    ]
  }
}
```

**Expected Response**:
```json
{
  "status": "success",
  "correlation_id": "gg-browser-diagnostic-20251028",
  "posted_at": "2025-10-28T05:55:00Z"
}
```

**Success Criteria**: ✅
- [ ] API endpoint available
- [ ] Diagnostic data posted (201 response)
- [ ] Correlation ID returned

**Note**: Only viable if coordination API exists. Otherwise skip and report findings manually.

---

## 📋 COMPLETE TEST CHECKLIST (BROWSER-APPROPRIATE)

### HTTP Health Checks
- [ ] Test 1A: Prometheus health check
- [ ] Test 1B: Grafana health check
- [ ] Test 1C: Data collection status
- [ ] Test 1D: Golden Signals metrics query

### Diagnostic Report
- [ ] Test 2A: Generate infrastructure report (JavaScript)

### Bus Coordination (Optional)
- [ ] Test 3A: POST diagnostics to API (if available)

### Overall Status
- [ ] All health checks complete: ✅
- [ ] Infrastructure status determined: ✅
- [ ] Golden Signals status confirmed: ✅
- [ ] Diagnostic findings available: ✅

---

## 🎯 EXPECTED OUTCOMES

After completing this test protocol, GG will have:

1. **Infrastructure Health Verified**: ✅ Know Prometheus/Grafana status
2. **Data Collection Confirmed**: ✅ Know if metrics being collected
3. **Golden Signals Status Identified**: ✅ Know if ONLINE or OFFLINE
4. **Diagnostic Report Generated**: ✅ Have findings in browser
5. **Bus Integration**: ✅ Posted results (if API available)

---

## 🔴 GOLDEN SIGNALS STATUS

**Critical Finding**:

Once you run Test 1D, you'll know:
- **If result array empty** = Golden Signals OFFLINE ❌
- **If result array populated** = Golden Signals ONLINE ✅

**Expected Result Based on Previous Data**: Likely OFFLINE (all metrics = 0.0)

**If OFFLINE, remediation requires**:
- Checking Prometheus data retention settings
- Verifying metric collection pipeline
- Reviewing Grafana datasource configuration
- May require local access to fix (browser agent cannot fix directly)

---

## 📞 IMPORTANT NOTES

### What GG Browser Agent CAN Do
- ✅ Query HTTP health endpoints
- ✅ Parse Prometheus API responses
- ✅ Analyze metric query results
- ✅ Generate diagnostic reports in-browser
- ✅ POST findings to API endpoints

### What GG Browser Agent CANNOT Do
- ❌ Access local filesystem
- ❌ Modify configuration files
- ❌ Execute remediation scripts
- ❌ Restart services
- ❌ Fix infrastructure (requires local access)

---

## 🚀 KEY DIFFERENCES FROM INVALID PROTOCOLS

| Aspect | Invalid Protocol | Correct Protocol |
|--------|------------------|------------------|
| Assumes | Local file access | HTTP endpoints |
| Tests | Filesystem + bash | HTTP health checks |
| Report | Create local file | Generate in-browser |
| Execution | bash scripts | JavaScript + HTTP |
| Constraints | ❌ Impossible | ✅ Browser-safe |

---

## ✨ BOTTOM LINE

This protocol is **executable for browser agents** because:
- ✅ Uses HTTP requests (browser-native)
- ✅ No filesystem access needed
- ✅ No bash script execution
- ✅ Works within browser sandbox
- ✅ Validates actual infrastructure status

---

**Status**: 🟢 **CORRECTED FOR BROWSER AGENTS - READY TO EXECUTE**
**Duration**: 10-15 minutes
**Impact**: Diagnose infrastructure status + identify Golden Signals issue
**Remediation**: Requires local access (beyond browser agent scope)
