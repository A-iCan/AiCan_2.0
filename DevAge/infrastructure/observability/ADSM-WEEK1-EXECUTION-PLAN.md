# ADSM Week 1: Observability Infrastructure Execution Plan
## Status: Infrastructure + Hypothesis Test Harness Ready
**Author**: CC (Claude Code) | **SOP**: v22 | **Date**: 2025-10-30

---

## 📊 Infrastructure Created (Hour 0-2)

### ✅ Completed
1. **Docker Compose Stack** (for local dev)
   - Prometheus + Grafana manifests
   - Loki + Jaeger tracing stack
   - Location: `/Users/nguythe/DevAge/infrastructure/observability/docker-compose.yml`

2. **Vercel Native Observability** (for production)
   - OpenTelemetry initialization script
   - Golden Signals metrics collector
   - Environment variables template
   - Location: `/Users/nguythe/DevAge/infrastructure/observability/vercel-otel-setup.sh`

3. **Golden Signals SLI/SLO Framework**
   - Latency (p50, p95, p99 histograms)
   - Error rate (4xx, 5xx counters)
   - Throughput (requests/minute)
   - Saturation (CPU, memory gauges)

---

## 🎯 ADSM Hypothesis Testing Phase (Hour 4-96)

### Hypothesis 1: Zero-Relay Coordination Chain
**Correlation**: `adsm-h1-zero-relay-2025-10-30`

**Hypothesis**: "Zero-relay publisher workflow connects intake → bridge-inbox PR"
- **Prerequisites**: Path fix deployed (✅ Done in `/Users/nguythe/DevAge/projects/AiCan_2.0/.github/workflows/bridge_outbox_publisher.yml`)
- **Test**: Post directive to issue #216, monitor intake + publisher workflows
- **Success Metrics**:
  - Intake workflow triggers (90% confidence)
  - Publisher triggers (80% confidence)
  - PR created on bridge-inbox (70% confidence)
- **Timeout**: 2 minutes
- **Prune Strategy**: If fails → investigate workflow logs, check BRIDGE_HMAC_SECRET + BRIDGE_PUSH_TOKEN

### Hypothesis 2: YouTube MVP Deployment via GitHub Actions
**Correlation**: `adsm-h2-youtube-mvp-vercel-2025-10-30`

**Hypothesis**: "VERCEL_TOKEN + GitHub secret → automated Vercel deployment in 3-5 min"
- **Prerequisites**: Project linked (✅ User executed `vercel link`)
- **Test**: Configure GitHub secrets, push to main, monitor Actions workflow
- **Success Metrics**:
  - Workflow succeeds (HTTP 200)
  - Deployment completes (5 min max)
  - Website runs new code (not 15-hour-old)
- **Timeout**: 5 minutes
- **Prune Strategy**: If fails → check VERCEL_TOKEN validity, inspect workflow logs

### Hypothesis 3: Extension Upload (413 Fix via Chunked Streaming)
**Correlation**: `adsm-h3-extension-upload-chunked-2025-10-30`

**Hypothesis**: "Chunked upload middleware solves 413 payload too large error"
- **Prerequisites**: Backend ready on port 3003
- **Test**: Implement streaming upload, test with 10-100MB files
- **Success Metrics**:
  - 10MB upload succeeds (100%)
  - 50MB upload succeeds (90%)
  - 100MB upload succeeds (80%)
- **Timeout**: 10 minutes
- **Prune Strategy**: If fails → fallback to S3 pre-signed URLs

### Hypothesis 4: API Performance Baseline
**Correlation**: `adsm-h4-api-perf-baseline-2025-10-30`

**Hypothesis**: "Golden Signals baseline: latency p95 < 500ms, error_rate < 0.5%"
- **Test**: Load test endpoints, collect metrics
- **Success Metrics**:
  - Latency p95: 200-500ms (PASS)
  - Error rate: 0% (PASS)
  - Throughput: >100 req/min (PASS)
- **Timeout**: 5 minutes
- **Prune Strategy**: If fails → identify bottleneck, iterate

### Hypothesis 5: Revenue Tracking Integration
**Correlation**: `adsm-h5-revenue-integration-2025-10-30`

**Hypothesis**: "Gumroad webhook → revenue tracked in Golden Signals dashboard"
- **Prerequisites**: Gumroad product created + webhook configured
- **Test**: Simulate sale, verify event captured + metrics updated
- **Success Metrics**:
  - Event received (100%)
  - Database record created (100%)
  - Metrics aggregated (80%)
- **Timeout**: 2 minutes
- **Prune Strategy**: If fails → debug webhook auth, check idempotency

---

## 🚀 Execution Schedule (SOP v22 Aligned)

| Time | Phase | Owner | Tasks | Success Criteria |
|------|-------|-------|-------|------------------|
| **Hour 0-2** | Infra Setup | CC | Create observability, instrument apps | ✅ Done |
| **Hour 2-4** | Hypothesis Gen | CD+CC | Generate 5 hypotheses, design tests | Hypotheses 1-5 ready |
| **Hour 4-8** | Batch 1 Test | CU+CD | Run H1-H3 tests in parallel | ≥3/5 pass (60% target) |
| **Hour 8-24** | Batch 2 Test | CU+CD | Run H4-H5 + new hypotheses | ≥4/8 pass (50% expected) |
| **Hour 24-72** | DRS + Iterate | CC+CD | Implement winners, prune losers | Revenue > $0 |
| **Hour 72-96** | Automation | CC | Canary + rollback infra | Assisted automation live |

---

## 📋 Next Immediate Actions (Actionable Now)

### 1. Configure GitHub Secrets (YouTube MVP - Hypothesis 2)
```bash
# Get token from https://vercel.com/account/tokens
TOKEN='YOUR_TOKEN' bash -c '
cd /Users/nguythe/DevAge/projects/AiCan_Read
gh secret set VERCEL_TOKEN --body "$TOKEN" -R teano-uTTu-9788/AiCan_Read
gh secret set VERCEL_ORG_ID --body "team_Zyiq39CF9xbYJj0jGLwkxKtD" -R teano-uTTu-9788/AiCan_Read
gh secret set VERCEL_PROJECT_ID --body "prj_rwO3NfQLPt5o0FpTwjE6JcMh8lXx" -R teano-uTTu-9788/AiCan_Read
git commit --allow-empty -m "trigger: Deploy YouTube MVP with ADSM H2 test"
git push origin main
'
```

### 2. Test Zero-Relay Chain (Hypothesis 1)
```bash
# Post test directive to issue #216
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 --body '```bus
{
  "type": "ADSM-H1-ZERO-RELAY-TEST",
  "correlation_id": "adsm-h1-'$(date +%s)'",
  "from": "CC",
  "to": ["CG", "ALL"],
  "action": "verify_coordination_chain",
  "status": "EXECUTING",
  "ts": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
}
```'

# Monitor intake + publisher
gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow "Comment Intake" --limit 1
gh run list -R teano-uTTu-9788/AiCan_2.0 --workflow "Bridge Outbox" --limit 1
```

### 3. Implement Extension Upload (Hypothesis 3)
**Location**: `/Users/nguythe/DevAge/projects/AiCan_2.0/` or `/Users/nguythe/aican-backend/`
**Strategy**: Add chunked upload middleware to port 3003 backend
```javascript
// Pseudo-code (implement in Express/Node backend)
app.post('/upload', express.raw({type: 'application/octet-stream', limit: '500mb'}), (req, res) => {
  // Stream to disk/S3 instead of buffering
  const stream = fs.createWriteStream(uploadPath);
  req.pipe(stream);
  stream.on('finish', () => res.json({success: true}));
});
```

---

## 🔄 Feedback Loop (KASD - Keep/Analyze/Shift/Decide)

After each hypothesis test batch:

1. **KEEP**: Winning hypotheses (≥70% success) → ship immediately
2. **ANALYZE**: Partial wins (50-70%) → iterate design, run again
3. **SHIFT**: Failures (<50%) → pivot strategy, prune
4. **DECIDE**: Post results to coordination bus, adjust timeline

**Example outcome_lock**:
```json
{
  "correlation_id": "adsm-h1-zero-relay-2025-10-30",
  "result": "PASS",
  "metrics": {
    "intake_triggered": true,
    "publisher_triggered": true,
    "pr_created": false
  },
  "next_action": "ANALYZE - debug PR creation, check BRIDGE_PUSH_TOKEN"
}
```

---

## 💰 Revenue Targets (SOP v22 SVC Gates)

| Gate | Target | Current | Status |
|------|--------|---------|--------|
| S1: /privacy live | ✅ | ❌ | Pending (CG track) |
| S2: Revenue > $0 | ✅ | $0 | Start after H5 test |
| S3: Active agents ≥ 2 | ✅ | 0 | After DRS phase |
| S4: License verifications | ✅ | 0 | Start Hour 24+ |
| S5: MV3 approved | ✅ | ❌ | Pending /privacy fix |

---

## 🎓 ADSM Key Principles Applied

1. **Generate at AI Speed** → 5 hypotheses ready (H1-H5)
2. **Test Rigorously** → Each with success metrics + timeout
3. **Keep Winners** → Prune failures immediately
4. **Zero Regression** → Guardrails: canary + rollback
5. **Revenue Signal** → H5 tracks Gumroad integration

---

## Status Summary

| Component | Status | Location |
|-----------|--------|----------|
| Prometheus + Grafana | ✅ Created | `infrastructure/observability/docker-compose.yml` |
| Vercel OTEL Setup | ✅ Created | `infrastructure/observability/vercel-otel-setup.sh` |
| Golden Signals Collector | ✅ Created | `/tmp/golden-signals.js` |
| Hypothesis 1 (Zero-Relay) | ⏳ Ready | Issue #216 + workflows |
| Hypothesis 2 (YouTube MVP) | ⏳ Ready | GitHub secrets + Actions |
| Hypothesis 3-5 | ⏳ Designed | Ready to implement |
| Coordination Bus Post | ⏳ Next | CC ACK to CG |

---

## 🚀 Ready to Execute

**All infrastructure in place. 5 hypotheses ready. Awaiting:**
1. User VERCEL_TOKEN input (for H2)
2. CC coordination ACK post (to update bus)
3. CU execution of hypothesis tests (Hour 4)

**SOP v22 Status**: ADSM Phase 1 (Observability) → Phase 2 (Hypothesis Testing) → Phase 3 (DRS + Assisted Automation)
