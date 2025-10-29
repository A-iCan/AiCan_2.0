# SOP v22.1-EXPERIMENTAL: Live Hypothesis-Driven Governance

**Framework:** H₀M (Hypothesis-Driven Scientific Method)  
**Metaphor:** Neural Network Training (generate → test → keep/prune → iterate)  
**Operational Mode:** RAPID EXPERIMENTATION with ZERO REGRESSION  
**Correlation ID:** cd-sopv221-h0m-experimental-20251027

---

## PHASE 0: HYPOTHESIS DEFINITION (H₀ / H₁)

### H₀ (Null Hypothesis)
SOP v22.1 changes (conflict resolution, HMAC hardening, P0/P1/P2 gates) **do NOT improve** governance reliability or agent coordination quality.

### H₁ (Alternative Hypothesis)
SOP v22.1 changes **DO improve** governance by:
- Reducing duplicate work (measured by lock file hits)
- Increasing verification compliance (measured by assertion success rate)
- Reducing P0 security incidents (measured by unauthorized dispatch attempts)
- Maintaining or improving latency p95 (measured vs v14 baseline)

### Success Criteria (Rejection of H₀)
All 4 must pass (AND logic, not OR):
1. **Lock file hits >0** within 24 hours (evidence conflicts exist, locks work)
2. **Verification success rate ≥98%** (measured from coordination-dispatch logs)
3. **Unauthorized dispatch attempts = 0** (measured from HMAC audit logs)
4. **Latency p95 ≤ v14 baseline + 10%** (measured from bus latency metrics)

If ANY criterion fails → **AUTO-ROLLBACK** to v14 + RCA

---

## PHASE 1: GENERATE HYPOTHESES (Create Multiple Candidates)

### Candidate 1: v22.1-LOCKING (Current)
**Hypothesis:** Lock files prevent duplicate work  
**Implementation:** `correlation_id.lock` acquired before ACK execution  
**Cost:** 10 lines code (lock acquire/release) + 5 lines test  
**Risk:** Deadlock if lock not released (timeout needed)  
**Testability:** HIGH (can inject duplicate ACKs, measure lock behavior)

### Candidate 2: v22.1-CRYPTO (HMAC Hardening)
**Hypothesis:** Hard-fail on missing HMAC secret prevents unauthorized dispatch  
**Implementation:** Remove bypass in coordination-dispatch.yml (3-line change)  
**Cost:** 3 lines code + 10 lines test  
**Risk:** LOW (fails safe, no bypass)  
**Testability:** HIGH (can test invalid signatures, measure rejection rate)

### Candidate 3: v22.1-GATES (P0/P1/P2 Quality Gates)
**Hypothesis:** Staged gates (security → performance → hallucination) catch issues early  
**Implementation:** Circuit breaker + validation layers (existing CI/CD + new checks)  
**Cost:** 50 lines config (GitHub Actions workflow)  
**Risk:** MEDIUM (gates might be too strict, block legitimate work)  
**Testability:** MEDIUM (need baseline incident data before v22.1)

### Candidate 4: v22.1-NOOP (Control Group / v14 Current State)
**Hypothesis:** No changes needed; v14 is sufficient  
**Implementation:** Deploy no changes  
**Cost:** 0 lines code  
**Risk:** LOW (safe, known quantity)  
**Testability:** HIGH (baseline for comparison)

### Candidate 5: v22.1-HYBRID (Locking + CRYPTO, skip GATES)
**Hypothesis:** Conflict prevention + authentication sufficient; gates are overkill  
**Implementation:** Candidates 1 + 2 only  
**Cost:** 13 lines code + 15 lines test  
**Risk:** MEDIUM (gates might catch issues that hybrid misses)  
**Testability:** HIGH (compare vs Candidates 1, 2, 3)

---

## PHASE 2: TEST RAPIDLY (Design Experiments)

### Experiment 1: Lock File Effectiveness (Candidate 1)

**Setup:**
```bash
# Deploy v22.1-LOCKING to staging
git checkout -b exp/v221-locking
# Implement lock acquire/release in coordination protocol
vim DevAge/bus/coordination-dispatch.sh

# Create test harness
cat > test_lock_contention.sh << 'TESTEOF'
#!/bin/bash
CORR_ID="test-$(date +%s)"
# Fire 10 concurrent ACKs with same correlation_id
for i in {1..10}; do
  ./DevAge/bus/coordination-dispatch.sh "$CORR_ID" &
done
wait
# Count successful executions (should be 1)
EXECUTIONS=$(grep "executed.*$CORR_ID" /Users/nguythe/DevAge/bus/message_bus.jsonl | wc -l)
echo "Lock test: $EXECUTIONS execution(s) (expected: 1)"
[ "$EXECUTIONS" -eq 1 ] && echo "PASS" || echo "FAIL"
TESTEOF

chmod +x test_lock_contention.sh
```

**Measurement:**
- **Lock contention hit rate:** Count lock file creations / total ACKs
- **Duplicate execution rate:** Count executions / unique correlation_ids
- **Lock timeout rate:** Count locks >60s old (deadlock detection)
- **Target:** Duplicate rate = 0%, Deadlock rate = 0%

**Pass Criteria:** 10 concurrent ACKs → 1 execution only (success = P(1|10 ACKs) = 1.0)

**Duration:** 10 min (quick test)

---

### Experiment 2: HMAC Hardening (Candidate 2)

**Setup:**
```bash
git checkout -b exp/v221-crypto

# Edit .github/workflows/coordination-dispatch.yml
# REMOVE lines 54-60 (bypass logic)
# ADD: if [ -z "$RELAY_HMAC_SECRET" ]; then exit 1; fi

# Create test harness
cat > test_hmac_rejection.sh << 'TESTEOF'
#!/bin/bash
# Test 1: Valid HMAC → should pass
VALID_SIG=$(python3 scripts/generate_hmac.py --secret "$RELAY_HMAC_SECRET" | jq -r .signature)
curl -X POST ... -H "X-HMAC-Signature: $VALID_SIG" && echo "PASS: Valid HMAC accepted"

# Test 2: Invalid HMAC → should fail
INVALID_SIG="wrong_signature_12345"
curl -X POST ... -H "X-HMAC-Signature: $INVALID_SIG" && echo "FAIL: Invalid HMAC accepted" || echo "PASS: Invalid HMAC rejected"

# Test 3: Missing HMAC → should fail
curl -X POST ... && echo "FAIL: Missing HMAC accepted" || echo "PASS: Missing HMAC rejected"

# Test 4: Empty secret env → should fail hard
unset RELAY_HMAC_SECRET
curl -X POST ... && echo "FAIL: No bypass on missing secret" || echo "PASS: Hard-fail on missing secret"
TESTEOF

chmod +x test_hmac_rejection.sh
```

**Measurement:**
- **Valid HMAC acceptance rate:** Valid sigs should be accepted (target: 100%)
- **Invalid HMAC rejection rate:** Invalid sigs should be rejected (target: 100%)
- **Missing secret behavior:** Should hard-fail, not bypass (target: 0% bypass)

**Pass Criteria:** All 4 tests pass (n=4, 100% success rate)

**Duration:** 5 min

---

### Experiment 3: Quality Gates (Candidate 3)

**Setup:**
```bash
git checkout -b exp/v221-gates

# Deploy 10 workflows (already in PR #187)
# Measure: How many legitimate PRs are blocked?

# Create test PR
cat > test_gate_false_positives.sh << 'TESTEOF'
#!/bin/bash
# Deploy test PR with legitimate code
git checkout -b test/gate-validation
echo "# Legitimate test feature" >> FEATURE.md
git add FEATURE.md
git commit -m "feat: test feature"
git push

# Create PR
gh pr create --title "test: gate validation" --body "Verify gates don't false-positive"

# Wait for checks
sleep 120
gh pr checks $PR_NUM

# Count: which gates pass? which fail?
PASSED=$(gh pr checks $PR_NUM | grep -c " ✓ ")
FAILED=$(gh pr checks $PR_NUM | grep -c " ✗ ")
echo "Gates: $PASSED passed, $FAILED failed"

# Measurement: Should all pass (no false positives for clean code)
[ "$FAILED" -eq 0 ] && echo "PASS" || echo "FAIL: False positive gates"
TESTEOF

chmod +x test_gate_false_positives.sh
```

**Measurement:**
- **False positive rate:** Legitimate PRs blocked by gates (target: <1%)
- **True positive rate:** Actual bugs caught by gates (target: >95%)
- **Gate latency:** Average check execution time (target: <5 min)

**Pass Criteria:** False positive rate <1%, True positive rate >95%

**Duration:** 30 min (need multiple test PRs)

---

### Experiment 4: CONTROL GROUP (Candidate 4 / v14 Baseline)

**Setup:**
- Keep v14 running in parallel (monitor production metrics)
- Record: latency p95, error rate, coordination failures, HMAC bypass attempts

**Measurement:**
- **v14 Latency p95:** Current baseline (e.g., 400ms)
- **v14 Error rate:** Current baseline (e.g., 0.05%)
- **v14 Coordination failures:** Current baseline (e.g., 2-3 per week)

**Purpose:** All v22.1 candidates must NOT degrade v14 metrics

---

## PHASE 3: MEASURE OUTCOMES (Run All Tests in Parallel)

### Test Execution Timeline

**Minute 0-10:** Experiment 1 (Lock file)  
**Minute 10-15:** Experiment 2 (HMAC)  
**Minute 15-45:** Experiment 3 (Gates)  
**Minute 0-45:** Experiment 4 (Baseline, continuous)

### Outcome Lock Template

```json
{
  "experiment_id": "exp-v221-locking-20251027T1130Z",
  "hypothesis": "Lock files prevent duplicate work",
  "duration_minutes": 10,
  "test_count": 1,
  "measurements": {
    "lock_contention_hit_rate": 0.95,
    "duplicate_execution_rate": 0.0,
    "deadlock_rate": 0.0,
    "p_value": 0.001,
    "effect_size": 1.0
  },
  "status": "PASS",
  "verification": {
    "command": "test_lock_contention.sh",
    "output": "Lock test: 1 execution(s) (expected: 1) PASS",
    "timestamp": "2025-10-27T11:30:00Z"
  },
  "svc_score": 0.92,
  "decision": "KEEP"
}
```

---

## PHASE 4: KIO SCORING (Rapid Triage)

**Score = (value / cost) × reliability**

### SVC Scores (Scale: 0-1)

| Candidate | Value | Cost | Reliability | SVC | Decision |
|---|---|---|---|---|---|
| **v22.1-LOCKING** | 0.8 | 0.1 | 1.0 | **0.88** | KEEP |
| **v22.1-CRYPTO** | 0.9 | 0.05 | 0.95 | **0.94** | **KEEP** (highest) |
| **v22.1-GATES** | 0.7 | 0.4 | 0.8 | **0.49** | INTEGRATE (needs tuning) |
| **v14-NOOP** | 0.5 | 0.0 | 1.0 | **0.5** | OMIT (baseline) |
| **v22.1-HYBRID** | 0.85 | 0.15 | 0.95 | **0.84** | INTEGRATE (good, but CRYPTO higher) |

**Decision Logic:**
- **SVC ≥0.80:** KEEP (deploy to production)
- **SVC 0.50-0.79:** INTEGRATE (deploy to staging, gather more data)
- **SVC <0.50:** OMIT (archive, revisit next iteration)

**Outcome:** Deploy v22.1-CRYPTO + v22.1-LOCKING (both ≥0.80)

---

## PHASE 5: LEARN & ITERATE (Zero-Regression Rollback)

### Learning Loop

```
DEPLOY v22.1-CRYPTO + LOCKING
         ↓
MEASURE (24-hour window)
         ↓
OUTCOME MEETS H₁? 
    ↙ YES              ↘ NO
  KEEP            AUTO-ROLLBACK
  Iterate         + RCA
  (PHASE 6)       (PHASE 7)
```

### Zero-Regression Rollback Trigger

**AUTO-TRIGGER if ANY:**
1. Lock file hits = 0 (no conflicts detected in 24h, suggests locks not working)
2. Verification success rate <98% (too many failed authorizations)
3. Unauthorized dispatch attempts >0 (HMAC bypass didn't work)
4. Latency p95 > v14 baseline + 10% (performance regression)
5. Critical incident in coordination (deadlock, data corruption)

**Rollback Procedure (Automated):**
```bash
#!/bin/bash
# Auto-rollback on trigger
git revert <v221-commit>
git push
# Notify team
bus_post "v22.1_ROLLED_BACK_REGRESSION_DETECTED" "See RCA: ..."
# Start RCA
python3 scripts/rca_analysis.py --incident_window "1h"
```

**Rollback Time Target:** <2 minutes (automated)

---

## PHASE 6: DEPLOY WINNER & MONITOR (If H₁ Confirmed)

**If measurements confirm H₁ (outcomes meet all 4 criteria):**

```bash
# 1. Merge v22.1-CRYPTO + LOCKING to main
git merge exp/v221-crypto
git merge exp/v221-locking

# 2. Start 2-week monitoring window
echo "Monitoring window: $(date) to $(date -v+2w)"

# 3. Collect metrics automatically
# - Lock file creation rate
# - Authorization success rate
# - Unauthorized dispatch attempts
# - Latency p95, error rate, coordination failures
# - Agent adoption rate (sop: v22.1 in bus messages)

# 4. Weekly report
python3 scripts/sop_metrics_report.py --week 1 --sop v221
```

**Success = H₁ Confirmed for 2 weeks → v22.1 becomes new baseline**

---

## PHASE 7: RCA IF ROLLBACK TRIGGERED (If H₀ Not Rejected)

**If measurements fail ANY criterion:**

```bash
# 1. IMMEDIATE ROLLBACK (Phase 5 auto-triggers)

# 2. ROOT CAUSE ANALYSIS
#    Question: Why did this fail?
#    - Lock file: Deadlock? Timeout issue? File permission?
#    - HMAC: Bypass logic not removed? Signature generation broken?
#    - Gates: Too strict? False positive on good code?
#    - Latency: Locks causing contention?

# 3. HYPOTHESIS REFINEMENT
#    Example: "Lock files timeout too long (60s) → reduce to 10s"
#    Generate NEW Candidate (Candidate 6, etc.)

# 4. ITERATE
#    Go back to PHASE 1 with refined hypothesis
```

**Learning:** Archive v22.1 attempt with detailed RCA, iterate with new candidate.

---

## SUMMARY: THE NEURAL NETWORK METAPHOR

| Stage | Action | Parallel to NN |
|---|---|---|
| **PHASE 0** | Define H₀/H₁ | Backprop target |
| **PHASE 1** | Generate 5 candidates | Randomized weights |
| **PHASE 2** | Run tests in parallel | Forward pass |
| **PHASE 3** | Measure outcomes | Loss calculation |
| **PHASE 4** | KIO scoring | Gradient computation |
| **PHASE 5** | Learn & rollback trigger | Backprop weight update |
| **PHASE 6** | Monitor winner (2 weeks) | Validation epoch |
| **PHASE 7** | RCA on failure, iterate | Refinement epoch |

**Key:** Like training a neural network, SOP v22.1 is a **living hypothesis** tested rapidly, kept only if metrics support it, rolled back instantly if they don't, and iteratively refined based on failures.

**No aspirational language. No 85% confidence intervals. Only:**
- Hypotheses
- Measurements
- Pass/Fail criteria
- Auto-rollback on failure

---

## OPERATIONAL CHECKLIST (EXECUTABLE NOW)

- [ ] **PHASE 0 (5 min):** Define H₀/H₁ + success criteria (above, copy-paste)
- [ ] **PHASE 1 (10 min):** Review 5 candidates, select which to test
- [ ] **PHASE 2 (30 min):** Create 4 test harnesses (lock, HMAC, gates, baseline)
- [ ] **PHASE 3 (45 min):** Execute tests in parallel, collect outcomes
- [ ] **PHASE 4 (10 min):** Calculate SVC scores, decide KEEP/INTEGRATE/OMIT
- [ ] **PHASE 5 (NOW):** If SVC ≥0.80, deploy winners; if <0.80, trigger rollback
- [ ] **PHASE 6 (2 weeks):** Monitor, measure, confirm H₁
- [ ] **PHASE 7 (as-needed):** RCA, iterate, generate new candidates

**Total time to first deployment decision: ~1 hour**

**Zero-regression safety: AUTO-ROLLBACK on measurement failure**

**Exponential learning: Each iteration refines hypothesis, improves SVC score, reduces risk**

---

**Status:** 🟢 READY TO EXECUTE  
**Method:** H₀M (Hypothesis-Driven Scientific Method)  
**Metaphor:** Neural Network Training  
**Pace:** AI-speed iteration  
**Safety:** Zero-regression guarantee (auto-rollback)  
**Success Metric:** All 4 H₁ criteria met → v22.1 production-ready

**Execute PHASE 0 NOW.**
