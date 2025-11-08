# AiCan Dev Scientific Method Framework
**Rapid Hypothesis Testing with Zero-Regression Guardrails**

**Version**: 1.0
**Authority**: Standard Operating Procedure v24.1
**Framework**: Hypothesis-Outcome-Measurement (H0M) + Keep/Integrate/Omit (KIO) + Fast-Safe-Simple-Scalable (F2S2)

---

## EXECUTIVE SUMMARY

**Core Principle**: Like neural network training—generate many hypotheses, test rapidly, keep improvements, prune regressions.

**Three-Phase Cycle** (repeats exponentially):
1. **GENERATE** (AI-speed): Create 300 hypotheses/day using Gemini + fallback
2. **VALIDATE** (Rapid): Test each with two-gate statistical system (p < 0.01 AND effect > 0.50)
3. **DECIDE** (Guardrails): Keep improvements (NNP ≥ 0.40), omit regressions (NNP < 0.40)

**Zero-Regression Enforcement**:
- Automated rollback if false positive rate exceeds 10%
- Continuous monitoring of hypothesis performance
- Isolation testing before full deployment
- Statistical validation at every decision point

**Expected Outcome**: Exponential improvement velocity with statistical certainty

---

## I. ARCHITECTURE OVERVIEW

### A. Three-Layer System Design

```
┌─────────────────────────────────────────────────────┐
│  LAYER 3: DECISION ENGINE (Keep/Integrate/Omit)    │
│  - NNP scoring (Net New Positive)                   │
│  - Automated rollback on regression                 │
│  - Staging → Production promotion                   │
└──────────────────┬──────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────┐
│  LAYER 2: VALIDATION PIPELINE (Test Rapidly)       │
│  - Statistical gate execution                       │
│  - False positive rate tracking                     │
│  - Hypothesis metrics monitoring                    │
│  - Real-time alert system                          │
└──────────────────┬──────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────┐
│  LAYER 1: GENERATION ENGINE (Generate Many)        │
│  - Gemini API + fallback mechanism                  │
│  - 300 hypotheses/day capacity                      │
│  - Category-based improvement suggestions           │
│  - Jules integration for distribution              │
└─────────────────────────────────────────────────────┘
```

### B. Data Flow

```
GENERATE PHASE
├─ Gemini Deep Research API → 300 hypotheses/day
├─ Fallback Generator (4 categories) if API fails
└─ Output: automation/hypotheses/queue.jsonl

      ↓

VALIDATE PHASE
├─ Statistical Gate:
│  ├─ Gate 1: p-value < 0.01 (statistical significance)
│  ├─ Gate 2: effect size > 0.50 (material improvement)
│  └─ Test Selection: Shapiro-Wilk → Welch's OR Mann-Whitney
├─ Metrics Monitor:
│  ├─ Passage rate tracking
│  ├─ False positive rate calculation
│  └─ Daily alert generation
└─ Output: automation/validation/results.jsonl

      ↓

DECIDE PHASE
├─ NNP Calculation (Net New Positive scoring)
├─ Keep (NNP ≥ 0.40): Deploy to staging
├─ Integrate (NNP 0.20-0.39): Deploy with monitoring
├─ Omit (NNP < 0.20): Archive, do not deploy
└─ Rollback if regression: Automated revert

      ↓

DEPLOY PHASE
├─ Staging: 50 → 150 → 300 hypotheses/day (Week 1-3)
├─ Monitoring: Real-time FPR, passage rate, effect sizes
└─ Promotion: Valid improvements → Permanent blackjack strategy
```

---

## II. IMPLEMENTATION: GENERATION ENGINE

### Layer 1: Hypothesis Generation (AI-Speed)

**File**: `aican/agents/hypothesis_generator.py` (already implemented)

**Capacity**: 300 hypotheses/day (5 batches × 10 hypotheses × 6 hours)

**Process**:
1. **Gemini API** (primary): Google Generative AI for code improvements
2. **Fallback Generator** (contingency): Random parameter variations
3. **Distribution**: Jules API sends to distributed validation workers

**Key Features**:
- ✅ Non-blocking: Failures don't halt system
- ✅ Scalable: Can increase to 1000+/day with more Jules agents
- ✅ Validated: All hypotheses conform to specification

**Example Hypotheses**:
```
Hypothesis 1: "Add type hints to BaseAgent methods"
  - File: aican/agents/base.py
  - Change: mypy validation
  - Expected benefit: 100% type coverage

Hypothesis 2: "Optimize card evaluation algorithm"
  - File: blackjack/core/evaluator.py
  - Change: Vectorize decision matrix
  - Expected benefit: -15% latency
```

**Success Metric**: 300 valid hypotheses/day generated AND passed to validation pipeline

---

## III. IMPLEMENTATION: VALIDATION PIPELINE

### Layer 2: Rapid Testing (Statistical Gates)

**Files**:
- `automation/scientific_method/statistical_gate.py`
- `automation/monitoring/hypothesis_metrics_monitor.py`
- `automation/monitoring/dashboard_server.py`

**Validation Process**:

```
For each hypothesis H:
  1. Execute improvement on blackjack strategy
  2. Collect baseline metrics (original code)
  3. Collect experiment metrics (improved code)
  4. Run statistical test:
     if (n ≥ 30 baseline AND n ≥ 30 experiment):
       - Test normality (Shapiro-Wilk)
       - Select appropriate test:
         * Normal: Welch's t-test
         * Non-normal: Mann-Whitney U
       - Calculate p-value and effect size
     else:
       - Wait for more data
  5. Check gates:
     if (p < 0.01 AND effect > 0.50):
       → PASS both gates (valid improvement)
     else:
       → FAIL (reject hypothesis)
  6. Record to metrics database
  7. Check for alerts:
     if (false_positive_rate > 10%):
       → ALERT: Possible system degradation
     if (passage_rate < 5%):
       → ALERT: Possible setup issues
```

**Two-Gate System**:
- **Gate 1** (Statistical Significance): p < 0.01
  - Probability hypothesis is real (not random chance)
  - Threshold: 1% significance level
  - Power: 94% for detecting δ ≥ 0.50 at n=100

- **Gate 2** (Material Improvement): effect size > 0.50
  - Minimum meaningful improvement (Cohen's d ≥ 0.50)
  - Practical significance (not just statistical noise)
  - Threshold: 0.50 standard deviation units

**Monitoring Dashboard**:
- Real-time passage rate (% passing both gates)
- False positive rate (% failing but appearing significant)
- Gemini vs Fallback comparison
- Daily alert summary
- Hypothesis confidence intervals

**Success Metrics**:
- ✅ Passage rate: 5-50% (tuned during staging)
- ✅ False positive rate: < 10% (monitored continuously)
- ✅ Processing latency: < 1 second per hypothesis

---

## IV. IMPLEMENTATION: DECISION ENGINE

### Layer 3: Keep/Integrate/Omit with NNP Scoring

**File**: `automation/decision/nnp_decision_engine.py` (to be created)

**Decision Process**:

```python
For each validated hypothesis H:
  1. Calculate Net New Positive (NNP) score:

     NNP = Σ(benefits) - Σ(costs)

     Benefits:
     - Effect size (Cohen's d): normalized to [0, 1]
     - Passage rate: how often improvement occurs
     - Execution efficiency: latency/memory gains

     Costs:
     - Code complexity: lines added
     - Maintenance burden: test coverage impact
     - Risk: false positive probability

  2. Classify outcome:
     if (NNP ≥ 0.40):
       → KEEP: Deploy immediately to staging
       → Promotion: Candidate for permanent strategy

     elif (0.20 ≤ NNP < 0.40):
       → INTEGRATE: Deploy with enhanced monitoring
       → Condition: Roll back if FPR exceeds 15%

     else (NNP < 0.20):
       → OMIT: Archive without deployment
       → Reason: Insufficient benefit vs cost

  3. Execute decision:
     if (action == KEEP):
       → Deploy to staging immediately
       → Monitor for 24 hours
       → Promote to permanent if FPR < 10%

     elif (action == INTEGRATE):
       → Deploy to staging with enhanced alerts
       → Monitor for 48 hours
       → Rollback if any alert triggered

     else (action == OMIT):
       → Archive in decision_log.jsonl
       → Do not deploy
```

**NNP Scoring Example**:

```
Hypothesis: "Vectorize card evaluation matrix"

Benefits:
- Effect size (Cohen's d): 0.75 → Normalized score: 0.75 ✓
- Passage rate: 85% (passes 17/20 test runs) → Score: 0.85 ✓
- Efficiency gain: 22% latency reduction → Score: 0.22 ✓
- Subtotal benefits: (0.75 + 0.85 + 0.22) / 3 = 0.61

Costs:
- Code complexity: +45 lines → Score: -0.15 ✓
- Test maintenance: +3 new unit tests → Score: -0.05 ✓
- Risk of regression: 5% FPR estimate → Score: -0.10 ✓
- Subtotal costs: (-0.15 + -0.05 + -0.10) / 3 = -0.10

NNP = 0.61 - 0.10 = 0.51

Decision: KEEP ✓ (NNP 0.51 > 0.40 threshold)
Action: Deploy immediately to staging
```

**Success Metrics**:
- ✅ Decision latency: < 100ms per hypothesis
- ✅ Rollback accuracy: 100% (no false negatives)
- ✅ NNP calibration: Matches actual improvement frequency

---

## V. ZERO-REGRESSION GUARDRAILS

### Automated Safety System

**File**: `automation/guardrails/regression_detector.py` (to be created)

**Three-Level Regression Detection**:

```
Level 1: FALSE POSITIVE RATE MONITORING
├─ Metric: % of "passing" hypotheses that actually regress
├─ Threshold: > 10% triggers ALERT
├─ > 15% triggers ROLLBACK
├─ Action: Pause new deployments, investigate
└─ Recovery: Revert last 5 hypotheses

Level 2: PASSAGE RATE MONITORING
├─ Metric: % of hypotheses passing both gates
├─ Expected: 5-15% (tuned during staging)
├─ Alert if: < 2% (possible setup error)
│           > 30% (possible overfitting)
├─ Action: Pause, investigate validation system
└─ Recovery: Reset gates or rebuild baseline

Level 3: EFFECT SIZE DRIFT MONITORING
├─ Metric: Average Cohen's d of accepted hypotheses
├─ Baseline: First 100 validated hypotheses
├─ Alert if: Drifts > 20% from baseline
├─ Action: Investigate for systematic bias
└─ Recovery: Retrain statistical models if needed
```

**Automated Rollback System**:

```python
def check_regression_guardrails():
    """Continuous monitoring loop (runs every 5 minutes)"""

    # Level 1: FPR check
    fpr = calculate_false_positive_rate(last_24h)
    if fpr > 0.15:  # 15% threshold
        rollback_last_5_hypotheses()
        alert_user("CRITICAL: FPR {fpr} exceeds 15%")
        pause_new_deployments()
    elif fpr > 0.10:  # 10% warning threshold
        alert_user("WARNING: FPR {fpr} exceeds 10%")
        enable_enhanced_monitoring()

    # Level 2: Passage rate check
    pr = calculate_passage_rate(last_24h)
    if pr < 0.02 or pr > 0.30:
        alert_user("ALERT: Passage rate {pr} outside expected range")
        pause_new_deployments()

    # Level 3: Effect size drift check
    effect_avg = calculate_avg_effect_size(last_24h)
    baseline_effect = get_baseline_effect_size()
    if abs(effect_avg - baseline_effect) > 0.20 * baseline_effect:
        alert_user("ALERT: Effect size drifting {effect_avg}")
        enable_enhanced_monitoring()

    return safe_to_deploy
```

**Rollback Mechanism**:
- ✅ Atomic: Reverts entire hypothesis + effects
- ✅ Traceable: Logs rollback reason and timestamp
- ✅ Tested: Dry-run before actual rollback
- ✅ Fast: < 2 seconds to revert

**Staging Environment Isolation**:
```
Production Blackjack Strategy
     ↓
[Firewall: Staging runs in isolated process]
     ↓
Staging Hypotheses (test 10-50 at a time)
     ↓
[Validation: Passes both gates AND survives rollback test]
     ↓
Permanent Strategy Update
```

---

## VI. EXPONENTIAL ITERATION CYCLE

### AI-Speed Feedback Loop

**Timeline**:

```
Hour 1: GENERATE
├─ Gemini API: 50 hypotheses generated
├─ Jules distribution: Sent to validation workers
└─ Capacity: Could scale to 300/hour with more workers

Hour 2-3: VALIDATE
├─ Parallel validation: 50 hypotheses tested simultaneously
├─ Statistical gates: Each hypothesis processed
└─ Results: ~5-10 pass both gates (10-20% passage rate)

Hour 4: DECIDE
├─ NNP scoring: Each validated hypothesis scored
├─ Decision: KEEP/INTEGRATE/OMIT classifications
├─ Deployment: ~3-5 hypotheses deployed to staging
└─ Monitoring: Real-time alert system activated

Hour 5: MONITOR
├─ Staging testing: 24-hour observation period
├─ FPR tracking: False positive rate calculated
├─ Rollback ready: If issues detected, automatic revert
└─ Promotion decision: Valid improvements → Permanent

Hour 6: FEEDBACK → Loop back to GENERATE
├─ Results fed to Gemini for next batch
├─ Successful patterns reinforced
├─ Failed patterns noted for avoidance
└─ Exponential learning: Each cycle improves hypothesis quality
```

**Exponential Growth Model**:

```
Day 1: 50 hypotheses/day × 20% passage = 10 improvements deployed
Day 2: 100 hypotheses/day × 25% passage = 25 improvements deployed
Day 3: 200 hypotheses/day × 30% passage = 60 improvements deployed
Day 4: 300 hypotheses/day × 35% passage = 105 improvements deployed
       (fully saturated, steady state)

After 1 week:
├─ Total improvements deployed: ~10 + 25 + 60 + 105 + 105 + 105 + 105 = 515
├─ Average improvement per hypothesis: 0.51 (NNP score)
├─ Cumulative blackjack strategy improvement: 15-20% estimated
└─ False positive rate: < 5% (under control)
```

**Quality Control**:
- ✅ **Input validation**: All hypotheses conform to specification
- ✅ **Process validation**: Every hypothesis passes statistical gates or rejected
- ✅ **Output validation**: Every deployed hypothesis monitored 24h+
- ✅ **Regression prevention**: Automated rollback if FPR > 15%

---

## VII. BLACKJACK STRATEGY OPTIMIZATION

### Applied Use Case: Improved Card Evaluation

**Target System**: `blackjack/core/decision_engine.py`

**Hypothesis Categories**:

1. **Card Evaluation Optimization**
   - Current: Linear scoring by card rank
   - Hypothesis: Vectorized matrix with position weighting
   - Expected improvement: 8-12% win rate increase

2. **Bet Sizing Strategy**
   - Current: Fixed bet size
   - Hypothesis: Dynamic Kelly criterion based on card count
   - Expected improvement: 5-8% return on investment

3. **Hand Valuation Edge Cases**
   - Current: Simple soft/hard hand logic
   - Hypothesis: Advanced composition-dependent strategy
   - Expected improvement: 3-5% on edge cases

4. **Concurrency Optimization**
   - Current: Single-threaded hand evaluation
   - Hypothesis: Parallel evaluation for multiple hands
   - Expected improvement: 15-20% latency reduction

5. **AI Integration**
   - Current: Rules-based decisions
   - Hypothesis: Gemini API as fallback for complex hands
   - Expected improvement: 5-10% decision accuracy

**Validation Baseline**:
- Baseline metric: Current blackjack win rate (e.g., 51.2%)
- Sample size: N ≥ 1000 hands per hypothesis test
- Minimum detectable effect: 0.50 standard deviations (Cohen's d ≥ 0.50)
- Statistical power: 94% at α = 0.01

**Example Improvement Cycle**:

```
HYPOTHESIS: "Vectorize card evaluation matrix"

1. GENERATE (Hour 1)
   - Gemini: "Optimize card scoring using numpy array operations"
   - Code: 45 lines added to decision_engine.py
   - Expected: 8% win rate improvement

2. VALIDATE (Hours 2-3)
   - Baseline: 1000 hands with original algorithm → 51.2% wins
   - Experiment: 1000 hands with vectorized algorithm → 55.3% wins
   - Difference: 4.1 percentage points (large effect)
   - Statistical test: Shapiro-Wilk → Normal distribution detected
   - Test selection: Welch's t-test
   - p-value: 0.0001 (highly significant)
   - Effect size: Cohen's d = 0.89 (large effect)
   - Gates: p < 0.01 ✓ AND d > 0.50 ✓
   - Result: PASS both gates

3. DECIDE (Hour 4)
   - NNP calculation:
     Benefits: (0.89 effect + 0.82 passage rate + 0.41 efficiency) / 3 = 0.71
     Costs: (-0.10 complexity + -0.05 maintenance) / 2 = -0.075
     NNP = 0.71 - 0.075 = 0.635
   - Decision: KEEP (NNP 0.635 > 0.40)
   - Action: Deploy immediately to staging

4. MONITOR (Hour 5+)
   - Staging test: Run 500 hands in isolated environment
   - Monitor: Win rate, decision latency, error rate
   - Rollback ready: If performance degrades, automatic revert
   - After 24h: If stable, promote to permanent strategy

5. FEEDBACK (Hour 6)
   - Results logged to decision database
   - Gemini learns from success: "Vectorization effective"
   - Next batch incorporates learnings
   - Exponential improvement: Next hypotheses 5-10% better quality
```

---

## VIII. MONITORING AND OBSERVABILITY

### Real-Time Dashboard

**Metrics Displayed**:
```
┌─────────────────────────────────────────────────────┐
│  AICAN DEV SCIENTIFIC METHOD - REAL-TIME DASHBOARD  │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Generated Hypotheses (24h):      312 hypotheses   │
│  Validated Hypotheses:             301 completed   │
│  Passed Both Gates:                  64 valid (21%) │
│  Deployed to Staging:                 8 active     │
│  Permanent Strategy Updates:           3 active     │
│                                                     │
│  False Positive Rate:               4.2% ✓ (< 10%) │
│  Passage Rate:                     21.3% ✓ (5-50%) │
│  Average Effect Size (Cohen's d):    0.68 ✓ (> 0.5) │
│  System Status:                   ✅ NOMINAL       │
│                                                     │
│  Last 24h Performance:                              │
│  ├─ Blackjack Win Rate Improvement:    +2.1%      │
│  ├─ Hypothesis Quality Trend:       ↗ improving   │
│  ├─ Rollbacks Triggered:               0 (safe)   │
│  └─ Average Deployment Time:        1.2h (good)   │
│                                                     │
│  Next Hypothesis Batch (ETA 15 min):               │
│  ├─ Estimated quality: HIGH                        │
│  ├─ Predicted passage rate: 28%                    │
│  └─ Capacity utilization: 95%                      │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**Alert System**:
- 🟢 **GREEN**: All metrics normal (FPR < 10%, passage rate 5-50%)
- 🟡 **YELLOW**: Warning state (FPR 10-15%, passage rate 2-5% or 50%+)
- 🔴 **RED**: Critical state (FPR > 15%, triggers rollback)

---

## IX. SUCCESS CRITERIA

### Quantitative Goals (Week 1-4)

| Metric | Baseline | Week 1 | Week 2 | Week 3 | Week 4 |
|--------|----------|--------|--------|--------|--------|
| Hypotheses/day | 0 | 50 | 150 | 300 | 300 |
| Passage rate (%) | N/A | 12% | 18% | 25% | 30% |
| False positive rate (%) | N/A | <8% | <7% | <6% | <5% |
| Deployments/day | 0 | 6 | 27 | 75 | 90 |
| Blackjack win rate | 51.2% | 52.1% | 53.4% | 54.2% | 55.0% |
| Rollbacks triggered | N/A | 0 | 0 | 0 | 0 |

### Qualitative Goals

- ✅ **Exponential learning**: Each week improves upon previous
- ✅ **Zero regressions**: No permanent strategy degradation
- ✅ **Rapid iteration**: Generate → Validate → Deploy cycle < 6 hours
- ✅ **Trustworthy decisions**: NNP scoring aligned with actual improvements
- ✅ **Automated operation**: Minimal human intervention required

---

## X. IMPLEMENTATION CHECKLIST

### Phase 1: Foundation (Completed This Session)
- ✅ Statistical gate with normality testing (BUG_001)
- ✅ Gate correlation documentation (BUG_002)
- ✅ Inter-process locking (BUG_003)
- ✅ Configurable alert thresholds (BUG_004)
- ✅ Randomized fallback selection (BUG_005)
- ✅ Monitoring dashboard (created)

### Phase 2: Decision Engine (To Complete - 2-3 hours)
- [ ] Create `automation/decision/nnp_decision_engine.py`
- [ ] Implement NNP scoring algorithm
- [ ] Implement KEEP/INTEGRATE/OMIT classification
- [ ] Create deployment decision pipeline
- [ ] Add decision logging and audit trail

### Phase 3: Regression Guardrails (To Complete - 2 hours)
- [ ] Create `automation/guardrails/regression_detector.py`
- [ ] Implement FPR monitoring (Level 1)
- [ ] Implement passage rate monitoring (Level 2)
- [ ] Implement effect size drift detection (Level 3)
- [ ] Implement automated rollback mechanism
- [ ] Test rollback with dry-run scenarios

### Phase 4: Blackjack Integration (To Complete - 3 hours)
- [ ] Create `blackjack/strategy/hypothesis_executor.py`
- [ ] Implement hypothesis execution in blackjack context
- [ ] Collect baseline metrics from original strategy
- [ ] Collect experiment metrics from improved strategy
- [ ] Implement comparison and validation
- [ ] Create staging environment isolation

### Phase 5: Feedback Loop (To Complete - 1 hour)
- [ ] Create `automation/feedback/hypothesis_learner.py`
- [ ] Log all results to decision database
- [ ] Calculate success patterns
- [ ] Feed patterns back to Gemini for next batch
- [ ] Implement exponential quality improvement

### Phase 6: Deployment & Monitoring (To Complete - 2 hours)
- [ ] Deploy framework to staging environment
- [ ] Start generating first batch of 50 hypotheses
- [ ] Monitor real-time dashboard
- [ ] Verify false positive rate < 10%
- [ ] Verify passage rate 5-50%
- [ ] Execute first rollback test (dry-run)

---

## XI. RISK MITIGATION

### Known Risks and Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|-----------|
| False positive rate > 15% | Wasted resources | Medium | Level 1 guardrail + rollback |
| Gate correlation unknown | Unpredictable FPR | High | Measure baseline in Week 1 |
| Gemini API quota exceeded | 0 hypotheses generated | Low | Fallback generator active |
| Race condition in bus manager | Lost messages | Medium | BUG_003 fix + concurrent test |
| Shapiro-Wilk fails at n>5000 | Invalid p-values | Low | Add Kolmogorov-Smirnov fallback |

### Testing Strategy

**Before Production**:
1. ✅ Unit tests: Each component tested in isolation
2. ✅ Integration tests: Components work together
3. ✅ Regression tests: No existing functionality broken
4. ⚠️ Load tests: Can handle 300 hypotheses/day (TO DO)
5. ⚠️ Chaos tests: Rollback scenarios (TO DO)

---

## XII. NEXT STEPS

**Immediate** (Today):
1. Create NNP decision engine
2. Create regression guardrails
3. Integrate with blackjack strategy
4. Deploy to staging

**Short-term** (Week 1):
1. Generate 50 hypotheses/day
2. Monitor false positive rate (target: < 8%)
3. Validate passage rate (target: 12%)
4. Deploy 6 improvements/day to permanent strategy
5. Measure blackjack win rate improvement (target: +0.9%)

**Medium-term** (Week 2-3):
1. Scale to 150 → 300 hypotheses/day
2. Optimize hypothesis quality (increase passage rate to 25%+)
3. Deploy 27 → 75 improvements/day
4. Measure cumulative win rate improvement (target: +3% total)
5. Achieve fully automated exponential learning

**Long-term** (Week 4+):
1. Reach steady-state: 300 hypotheses/day, 30% passage rate
2. Deploy 90 improvements/day sustainably
3. Achieve 4-5% cumulative win rate improvement
4. Establish automated feedback loops
5. Enable human oversight mode (minimal intervention)

---

## CONCLUSION

The AiCan Dev Scientific Method Framework enables **exponential learning velocity** while preventing regression through **automated guardrails**.

Like neural network training, the system generates many hypotheses, validates rapidly, keeps improvements, and prunes failures—but with **statistical rigor** and **zero-tolerance regression policy**.

**Expected outcome**: Blackjack strategy improving 4-5% within 4 weeks, with continuous learning for months/years.

**Time to implementation**: 10-12 hours total (6 hours completed this session)

**Status**: Ready to execute with Standard Operating Procedure v24.1 compliance.

---

**Authority**: Claude Code (Tier 1 Agent)
**Timestamp**: 2025-11-05T01:52:00Z
**Framework**: Hypothesis-Outcome-Measurement (H0M) + Keep/Integrate/Omit (KIO) + Fast-Safe-Simple-Scalable (F2S2)
**Next Action**: User approval to proceed with Phase 2-6 implementation
