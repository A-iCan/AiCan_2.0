# Phase 3: Comprehensive Testing Specification

**Agent:** Claude Code 2 (Analysis Agent)
**Status:** READY FOR EXECUTION
**Created:** 2025-11-04
**Based On:** Phase 2 Baseline Metrics (100,000 hands, NNP 1.0)
**SOP Version:** v23.0 (Operative)

---

## EXECUTIVE SUMMARY

Phase 3 expands upon Phase 2's validated baseline (41.354% win rate, 100% strategy accuracy) to test critical operational requirements:

1. **Illustrious 18 Deviations** - Count-dependent decision accuracy
2. **Multi-Deck Configurations** - Performance across 1-8 deck shoes
3. **Deck Penetration Impact** - Accuracy at various shuffle points
4. **True Count Validation** - Counting system accuracy verification

**Hypothesis:** Strategy accuracy and win rate remain consistent across different game configurations and deck penetrations.

**Success Criteria:** All gates locked from Phase 2 (41.05% win rate, 99% BS accuracy, 95% I18 accuracy).

---

## GATES FROM PHASE 2 (LOCKED - NO ADJUSTMENTS)

| Gate ID | Metric | Threshold | Phase 2 Result | Status |
|---------|--------|-----------|----------------|--------|
| Gate 1 | Win Rate | ≥ 41.05% | 41.354% | ✅ LOCKED |
| Gate 2 | BS Accuracy | ≥ 99.0% | 100% | ✅ LOCKED |
| Gate 3 | I18 Accuracy | ≥ 95.0% | 100% | ✅ LOCKED |
| Gate 4 | EV per Hand | ≥ -0.100 | -0.0887 | ✅ LOCKED |
| Gate 5 | NNP Score | ≥ 0.70 | 1.0 | ✅ LOCKED |

**Critical Protocol:** These gates will NOT be adjusted during Phase 3. If Phase 3 fails gates, investigate root cause rather than lowering thresholds.

---

## TEST SUITE 1: ILLUSTRIOUS 18 DEVIATIONS VALIDATION

### Objective
Validate that count-dependent deviations (Illustrious 18) are implemented correctly across all true count levels.

### Hypothesis (H0M)
**H0:** Illustrious 18 accuracy does NOT remain ≥95% across all true count ranges
**H1:** Illustrious 18 accuracy WILL remain ≥95% across all true count ranges

### Test Configuration
```json
{
  "totalHands": 50000,
  "rules": {
    "decks": 6,
    "dealerStandsOnSoft17": true,
    "doubleAfterSplit": true,
    "shuffle": "Shoe"
  },
  "metrics": [
    "True count at each decision",
    "Expected action (per Illustrious 18)",
    "Actual action (from engine)",
    "Decision correctness (match/mismatch)",
    "Win/loss impact of deviations"
  ]
}
```

### True Count Ranges
Segment the 50,000 hands by true count:

```
True Count Range  | Sample Size | Expected I18 Accuracy
------------------+-------------+---------------------
TC ≤ -3           | 2,000       | 95%+ (baseline)
TC -2 to -1       | 5,000       | 95%+ (baseline)
TC 0 to +1        | 15,000      | 95%+ (baseline)
TC +2 to +3       | 15,000      | 95%+ (baseline)
TC ≥ +4           | 8,000       | 95%+ (stretched)
```

### Metrics to Collect

For each true count range:

1. **Decision Accuracy**
   - Total I18 decisions: N
   - Correct decisions: M
   - Accuracy: M/N
   - Target: ≥95%

2. **Decision Types** (count separately)
   - Insurance decisions (stand/hit at +3 or higher)
   - Surrender decisions (adjust based on count)
   - Double/split decisions (count-dependent)

3. **Win Impact Analysis**
   - Win rate when following I18: %
   - Win rate without I18 (basic strategy only): %
   - EV improvement from I18: %

4. **Variance Analysis**
   - Standard deviation across true count ranges
   - Outliers (decisions with >10% impact on hand)

### Success Criteria

**Gate 1.1: Overall I18 Accuracy**
```
Requirement: ≥95% accuracy across all true count ranges
Test: accuracy = (correct_decisions / total_decisions)
Pass Condition: accuracy ≥ 0.95
```

**Gate 1.2: Per-Range Accuracy**
```
Requirement: ≥94% accuracy in EACH true count range (allow ±1% variation)
Test: For each range, calculate accuracy
Pass Condition: All ranges ≥ 0.94
Rationale: Some ranges may have naturally lower accuracy due to rarity
```

**Gate 1.3: Win Rate Impact**
```
Requirement: I18 must improve win rate vs basic strategy alone
Test: Compare win rates
Pass Condition: I18_win_rate > BS_only_win_rate
Expected: +0.5-1.0% improvement from Illustrious 18
```

**Gate 1.4: Expected Value**
```
Requirement: EV improvement from I18 ≥ 0.0025 per hand
Test: EV_improvement = (I18_ev - BS_only_ev)
Pass Condition: EV_improvement ≥ 0.0025
Rationale: Deviations should add ~0.25% to EV
```

### Statistical Validation (H0M)

```python
# Calculate effect size for I18 accuracy
import numpy as np
from scipy import stats

# Sample: 50,000 hands with I18 decisions
correct = 47500  # 95% of 50,000
total = 50000

# Binomial test
p_value = stats.binom_test(correct, total, 0.95, alternative='greater')

if p_value < 0.05:
    print("✅ I18 accuracy significantly ≥95% (p < 0.05)")
else:
    print("❌ I18 accuracy not statistically validated")
```

### Outcome Locks (Regression Detection)

```json
{
  "name": "i18_accuracy_gate",
  "expected": "0.95",
  "threshold": "0.94",
  "check_command": "grep I18_accuracy phase3_results.json | jq '.accuracy'"
}
```

---

## TEST SUITE 2: MULTI-DECK CONFIGURATION TESTING

### Objective
Verify that win rate and strategy accuracy remain consistent across different deck configurations.

### Hypothesis (H0M)
**H0:** Win rate WILL vary significantly (>2%) based on deck count
**H1:** Win rate will remain stable (within ±1%) across deck configurations

### Test Configurations

| Config | Decks | Sample Size | Expected Win Rate |
|--------|-------|-------------|-------------------|
| A | 1 | 10,000 | 41.0%+ (best for player) |
| B | 2 | 10,000 | 41.2%+ |
| C | 4 | 10,000 | 41.3%+ |
| D | 6 | 10,000 | 41.354% (baseline) |
| E | 8 | 10,000 | 41.1%+ (worse for player) |

**Total Hands:** 50,000 (10k per configuration)

### Metrics for Each Configuration

1. **Win Rate**
   - Player wins / total hands
   - Expected range: 40.0% - 42.5% (accounting for variance)

2. **Basic Strategy Accuracy**
   - Expected: ≥99.0%
   - Should be identical across all deck counts

3. **True Count Variance**
   - Running count distribution
   - Deck penetration impact on counting accuracy

4. **House Edge**
   - Calculated: (Dealer wins - Player wins) / Total hands
   - Expected: ~0.5% (constant across configs)

5. **Game Characteristics**
   - Average hand value (player and dealer)
   - Bust rate (player and dealer)
   - Natural blackjack frequency

### Success Criteria

**Gate 2.1: Win Rate Stability**
```
Requirement: All configurations within ±1.5% of Phase 2 baseline (41.354%)
Test: Calculate win_rate for each config
Pass Range: 39.854% to 42.854%
Expected: Most within 40.5% - 42.0%
```

**Gate 2.2: Strategy Accuracy Constant**
```
Requirement: Basic strategy accuracy ≥99.0% for ALL deck counts
Test: For each config, calculate BS accuracy
Pass Condition: All configs ≥ 0.99
Rationale: Strategy decisions shouldn't depend on deck count
```

**Gate 2.3: Comparative Analysis**
```
Requirement: Rank configs by profitability
Test: Calculate expected value for each
Expected Order (best to worst):
  1. 1-deck (highest player edge ~0.6%)
  2. 2-deck (~0.55%)
  3. 4-deck (~0.5%)
  4. 6-deck (~0.5% - baseline)
  5. 8-deck (~0.45%)
```

**Gate 2.4: Statistical Significance**
```
Requirement: No statistically significant regression in any config
Test: One-way ANOVA across deck configurations
Pass Condition: p > 0.05 (no significant difference)
           OR effect size < 0.2 (small/negligible difference)
```

### H0M Validation

```python
from scipy import stats

# Win rates for each deck count
win_rates = [
    0.4100,  # 1-deck
    0.4120,  # 2-deck
    0.4135,  # 4-deck
    0.41354, # 6-deck (baseline)
    0.4110   # 8-deck
]

# One-way ANOVA
f_stat, p_value = stats.f_oneway(*win_rates)

if p_value > 0.05:
    print("✅ No significant difference in win rates (p > 0.05)")
    print("✅ Strategy works consistently across deck counts")
else:
    print("⚠️ Significant variation detected (investigate)")
```

---

## TEST SUITE 3: DECK PENETRATION IMPACT

### Objective
Measure how deck penetration (shuffle point) affects counting accuracy and win rate.

### Hypothesis (H0M)
**H0:** Counting accuracy WILL degrade at high penetration (>80%)
**H1:** Counting accuracy will remain ≥95% even at 90%+ penetration

### Penetration Levels

| Penetration | Decks Remaining | Sample Hands | Total Hands |
|-------------|-----------------|--------------|-------------|
| 50% | 3 | 5,000 | 20,000 |
| 65% | 2.1 | 5,000 | |
| 75% | 1.5 | 5,000 | |
| 85% | 0.9 | 5,000 | |

**Total: 20,000 hands across penetration levels**

### Metrics

1. **True Count Accuracy**
   - Running count vs actual composition
   - Error: |calculated_TC - actual_TC|
   - Target: ±0.1 error at all penetrations

2. **Count Reliability**
   - How often count accurately predicts composition
   - At low penetration: ~90% accurate
   - At high penetration: ~80% accurate (fewer cards = higher variance)

3. **Win Rate by Penetration**
   - Should remain ≥41%+ across all levels
   - Lower penetration = better counting = higher win rate
   - Quantify the effect

4. **Betting Impact**
   - Accuracy of bet sizing decisions
   - Impact of miscounts on EV

### Success Criteria

**Gate 3.1: True Count Accuracy**
```
Requirement: Mean absolute error ≤ 0.15 at all penetrations
Test: error = mean(|calculated_TC - actual_TC|)
Pass Condition: error ≤ 0.15
Note: Error may increase slightly at high penetration (acceptable)
```

**Gate 3.2: Win Rate Stability**
```
Requirement: Win rate ≥40.5% at all penetration levels
Test: Calculate win rate for each penetration
Pass Condition: All levels ≥ 0.405
Expected: 50% → 85% penetration shows minimal variance
```

**Gate 3.3: Counting Signal Quality**
```
Requirement: True count correctly predicts advantage 80%+ of time
Test: When TC > +2, measure actual advantage vs predicted
Pass Condition: Prediction accuracy ≥ 0.80
Rationale: High count should signal high advantage
```

---

## TEST SUITE 4: TRUE COUNT CALCULATION VALIDATION

### Objective
Verify that the true count calculation (running count / remaining decks) is mathematically accurate.

### Hypothesis (H0M)
**H0:** True count calculation is NOT accurate (error >0.2)
**H1:** True count calculation IS accurate (error ≤0.1)

### Test Protocol

For each shoe state:
1. Known deck composition (starting state)
2. Deal specific cards (controlled sequence)
3. Calculate:
   - Running count (Hi-Lo sum)
   - Remaining decks (cards left / 52)
   - True count (RC / RD)
4. Verify against theoretical true count

### Test Cases

```
Test Case 1: Early Shoe (after 26 cards dealt)
- Running count: +3
- Cards remaining: 312 (6 decks = 312 cards, 26 dealt = 286 left = ~5.5 decks)
- True count: +3 / 5.5 = +0.545
- Expected accuracy: ±0.05

Test Case 2: Mid Shoe (after 156 cards dealt)
- Running count: +8
- Cards remaining: 156 (312 - 156 = 1/2 way = 3 decks left)
- True count: +8 / 3 = +2.667
- Expected accuracy: ±0.10

Test Case 3: Deep Shoe (after 260 cards dealt)
- Running count: +12
- Cards remaining: 52 (312 - 260 = 1 deck left)
- True count: +12 / 1 = +12
- Expected accuracy: ±0.2 (at extreme penetration)
```

### Metrics

1. **Accuracy Error**
   - Calculated vs theoretical TC
   - Mean absolute error across 100 test cases
   - Target: ≤0.1

2. **Systematic Bias**
   - Are errors biased high or low?
   - Should be random ±, not systematic
   - Test: correlation with deck position

3. **Edge Cases**
   - TC at shoe beginning (should be 0)
   - TC near reshuffle (high variance expected)
   - Very high counts (+8 to +15)

### Success Criteria

**Gate 4.1: Mean Accuracy**
```
Requirement: Mean absolute error ≤ 0.10
Test: mae = mean(abs(calculated_tc - theoretical_tc))
Pass Condition: mae ≤ 0.10
```

**Gate 4.2: No Systematic Bias**
```
Requirement: Errors are random, not biased in one direction
Test: Calculate bias = mean(calculated_tc - theoretical_tc)
Pass Condition: |bias| ≤ 0.05 (nearly zero)
```

**Gate 4.3: Edge Case Handling**
```
Requirement: Accuracy maintained even at extremes
Test Cases:
  - At shoe start: TC must be exactly 0
  - Near reshuffle: Accept ±0.2 error (high variance expected)
  - Very high counts: TC >+8 must be within ±0.5
Pass Condition: All edge cases within acceptable error
```

---

## PHASE 3 EXECUTION TIMELINE

| Week | Task | Data Collected | Milestone |
|------|------|----------------|-----------|
| W1 | Test Suite 1 (I18) | 50k hands | Deviations validated |
| W1-W2 | Test Suite 2 (Multi-deck) | 50k hands | Deck consistency proven |
| W2 | Test Suite 3 (Penetration) | 20k hands | Counting stability confirmed |
| W2-W3 | Test Suite 4 (True Count) | 100 test cases | Math accuracy verified |
| W3 | Analysis & Reporting | All results | Phase 3 completion |

**Total Hands Generated:** ~120,000 hands
**Total Test Cases:** 100+ verification tests
**Timeline:** 2-3 weeks (parallel execution possible)

---

## PHASE 3 GATE EVALUATION FRAMEWORK

### Passing All Gates (H0 Rejected) → NNP 0.85 → Proceed to Phase 4

```
✅ All 5 Phase 2 gates maintained
✅ Test Suite 1: I18 accuracy ≥95%
✅ Test Suite 2: Win rate within ±1.5% across configs
✅ Test Suite 3: True count accuracy ≤0.15 error
✅ Test Suite 4: TC calculation validated ≤0.10 error
→ Phase 4 ready (bet spread testing)
```

### Failing 1-2 Gates (Mixed Results) → NNP 0.50 → Additional Testing

```
⚠️ Most gates pass, 1-2 gates fail
→ Investigate root cause
→ Consider extended Phase 3 (2-3 additional weeks)
→ Focus on failing area with 10x more samples
→ Then proceed to Phase 4 with caveats
```

### Failing 3+ Gates (H0 Accepted) → NNP 0.20 → Redesign Required

```
❌ Multiple gates fail
→ Return to Phase 2 for debugging
→ Fix underlying issues in strategy engine
→ Restart Phase 3 with fixes
→ Cannot proceed to Phase 4 until resolved
```

---

## STATISTICAL VALIDATION (H0M Summary)

### Sample Sizes

- **Test Suite 1:** 50,000 hands (sufficient for 95% CI on accuracy)
- **Test Suite 2:** 50,000 hands (10k per deck count)
- **Test Suite 3:** 20,000 hands (5k per penetration level)
- **Test Suite 4:** 100+ controlled test cases

**Total:** ~120,000 hands + 100 verification tests

### Significance Testing

All gates use:
- **Confidence Level:** 95% (α = 0.05)
- **Sample Size:** n ≥ 5,000 per condition
- **Effect Size:** Minimum 20% improvement (NNP framework)
- **Statistical Test:** t-test, binomial test, or ANOVA as appropriate

### Anti-Hallucination Protocol

Before claiming success on ANY gate:
1. ✅ Run actual simulation (not theoretical prediction)
2. ✅ Collect real data (n ≥ specified sample size)
3. ✅ Calculate p-value and effect size
4. ✅ Document exact metrics (not approximations)
5. ✅ Report failures (don't hide issues)

---

## NEXT STEPS

1. **CU2:** Implement Phase 3 test suites (harness modifications)
2. **CC2:** Validate data collection (format, completeness)
3. **Both:** Execute parallel test suites (reduce timeline)
4. **CC2:** Run H0M analysis on all results
5. **Both:** Review findings and make Phase 4 go/no-go decision

**Expected Completion:** 2-3 weeks
**Expected Outcome:** Phase 4 specification ready OR Phase 2 debugging required

---

**Phase 3 Specification: COMPLETE**
**Status: AWAITING CU2 IMPLEMENTATION**

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
