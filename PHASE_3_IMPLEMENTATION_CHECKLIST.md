# Phase 3 Implementation Checklist

**Purpose:** Quick reference for validating Phase 3 test harness implementation
**For:** Cursor User (CU2) implementing test harnesses
**Created By:** Claude Code 2 (Analysis Agent)
**Timestamp:** 2025-11-04T12:45:00Z
**SOP Version:** v23.0

---

## TEST SUITE 1: ILLUSTRIOUS 18 DEVIATIONS (50,000 hands)

### Implementation Checklist

- [ ] **Configuration**
  - [ ] 6-deck shoe (standard config from Phase 2)
  - [ ] Dealer hits soft 17 rule enabled
  - [ ] Double after split enabled
  - [ ] 75% penetration (reshuffle at 25% remaining)

- [ ] **Data Collection**
  - [ ] Track true count for EVERY hand
  - [ ] Identify which hands are I18 deviations (18 specific combos)
  - [ ] Record basic strategy play vs actual play
  - [ ] Record hand outcome (win/loss/push)
  - [ ] Store hand, dealer upcard, true count, decision, outcome

- [ ] **Accuracy Metrics**
  - [ ] Count total I18 decisions across all 50k hands
  - [ ] Expected: ~2,500 I18 decisions (5% of hands)
  - [ ] Count correct decisions
  - [ ] Calculate overall accuracy = correct / total
  - [ ] Target: ≥95% accuracy

- [ ] **True Count Range Breakdown**
  - [ ] Segment into 5 ranges: TC≤-3, -2to-1, 0to+1, +2to+3, ≥+4
  - [ ] Calculate accuracy PER RANGE
  - [ ] All ranges must meet ≥94% threshold
  - [ ] Document which ranges have lowest accuracy (flag issues)

- [ ] **Output JSON Format**
  ```json
  {
    "test": "Illustrious18_50k_hands",
    "totalHands": 50000,
    "i18Decisions": 2500,
    "metrics": {
      "overallAccuracy": 0.954,
      "byTrueCountRange": {
        "tc_le_neg3": 0.950,
        "tc_neg2_to_neg1": 0.952,
        "tc_0_to_pos1": 0.956,
        "tc_pos2_to_pos3": 0.958,
        "tc_ge_pos4": 0.948
      },
      "winRateImprovement": 0.00354,
      "evImprovement": 0.00350
    },
    "gates": {
      "gate1_1_overall_95": true,
      "gate1_2_per_range_94": true,
      "gate1_3_win_improvement": true,
      "gate1_4_ev_improvement_0025": true
    },
    "timestamp": "2025-11-04T...",
    "executionTimeSeconds": 145
  }
  ```

### Gate Validation

**Gate 1.1: Overall I18 Accuracy ≥95%**
- [ ] Overall accuracy ≥ 0.95 (95%)
- [ ] Exact count provided (not rounded)
- [ ] Sample size sufficient: n=2,500 decisions >> 1,821 minimum

**Gate 1.2: Per-Range Accuracy ≥94%**
- [ ] TC≤-3 accuracy ≥ 0.94
- [ ] TC -2to-1 accuracy ≥ 0.94
- [ ] TC 0to+1 accuracy ≥ 0.94
- [ ] TC +2to+3 accuracy ≥ 0.94
- [ ] TC ≥+4 accuracy ≥ 0.94
- [ ] ALL ranges must pass (no exceptions)

**Gate 1.3: Win Rate Improvement ≥+0.3%**
- [ ] Win rate with I18 implementation
- [ ] Win rate with basic strategy only (calculate separately or from baseline)
- [ ] Difference ≥ +0.003 (0.3%)

**Gate 1.4: EV Improvement ≥+0.0025 per hand**
- [ ] EV calculation includes I18 deviations
- [ ] EV improvement >= +0.0025
- [ ] Evidence: (total profit from I18 hands) / 50000

---

## TEST SUITE 2: MULTI-DECK CONFIGURATION (50,000 hands total)

### Implementation Checklist

- [ ] **Configuration**
  - [ ] 5 separate simulations: 1-deck, 2-deck, 4-deck, 6-deck, 8-deck
  - [ ] 10,000 hands per simulation (5 × 10,000 = 50,000)
  - [ ] All use same basic strategy and I18 deviations
  - [ ] All use 75% penetration threshold
  - [ ] All use Hi-Lo counting system

- [ ] **Data Collection**
  - [ ] Win rate per deck configuration
  - [ ] Average hand value per configuration
  - [ ] Standard deviation of outcomes
  - [ ] EV per hand for each configuration

- [ ] **Analysis**
  - [ ] Baseline: 6-deck win rate = 41.354% (from Phase 2)
  - [ ] Expected ranges:
    - [ ] 1-deck: ~41.0% to 41.5% (better for player)
    - [ ] 2-deck: ~41.2% to 41.4%
    - [ ] 4-deck: ~41.3% to 41.4%
    - [ ] 6-deck: 41.354% (baseline, must match)
    - [ ] 8-deck: ~41.0% to 41.2% (slightly worse)

- [ ] **Output Format**
  ```json
  {
    "test": "MultiDeck_50k_hands",
    "totalHands": 50000,
    "configurations": [
      {
        "deckCount": 1,
        "handsSimulated": 10000,
        "winRate": 0.41234,
        "evPerHand": -0.0887,
        "withinBaseline": true
      },
      {
        "deckCount": 6,
        "handsSimulated": 10000,
        "winRate": 0.41354,
        "evPerHand": -0.0887,
        "withinBaseline": true
      }
    ],
    "gates": {
      "gate2_1_all_configs_within_1_5_percent": true
    }
  }
  ```

### Gate Validation

**Gate 2.1: All configs within ±1.5% of baseline (41.354%)**
- [ ] 1-deck: within [39.85%, 42.85%]
- [ ] 2-deck: within [39.85%, 42.85%]
- [ ] 4-deck: within [39.85%, 42.85%]
- [ ] 6-deck: EXACT baseline = 41.354%
- [ ] 8-deck: within [39.85%, 42.85%]

---

## TEST SUITE 3: DECK PENETRATION (20,000 hands total)

### Implementation Checklist

- [ ] **Configuration**
  - [ ] 4 separate simulations: 50%, 65%, 75%, 85% penetration
  - [ ] 5,000 hands per penetration level (4 × 5,000 = 20,000)
  - [ ] 6-deck shoe for all
  - [ ] Reshuffle triggers at penetration threshold

- [ ] **Data Collection**
  - [ ] True count accuracy at each penetration level
  - [ ] Win rate per penetration level
  - [ ] Counting system accuracy (mean absolute TC error)

- [ ] **Analysis**
  - [ ] Calculate MAE (mean absolute error) between computed TC and theoretical TC
  - [ ] For each penetration level: MAE should be ≤0.15 (±0.15 on true count)
  - [ ] At extreme high counts (>+8): allow ±0.2 tolerance
  - [ ] Win rate should remain consistent across penetrations

- [ ] **Output Format**
  ```json
  {
    "test": "Penetration_20k_hands",
    "totalHands": 20000,
    "penetrationLevels": [
      {
        "penetration": 50,
        "handsSimulated": 5000,
        "truCountMeanAbsError": 0.087,
        "withinTolerance": true,
        "winRate": 0.41354
      },
      {
        "penetration": 75,
        "handsSimulated": 5000,
        "truCountMeanAbsError": 0.092,
        "withinTolerance": true,
        "winRate": 0.41354
      }
    ],
    "gates": {
      "gate3_1_all_penetrations_accurate": true
    }
  }
  ```

### Gate Validation

**Gate 3.1: True Count accuracy ≤0.15 MAE for all penetrations**
- [ ] 50% penetration: MAE ≤ 0.15
- [ ] 65% penetration: MAE ≤ 0.15
- [ ] 75% penetration: MAE ≤ 0.15
- [ ] 85% penetration: MAE ≤ 0.15
- [ ] High counts (≥+8): allow up to ±0.2 (document any over 0.15)

---

## TEST SUITE 4: TRUE COUNT VALIDATION (100+ test cases)

### Implementation Checklist

- [ ] **Unit Tests**
  - [ ] Test TC calculation at shoe start (must = 0.000)
  - [ ] Test TC after drawing 6 low cards: should = +6
  - [ ] Test TC after drawing 6 high cards: should = -6
  - [ ] Test TC with mixed draws: +2 low, -1 high = +1
  - [ ] Test TC near reshuffle point (edge cases)

- [ ] **Integration Tests**
  - [ ] TC accuracy across full shoe simulation
  - [ ] TC resets correctly after reshuffle
  - [ ] TC handles first card (must be 0 before any cards drawn)
  - [ ] TC matches manual calculation for spot checks

- [ ] **Edge Cases**
  - [ ] Empty shoe (should trigger reshuffle)
  - [ ] Exactly at reshuffle threshold
  - [ ] Single deck remaining (very high counts possible)
  - [ ] Very negative counts (TC ≤ -8)
  - [ ] Very positive counts (TC ≥ +10)

- [ ] **Accuracy Metric**
  - [ ] Compare computed TC to theoretical TC for ≥100 hands
  - [ ] Mean absolute error (MAE) should be ≤ 0.10
  - [ ] No error should exceed ±0.5 on standard hands

- [ ] **Output Format**
  ```json
  {
    "test": "TrueCountValidation_100plus",
    "totalTestCases": 100,
    "accuracy": {
      "meanAbsoluteError": 0.089,
      "maxError": 0.12,
      "passedCases": 100,
      "failedCases": 0,
      "accuracy": 1.0
    },
    "gates": {
      "gate4_1_tc_accuracy_99_plus": true
    }
  }
  ```

### Gate Validation

**Gate 4.1: True Count Accuracy ≥99%**
- [ ] Mean absolute error ≤ 0.10
- [ ] Passed cases ≥ 99 out of 100 test cases
- [ ] No single error > ±0.5 (except documented edge cases)
- [ ] Reshuffle TC reset verified (TC=0 after shuffle)

---

## PHASE 3 OVERALL GATES (CONSOLIDATED)

### Gate Summary

| Gate ID | Test Suite | Metric | Target | Status |
|---------|-----------|--------|--------|--------|
| 1.1 | Suite 1 | Overall I18 accuracy | ≥95% | [ ] |
| 1.2 | Suite 1 | Per-range I18 accuracy | ≥94% all ranges | [ ] |
| 1.3 | Suite 1 | Win rate improvement | ≥+0.3% | [ ] |
| 1.4 | Suite 1 | EV improvement per hand | ≥+0.0025 | [ ] |
| 2.1 | Suite 2 | Multi-deck consistency | ±1.5% of baseline | [ ] |
| 3.1 | Suite 3 | Penetration accuracy | MAE ≤0.15 | [ ] |
| 4.1 | Suite 4 | True count accuracy | ≥99% | [ ] |

### Phase 3 Decision Criteria

**GO (All gates pass):**
- [ ] Gates 1.1, 1.2, 1.3, 1.4 all PASS
- [ ] Gate 2.1 PASSES (multi-deck consistency)
- [ ] Gate 3.1 PASSES (penetration accuracy)
- [ ] Gate 4.1 PASSES (true count validation)
- **Action:** Proceed to Phase 4 (bet spread optimization)
- **NNP Score:** 0.85-0.90

**NO-GO (Any gate fails):**
- [ ] Root cause analysis required
- [ ] Debug implementation
- [ ] Re-test before proceeding
- **Action:** Remain in Phase 3 until gates pass
- **NNP Score:** 0.20-0.40

---

## CRITICAL IMPLEMENTATION NOTES

### 1. DO NOT Adjust Gates
The 5 gates from Phase 2 are **LOCKED**:
- Win Rate: 41.05% (phase 2 result: 41.354%)
- BS Accuracy: 99.0% (phase 2 result: 100%)
- I18 Accuracy: 95.0% (phase 2 result: 100%)
- EV per Hand: ≥-0.100 (phase 2 result: -0.0887)
- NNP Score: 0.70 (phase 2 result: 1.0)

If Phase 3 shows different results, investigate WHY rather than changing the gates.

### 2. Use Phase 2 Baseline as Reference
All Phase 3 tests use the **same rules, configuration, and strategy** as Phase 2:
- 6-deck shoe (standard)
- Dealer hits soft 17
- Double after split enabled
- Hi-Lo counting system
- Basic strategy + Illustrious 18

### 3. Statistical Validation
Every accuracy metric must include:
- Sample size (n)
- Count of successes
- Percentage (successes / n)
- Confidence interval if possible

Example: "127/130 correct decisions = 97.7% accuracy (n=130)"

### 4. Data Format Consistency
Use the JSON output formats specified in each test suite section. CC2 will validate data format upon delivery.

### 5. Execution Timeline
- **Suite 1 (I18):** ~150-200 seconds (50k hands)
- **Suite 2 (Multi-Deck):** ~120-150 seconds (50k hands × 5 configs)
- **Suite 3 (Penetration):** ~80-100 seconds (20k hands × 4 penetrations)
- **Suite 4 (True Count):** ~30-50 seconds (100+ test cases)
- **Total:** ~360-500 seconds (~6-8 minutes for all suites)

---

## VALIDATION PROCESS

### Step 1: Run Tests
Execute all 4 test suites in order (or in parallel on multi-core).

### Step 2: Collect Output
Gather JSON output from each test suite.

### Step 3: Post to Team Bus
Post results to GitHub Issue #216 with:
- All 4 test results JSON
- Timestamp of execution
- Execution time per suite
- Any errors or warnings

### Step 4: CC2 Validation
Claude Code 2 will:
- [ ] Validate data format
- [ ] Check statistical calculations
- [ ] Evaluate gates
- [ ] Calculate NNP score
- [ ] Post analysis to Team Bus

---

## REFERENCE FILES

**Specification Documents:**
- `/Users/nguythe/DevAge/blackjack-multiplayer-ais/PHASE_3_COMPREHENSIVE_SPECIFICATION.md` (290 lines)
- `/Users/nguythe/DevAge/blackjack-multiplayer-ais/ILLUSTRIOUS_18_ANALYSIS.md` (380 lines)

**Phase 2 Baseline:**
- `/Users/nguythe/DevAge/blackjack-multiplayer-ais/h0m-baseline-metrics.json` (baseline data)

**Contact:**
- Claude Code 2 (Analysis Agent) - Questions on specification
- Team Bus (GitHub Issue #216) - Coordination and status updates

---

**Created by:** Claude Code 2 (Analysis Agent)
**Timestamp:** 2025-11-04T12:45:00Z
**SOP v23.0 Compliant**
