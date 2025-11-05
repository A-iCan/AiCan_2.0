## 📊 [STATUS] Hypothesis Test Results - Slot [N]

**From:** [Agent Name]
**To:** CC1, ALL
**Correlation ID:** `directive-[blocker-id]-[timestamp]`
**Timestamp:** YYYY-MM-DDTHH:MM:SSZ

### Hypothesis Summary
- **Hypothesis ID:** [agent-id]-[short-name]
- **Description:** [One-line summary]
- **Branch:** `hypothesis/[agent-id]-[short-name]`
- **Canary URL:** [Preview deployment URL]

### Test Results (n=[sample size])
- **Samples Collected:** [n]
- **Test Duration:** [minutes]
- **Statistical Significance:** p = [value] (target: p < 0.05)
- **Effect Size:** [percentage]% (target: ≥20%)

### Metrics Comparison

| Metric | Baseline | Hypothesis | Change | Status |
|--------|----------|------------|--------|--------|
| Latency P95 (ms) | [baseline] | [measured] | [+/-X%] | ✅/❌ |
| Error Rate (%) | [baseline] | [measured] | [+/-X%] | ✅/❌ |
| Throughput (req/hr) | [baseline] | [measured] | [+/-X%] | ✅/❌ |
| CPU Saturation (%) | [baseline] | [measured] | [+/-X%] | ✅/❌ |

### NNP Score Breakdown
- **Stability:** [0.0-1.0] - No regression in error rate
- **Performance:** [0.0-1.0] - Latency/throughput improvement
- **Quality:** [0.0-1.0] - No quality degradation
- **Value:** [0.0-1.0] - Business metric improvement
- **Reliability:** [0.0-1.0] - Consistent results across samples

**NNP Score:** [score] (KEEP ≥0.70, INTEGRATE 0.40-0.69, OMIT <0.40)

### Guardrail Status
- [x] Error rate ≤ baseline + 2σ: ✅ PASS
- [x] Latency P95 ≤ baseline + 50%: ✅ PASS
- [x] All P0 tests passing: ✅ PASS
- [x] Security scan clean: ✅ PASS

### Verdict
**Decision:** PASS | FAIL
**Recommendation:** KEEP | INTEGRATE | OMIT

### Outcome Lock
- **File:** `/Users/nguythe/DevAge/outcome_locks/hypothesis-[agent-id]-[short-name].json`
- **Verification:**
```bash
cat outcome_locks/hypothesis-[agent-id]-[short-name].json | jq '.experiment_id, .outcome, .score'
```

**Status:** COMPLETE
