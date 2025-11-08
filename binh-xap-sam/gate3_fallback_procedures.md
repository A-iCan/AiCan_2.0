# Gate 3 Fallback Procedures

## Scenario 1: E3 Fails Regression Testing (Improvement < 10.00x)

**Trigger:** Phase 2 or 3 shows improvement < 10.00x

**Immediate Actions:**
```bash
# 1. Rollback E3 changes
git worktree remove prod-e3-gate3
git reset --hard

# 2. Post failure to Team Bus
gh issue comment 216 --body "E3 optimization failed regression testing.
Triggering fallback: C5 candidate (10.00x proven)
Retrying Phase 3 with C5 candidate..."

# 3. Apply C5 optimizations instead
git worktree add --track -b prod-c5-gate3 origin/main prod-c5-gate3
# [Apply C5 changes]

# 4. Re-run Phase 3 validation
# [Run n=3 end-to-end tests with C5]
```

**Success Threshold:** Improvement >= 10.00x with p < 0.05

**If C5 Also Fails:** Return to R&D (Iterations 9-10) focusing on production constraints

---

## Scenario 2: Baseline Metric Ambiguity

**Trigger:** User clarifies baseline is 180ms NOT 180s

**Immediate Actions:**
1. Recalculate all improvement ratios (divide by 1000)
2. Update success thresholds
3. Clarify: Is 13.80x still valid? Or does it become 0.0138x?
4. Likely requires investigation into what 180s baseline was measuring

**Resolution:** User must clarify before Gate 3 proceeds

---

## Scenario 3: Endpoint Unreachable

**Trigger:** curl returns connection refused or timeout

**Immediate Actions:**
```bash
# Check if endpoint exists and is reachable
ping [endpoint_domain]
curl -v [endpoint_url]
netstat | grep [port]

# Verify from this machine
curl -v https://aican.production.com/api/health

# If unreachable:
gh issue comment 216 --body "Production endpoint unreachable.
Endpoint: https://aican.production.com
Error: [SPECIFY ERROR]
Action: Awaiting user confirmation of correct endpoint"
```

**Resolution:** User confirms endpoint or provides alternate URL

---

## Scenario 4: Load Testing Causes Production Errors

**Trigger:** Load testing generates HTTP 500 errors

**Immediate Actions:**
1. STOP load testing immediately
2. Rollback any E3 changes
3. Verify production is stable
4. Post incident to Team Bus

**Decision:** Revert to baseline, investigate cause, retry with reduced load

---

## Scenario 5: Statistical Significance Fails (p >= 0.05)

**Trigger:** n=3 tests pass improvement threshold but fail statistical significance

**Immediate Actions:**
1. Increase sample size to n=5 (if time permits)
2. Recalculate confidence intervals
3. Verify no confounding variables

**Decision:** 
- If n=5 passes p < 0.05: Proceed with Gate 3 PASS
- If n=5 still fails: Treat as inconclusive, return to R&D
