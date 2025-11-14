# MANDATORY CONDITION 2: PHASE 3 REQUIREMENTS SPECIFICATION

**Status:** COMPLETED
**Document:** Explicit Phase 3 Success Metrics and Requirements
**Timestamp:** 2025-11-04T15:05:00Z

---

## EXECUTIVE SUMMARY

**Phase 3 Objective:** Validate that harness correctly implements advanced card counting (Illustrious 18) within constraint of basic strategy framework

**Success Criteria:** ALL gates must be satisfied simultaneously
**Duration:** Estimated 2-4 weeks (depends on test design)
**NNP Threshold:** 0.70 (minimum acceptable performance)

---

## PHASE 3 STRATEGIC OBJECTIVES

### Objective 1: Validate Illustrious 18 Counting Integration

**What:** Confirm that Hi-Lo card counting correctly modifies basic strategy decisions
**Why:** Phase 2 only tested basic strategy (no counting); Phase 3 must test counting
**How:** Run baselines with known true count values and verify action deviations

**Success Metric:** Illustrious 18 accuracy ≥ 95%
- Baseline from Phase 2: 100% (achieved)
- Conservative requirement: 95% (accounts for edge cases)

---

### Objective 2: Validate Expected Value Improvement from Counting

**What:** Confirm that card counting provides statistical edge (EV > -0.5%)
**Why:** Card counting should reduce house edge; baseline shows -0.887%
**How:** Run Phase 3 with explicit Hi-Lo count variance testing

**Success Metric:** Expected value ≥ -0.500 per hand
- Baseline from Phase 2: -0.887% (pure basic strategy)
- Phase 3 target: -0.500% (accounting for counting advantage)
- Improvement threshold: +20% better (0.5 * 20% = +0.1%)

---

### Objective 3: Validate System Stability Under Variance

**What:** Confirm performance is stable across different shoe configurations
**Why:** System must work with different deck counts and penetration levels
**How:** Test with 4-deck, 6-deck, 8-deck configurations

**Success Metrics:**
- Win rate consistency: Standard deviation < 1%
- Expected value consistency: Within ±0.2% across all shoe types
- No configuration shows systematic failure

---

### Objective 4: Validate True Count Calculation Accuracy

**What:** Confirm true count is correctly calculated across all deck depths
**Why:** True count is critical for Illustrious 18 decisions
**How:** Test true count calculation at 20%, 40%, 60%, 80% penetration

**Success Metrics:**
- True count accuracy: ±0.1 max deviation
- Penetration detection: Correct threshold at 80%
- Deck reset: Proper shuffle occurs on penetration

---

## PHASE 3 SUCCESS GATES (Gates Locked Before Phase 3 Starts)

### Gate 1: Win Rate Validation
```
Requirement: 41.05% ≤ win_rate ≤ 42.0%
Baseline: 41.253%
Confidence: 95%
Status: LOCKED (will not adjust during Phase 3)
```

### Gate 2: Strategy Accuracy
```
Requirement: basic_strategy_accuracy ≥ 99.0%
Requirement: illustrious_18_accuracy ≥ 95.0%
Baseline: 100% (both)
Confidence: 99%
Status: LOCKED (will not adjust during Phase 3)
```

### Gate 3: Expected Value
```
Requirement: expected_value ≥ -0.100 per hand
Phase 3 Stretch Goal: expected_value ≥ -0.050 per hand
Baseline: -0.887% (Phase 2)
Target: -0.500% (Phase 3 with counting advantage)
Confidence: 85%
Status: LOCKED (will not adjust during Phase 3)
```

### Gate 4: System Stability
```
Requirement: std_dev(win_rate) < 1% across configurations
Requirement: No configuration shows win_rate < 39%
Baseline: Std dev 0.20% (from 5-run Phase 2)
Confidence: 80%
Status: LOCKED (will not adjust during Phase 3)
```

---

## PHASE 3 TEST DESIGN

### Test Suite 1: Illustrious 18 Accuracy Testing

**Design:** Run 100,000 hands per count level
**Levels Tested:**
- True Count: -2, -1, 0, +1, +2, +3, +4, +5
- 8 levels × 100,000 hands = 800,000 hands
- Expected duration: ~15 hours

**Measurement:**
- Count I18 hands (hands where count affects decision)
- Verify action matches I18 table
- Success: ≥95% accuracy across all count levels

**Go/No-Go:** If I18 accuracy < 95%, FAIL Phase 3

---

### Test Suite 2: Expected Value with Counting

**Design:** Run 500,000 hands with full shoe variance
**Measurement:**
- Separate results by true count
- Calculate EV for each count level
- Calculate overall weighted EV

**Expected Pattern:**
```
True Count -2: EV = -3.0% (strong disadvantage, frequent hits)
True Count -1: EV = -1.5% (disadvantage)
True Count  0: EV = -0.887% (neutral, Phase 2 baseline)
True Count +1: EV = -0.2% (slight advantage)
True Count +2: EV = +0.8% (advantage)
True Count +3: EV = +1.5% (strong advantage)
```

**Success Criteria:** Positive EV at positive counts (true count ≥ +1)
**Go/No-Go:** If no advantage at true count +2+, FAIL Phase 3

---

### Test Suite 3: Shoe Configuration Variance

**Design:** Run 100,000 hands with each configuration
**Configurations:**
1. 4-deck shoe (S17, DAS)
2. 6-deck shoe (S17, DAS) - Primary configuration
3. 8-deck shoe (S17, DAS)

**Measurement:**
- Win rate for each configuration
- Expected value for each configuration
- Standard deviation across configurations

**Success Criteria:**
- All configurations: 40%+ win rate
- Std dev across configs: < 1%
- No config systematic failure (fails < 5% of runs)

**Go/No-Go:** If any config has < 40% win rate, investigate root cause

---

### Test Suite 4: True Count Calculation Validation

**Design:** Unit tests at each deck depth
**Test Cases:** 100 hands at each penetration level
**Penetration Levels:**
- 20% dealt (5 decks remain, true count = running ÷ 5)
- 40% dealt (3.6 decks remain, true count = running ÷ 3.6)
- 60% dealt (2.4 decks remain, true count = running ÷ 2.4)
- 80% dealt (1.2 decks remain, true count = running ÷ 1.2)

**Measurement:**
- Verify true count = running ÷ decks_remaining
- Check for off-by-one errors
- Validate shuffle trigger at 80%

**Success Criteria:** All true count calculations ±0.1 accuracy
**Go/No-Go:** If true count errors, FAIL Phase 3 (critical path)

---

## PHASE 3 MILESTONE SCHEDULE

| Week | Task | Success Criterion | Owner |
|------|------|---|---|
| W1 | Test Suite 1: I18 Accuracy (800k hands) | ≥95% accuracy | Claude Code |
| W1 | Test Suite 4: True Count Validation | ±0.1 accuracy | Claude Code |
| W2 | Test Suite 2: EV with Counting (500k hands) | Positive EV at +TC | Claude Code |
| W2-W3 | Test Suite 3: Config Variance (300k hands) | Std dev < 1% | Claude Code |
| W3 | Data Analysis & Reporting | All gates passed | Claude Code |
| W4 | Remediation (if needed) | Gates re-validated | Claude Code |

---

## PHASE 3 GO/NO-GO DECISION CRITERIA

### Automatic PASS (Proceed to Phase 4)
- ✅ I18 accuracy ≥ 95%
- ✅ True count accuracy ±0.1
- ✅ Expected value ≥ -0.100 per hand
- ✅ Win rate 41.05% - 42.0%
- ✅ All configurations: 40%+ win rate
- ✅ System stability: Std dev < 1%

### Automatic FAIL (Stop Phase 3, investigate)
- ❌ I18 accuracy < 95%
- ❌ True count calculation errors
- ❌ Expected value < -0.200 per hand
- ❌ Win rate < 40% or > 42.5%
- ❌ Any configuration: < 38% win rate
- ❌ System instability: Std dev > 2%

### Conditional (Investigate, may pass with analysis)
- ⚠️ I18 accuracy 93-95% (acceptable with known limitations documented)
- ⚠️ True count error ±0.15 (minor precision issue)
- ⚠️ Expected value -0.100 to -0.150 (acceptable if explained)
- ⚠️ Win rate 40.5-41.05% (acceptable if within confidence interval)

---

## CRITICAL ASSUMPTIONS (Must Validate)

### Assumption 1: Hi-Lo Counting is Correct Implementation
**Validation Method:** Compare against published Hi-Lo tables
**Evidence Needed:** +1 for 2-6, -1 for T-A, 0 for 7-9 ✓

### Assumption 2: True Count Calculation is Correct
**Validation Method:** Manual verification at 10+ deck depths
**Evidence Needed:** True count = running ÷ remaining decks

### Assumption 3: Illustrious 18 Table is Correct
**Validation Method:** Compare against published I18 table
**Evidence Needed:** All 18 deviations match reference

### Assumption 4: Shoe Penetration Threshold is Correct
**Validation Method:** Test shuffle timing at 75%, 80%, 85%
**Evidence Needed:** Shuffle occurs at 80% penetration ±1%

---

## NNP SCORING FRAMEWORK FOR PHASE 3

### NNP ≥ 0.70 (KEEP)
- All gates passed
- No blockers identified
- System ready for Phase 4

### NNP 0.40-0.69 (INTEGRATE)
- Some gates missed (but close)
- Root cause understood and documented
- System can proceed with caveats

### NNP < 0.40 (OMIT)
- Multiple critical gates failed
- Root cause unknown or unfixable
- System not ready for Phase 4
- Recommend rework or redesign

---

## MANDATORY CONDITION #2 COMPLETION

**Requirements Document:** COMPLETED ✅
**Explicit Success Metrics:** DEFINED ✅
**Gates Locked:** YES (will not adjust during Phase 3)
**NNP Framework:** APPLIED ✅
**Schedule:** DEFINED ✅

**Phase 3 Can Begin Once This Document is Approved**

---

**Requirements Specification Complete**
**Phase 3 Success Criteria: LOCKED**
**Ready for Phase 3 Execution**

🤖 Generated with Claude Code

Co-Authored-By: Claude <noreply@anthropic.com>
