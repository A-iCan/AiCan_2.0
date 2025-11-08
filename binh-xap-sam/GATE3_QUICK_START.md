# Gate 3: Quick Start (Execution Checklist)

**Timeline:** 65-80 minutes total
**Trigger:** User provides real production endpoint

---

## Phase 1: Endpoint Verification (15 min)

```bash
# 1. Test connectivity
curl -v https://[ENDPOINT]/[path]

# 2. Measure baseline (n=30)
for i in {1..30}; do time curl https://[ENDPOINT]/[path]; done

# Record: P50, P95, P99, mean latency
```

**Pass:** Consistent responses, stable metrics

---

## Phase 2: Deploy & Load Test (45 min)

```bash
# 1. Create worktree
git worktree add prod-test main

# 2. Apply Iteration 5 (C5) optimizations
# [Apply changes from aican/agents/taa/]

# 3. Run load tests
# Latency test (n=100)
for i in {1..100}; do curl -w "%{time_total}\n" https://[ENDPOINT]/[path]; done

# Throughput test (Apache Bench)
ab -n 1000 -c 10 https://[ENDPOINT]/[path]

# 4. Verify guardrails (5 checks)
# ✓ Performance: improvement ≥10.00x
# ✓ API Contract: endpoints unchanged
# ✓ Error Handling: error_count stable
# ✓ UX: P95 latency acceptable
# ✓ Data Integrity: checksums match
```

**Pass:** All guardrails green, improvement ≥10.00x

---

## Phase 3: Statistical Validation (20 min)

```bash
# Run 3 complete end-to-end tests (n=3 for significance)

# Test 1: Run optimized version
# Record latency metrics

# Wait 5 minutes

# Test 2: Run again
# Record latency metrics

# Wait 5 minutes

# Test 3: Run again
# Record latency metrics

# Calculate:
# mean improvement = (baseline_p95 / test_p95) for each test
# stdev = standard deviation across 3 tests
# requirement: stdev < 10% of mean, p < 0.05
```

**Pass:** Consistent results across n=3, improvement ≥10.00x with p<0.05

---

## Success Criteria

Gate 3 **PASSES** if ALL true:

1. Improvement ≥ 10.00x (measured, not simulated)
2. Zero regression (5 dimensions verified)
3. n ≥ 3 tests consistent (stdev < 10%)
4. Statistical significance p < 0.05

---

## Failure Path

If any criterion fails:

```bash
# Rollback immediately
git worktree remove prod-test
git checkout main

# Post failure to Team Bus
gh issue comment 216 --body "Gate 3 FAILED - [reason]
Next: Return to R&D (Iterations 7-9)
"

# Resume Option B: Continue R&D with production constraints
```

---

## One-Liner Execution (After All Phases)

```bash
# Post success to Team Bus
gh issue comment 216 --body "**✅ CC2 GATE 3 PASSED**

Production validation complete:
- Improvement: [X.XXx] (baseline [Yms] → optimized [Zms])
- Regression: ZERO (all 5 guardrails verified)
- Sample size: n=3, stdev=[X%] < 10%
- Statistical significance: p<0.05

Status: Ready for full production rollout
"
```

---

## Resource Checklist

- [ ] Real production endpoint (user provides)
- [ ] Baseline metrics (user specifies)
- [ ] Production test permissions
- [ ] Load testing capability
- [ ] Rollback approval
- [ ] Team Bus write access

---

## Files Reference

- Full validation plan: `/tmp/GATE3_PRODUCTION_VALIDATION.md`
- Iteration 5 (C5) code: `aican/agents/taa/hypothesis_evaluator.py`
- Test harness: `/tmp/GATE3_PRODUCTION_VALIDATION.md` (Appendix A)

---

**Status:** READY - Awaiting user trigger (Option A)
