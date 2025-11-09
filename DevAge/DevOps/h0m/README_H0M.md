# H₀M: [A]iCan Dev Scientific Method

**Framework**: Rapid experimentation with zero regression guarantees  
**Metaphor**: Neural network training - generate many hypotheses, test rapidly, keep what works, prune what doesn't  
**Goal**: Exponential pace with 0% regression  

---

## Quick Start

### 1. Run Single Experiment (Fast)

```bash
cd /Users/nguythe/DevAge
bash DevOps/h0m/rapid_experiment_runner.sh --candidate CRYPTO --duration 60
```

**Output**: SVC score + KEEP/INTEGRATE/OMIT decision in 60 seconds

---

### 2. Run All Candidates (Parallel)

```bash
bash DevOps/h0m/rapid_experiment_runner.sh --all-candidates --duration 300 --parallel 3
```

**Output**: All 5 candidates tested in parallel, results in `outcome_locks/`

---

### 3. Enable Auto-Rollback (Safety Net)

```bash
# In separate terminal - continuous monitoring
bash DevOps/h0m/auto_rollback.sh --watch --interval 60
```

**Behavior**: Monitors experiments, auto-rolls back on failure

---

## Framework Overview

### GENERATE → TEST → OUTCOME → LEARN

```
┌─────────────┐
│  GENERATE   │  Create 5 candidates (LOCKING, CRYPTO, GATES, NOOP, HYBRID)
└──────┬──────┘
       │
       v
┌─────────────┐
│    TEST     │  Run experiments in parallel (1s → 1m → 1h → 4h)
└──────┬──────┘
       │
       v
┌─────────────┐
│  OUTCOME    │  Calculate SVC = (value/cost) × reliability
└──────┬──────┘         SVC ≥ 0.70: KEEP
       │                0.40-0.69: INTEGRATE
       v                < 0.40: OMIT
┌─────────────┐
│   LEARN     │  Deploy KEEPs, adapt INTEGRATEs, prune OMITs
└─────────────┘  Update baselines, iterate
```

---

## The 5 Candidates

### 1. v22.1-LOCKING
**Hypothesis**: Lock files prevent duplicate work  
**Implementation**: `correlation_id.lock` files with timeout  
**Cost**: 10 LOC + 5 LOC test  
**Risk**: Deadlock (mitigated with timeout)  
**Test**: Fire 20 concurrent ACKs, expect 1 execution

---

### 2. v22.1-CRYPTO
**Hypothesis**: HMAC hard-fail prevents unauthorized dispatch  
**Implementation**: Remove HMAC bypass in workflows (3 LOC)  
**Cost**: 3 LOC + 10 LOC test  
**Risk**: LOW (fails safe)  
**Test**: 3 cases (valid sig → PASS, no secret → FAIL, invalid sig → FAIL)

---

### 3. v22.1-GATES
**Hypothesis**: P0/P1/P2 staged gates catch issues early  
**Implementation**: Circuit breaker + validation layers (50 LOC config)  
**Cost**: 50 LOC GitHub Actions  
**Risk**: MEDIUM (might be too strict)  
**Test**: Run baseline PRs through gates, measure false positive rate

---

### 4. v14-NOOP
**Hypothesis**: No changes needed (v14 is sufficient)  
**Implementation**: Deploy nothing (control group)  
**Cost**: 0 LOC  
**Risk**: LOW (known quantity)  
**Test**: Collect baseline metrics for comparison

---

### 5. v22.1-HYBRID
**Hypothesis**: LOCKING + CRYPTO sufficient (gates are overkill)  
**Implementation**: Candidates 1 + 2 only (13 LOC)  
**Cost**: 13 LOC + 15 LOC test  
**Risk**: MEDIUM (might miss issues gates would catch)  
**Test**: Combined locking + crypto tests

---

## Success Criteria (H₁ Acceptance)

**ALL 4 must pass** (AND logic):

1. **Lock file hits > 0** (conflicts exist, locks work)
2. **Verification success ≥ 98%** (HMAC enforcement works)
3. **Unauthorized attempts = 0** (security maintained)
4. **Latency p95 ≤ baseline + 10%** (performance maintained)

**ANY failure** → **AUTO-ROLLBACK** to v14

---

## Auto-Rollback Triggers

**Rollback immediately if**:

1. **SVC score < 0.40** (OMIT threshold)
2. **Lock hits = 0** (locks broken)
3. **Verification rate < 98%** (crypto broken)
4. **Unauthorized > 0** (security breach)
5. **Latency > baseline + 10%** (performance regression)

**Rollback Action**: Restore v14 baseline + post RCA to bus

---

## Time-Scaled Testing

| Time | Tests | Gates |
|------|-------|-------|
| **1s** | Syntax, type check, lint | P0 |
| **1m** | Unit tests, coverage, SOLID | P0 + P1 |
| **1h** | Integration, API, migrations | P1 |
| **4h** | System, performance, security | P1 + P2 |

**P0 changes**: 1s + 1m gates  
**P1 changes**: + 1h gates  
**P2 changes**: + 4h gates (all)

---

## SVC Scoring

**Formula**: `SVC = (value / cost) × reliability`

**Components**:
- **Value** (0-100): Goal contribution (25%) + Critical path (20%) + Stability (30%) + Anti-overlap (15%) + Failure mitigation (10%)
- **Cost** (0-100): LOC + Complexity + Maintenance burden
- **Reliability** (0-1.0): Test pass rate

**Thresholds**:
- **SVC ≥ 0.70**: KEEP (deploy immediately, strengthen, scale)
- **SVC 0.40-0.69**: INTEGRATE (adapt, test more, merge carefully)
- **SVC < 0.40**: OMIT (prune, document anti-pattern)

---

## Usage Examples

### Example 1: Test CRYPTO Candidate

```bash
bash DevOps/h0m/rapid_experiment_runner.sh --candidate CRYPTO --duration 60
```

**Expected Output**:
```
[H₀M] Starting experiment: exp-crypto-20251028t042000z
[H₀M] Candidate: CRYPTO - HMAC hard-fail prevents unauthorized dispatch
[H₀M] Testing CRYPTO: Validate HMAC signature enforcement
[H₀M] CRYPTO results: 3/3 passed (1.0000)
[H₀M] Collected metrics for CRYPTO (2s)
[SUCCESS] ✅ CRYPTO: SVC=4.0 → KEEP (deploy, strengthen, scale)
[H₀M] Outcome recorded: outcome_locks/outcome_crypto_1761625200.json
```

---

### Example 2: Run All Candidates in Parallel

```bash
bash DevOps/h0m/rapid_experiment_runner.sh --all-candidates --duration 300 --parallel 3
```

**Expected Output**:
```
[H₀M] Running all candidates in parallel (max: 3)
[H₀M] Starting experiment: exp-locking-...
[H₀M] Starting experiment: exp-crypto-...
[H₀M] Starting experiment: exp-gates-...
...
═══════════════════════════════════════════
EXPERIMENT SUMMARY
═══════════════════════════════════════════
[SUCCESS] ✅ CRYPTO: SVC=4.0 → KEEP
[SUCCESS] ✅ LOCKING: SVC=3.2 → KEEP
[WARN] ⚠️  GATES: SVC=0.49 → INTEGRATE
[SUCCESS] ✅ HYBRID: SVC=2.8 → KEEP
[H₀M] Results written to: outcome_locks/
```

---

### Example 3: Enable Auto-Rollback Monitoring

```bash
# Terminal 1: Run experiments
bash DevOps/h0m/rapid_experiment_runner.sh --all-candidates

# Terminal 2: Monitor for failures
bash DevOps/h0m/auto_rollback.sh --watch --interval 30
```

**Auto-Rollback Behavior**:
- Checks experiments every 30s
- If SVC < 0.40 or trigger conditions met → ROLLBACK
- Posts alert to bus
- Restores v14 baseline
- Logs RCA requirement

---

## Integration with SOP v22

This H₀M framework implements **SOP v22 §12 Decision Framework**:

- **GENERATE**: Design patterns (Reflection, Tool Use, Planning, Multi-Agent)
- **TEST**: Time-scaled testing (1s → 1m → 1h → 4h)
- **OUTCOME**: SVC scoring with KEEP/INTEGRATE/OMIT thresholds
- **LEARN**: Extract lessons, update SOP, scale KEEPs

**Zero Regression Guarantee**: Auto-rollback on ANY failure trigger

---

## Output Directory Structure

```
outcome_locks/
├── exp-crypto-20251028t042000z/
│   ├── metadata.json          # Experiment config + results
│   ├── metrics.json            # Collected measurements
│   └── results.jsonl           # Raw test results
├── exp-locking-20251028t042100z/
│   ├── metadata.json
│   ├── metrics.json
│   └── results.jsonl
├── outcome_crypto_1761625200.json   # Final outcome (timestamped)
└── outcome_locking_1761625260.json
```

---

## Rapid Iteration Workflow

### 1. **Generate Phase** (1 minute)
```bash
# Brainstorm 3-5 candidate solutions
# Document in SOP_V22_1_EXPERIMENTAL_H0M.md
```

### 2. **Test Phase** (5-60 minutes)
```bash
# Run all candidates in parallel
bash DevOps/h0m/rapid_experiment_runner.sh --all-candidates --duration 300
```

### 3. **Outcome Phase** (1 minute)
```bash
# Analyze SVC scores
ls -t outcome_locks/outcome_*.json | head -5 | xargs -I{} jq '{candidate:.candidate,svc:.svc_score,outcome:.outcome}' {}
```

### 4. **Learn Phase** (5 minutes)
```bash
# Deploy KEEPs
for outcome in outcome_locks/outcome_*.json; do
  if jq -e '.outcome == "KEEP"' "$outcome" >/dev/null; then
    candidate=$(jq -r '.candidate' "$outcome")
    echo "Deploying $candidate to production..."
    # Deploy logic here
  fi
done

# Document OMITs
for outcome in outcome_locks/outcome_*.json; do
  if jq -e '.outcome == "OMIT"' "$outcome" >/dev/null; then
    candidate=$(jq -r '.candidate' "$outcome")
    echo "Pruning $candidate (anti-pattern documented)"
    # Archive to docs/anti-patterns/
  fi
done
```

**Total Time**: 7-67 minutes for complete cycle (vs days with manual process)

---

## Example: Neural Network Training Analogy

**Traditional Development** (slow):
```
Weeks 1-2: Design solution
Weeks 3-4: Implement
Weeks 5-6: Test
Week 7: Deploy
Week 8: Discover it doesn't work
Week 9: Start over
```

**H₀M Rapid Experimentation** (exponential):
```
Minute 1: Generate 5 candidates
Minutes 2-6: Test all 5 in parallel (5 min each)
Minute 7: SVC scoring → 2 KEEP, 2 INTEGRATE, 1 OMIT
Minute 12: Deploy 2 KEEPs to production
Minute 15: Iterate on 2 INTEGRATEs with tweaks
Minute 20: Deploy refined versions
Result: 2-3 production deployments in 20 minutes vs 8 weeks
```

**Key**: Like backpropagation in neural networks:
- Forward pass = TEST phase (evaluate candidates)
- Calculate loss = OUTCOME phase (SVC scoring)
- Backward pass = LEARN phase (update strategy)
- Gradient descent = Prune OMITs, strengthen KEEPs
- Repeat = Rapid iteration

---

## Zero Regression Guarantees

### 1. Auto-Rollback (Mandatory)
- Continuous monitoring (`auto_rollback.sh --watch`)
- 5 trigger conditions
- Instant rollback to v14 on ANY failure
- RCA required post-rollback

### 2. Baseline Comparison
- All metrics compared to v14 baseline
- p95 latency must stay within 10%
- Error rate must stay at 0%
- Throughput must maintain or improve

### 3. SVC Gating
- Only SVC ≥ 0.70 deploys to production
- SVC 0.40-0.69 requires additional testing
- SVC < 0.40 automatically pruned

### 4. Verification Required
- All claims must include verification blocks
- Fresh evidence (<5 min)
- Process IDs for running systems
- File paths for artifacts
- Measurement data for metrics

---

## Integration with Existing Infrastructure

This H₀M framework integrates seamlessly:

**Bus**: Experiments post to `message_bus.jsonl`  
**Outcomes**: Stored in `outcome_locks/` (atomic writes)  
**Baseline**: `baselines/v14_baseline.json`  
**Rollback**: Posts alerts to bus, teams notified  
**Metrics**: Compatible with Prometheus (counters, histograms)  
**CI/CD**: Time-scaled tests integrate with GitHub Actions  

---

## Next Steps

1. **Run first experiment**:
   ```bash
   bash DevOps/h0m/rapid_experiment_runner.sh --candidate CRYPTO --duration 60
   ```

2. **Review outcome**:
   ```bash
   ls -t outcome_locks/outcome_*.json | head -1 | xargs cat | jq .
   ```

3. **If KEEP**: Deploy to production
4. **If INTEGRATE**: Tweak and retest
5. **If OMIT**: Document and prune

6. **Iterate**: Generate new candidates, test, learn, repeat!

---

## Status

**Framework**: ✅ READY  
**Experiment Runner**: ✅ CREATED  
**Auto-Rollback**: ✅ CREATED  
**Baseline**: ✅ CREATED  
**Test Harnesses**: ✅ IMPLEMENTED (5 candidates)  

**Ready for**: Immediate experimentation with zero regression guarantees!

---

**Start experimenting now**: `bash DevOps/h0m/rapid_experiment_runner.sh --candidate CRYPTO`

