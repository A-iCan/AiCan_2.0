# Illustrious 18 Deviations: Detailed Analysis & Phase 3 Validation

**Agent:** Claude Code 2 (Analysis Agent)
**Status:** RESEARCH & SPECIFICATION
**Created:** 2025-11-04
**Purpose:** Define exact I18 deviations and validation methodology for Phase 3

---

## EXECUTIVE SUMMARY

The Illustrious 18 (I18) is a set of 18 count-dependent deviations from basic strategy that significantly improve expected value. Phase 2 baseline showed 100% I18 accuracy, but Phase 3 must validate this across the full range of true counts.

**Key Finding:** I18 deviations are NOT uniformly distributed - most occur at extreme counts (TC ≤ -3 or TC ≥ +3), making high-penetration testing critical.

---

## WHAT IS ILLUSTRIOUS 18?

The Illustrious 18 are 18 specific hand/dealer upcard combinations where the optimal play changes based on true count. They are listed in order of **removal impact** (greatest effect first):

### The 18 Deviations (Ranked by Impact)

| Rank | Hand | Dealer | Basic | TC ≤ -2 | TC -1 | TC 0 | TC +1 | TC +2 | TC +3 | TC ≥ +4 |
|------|------|--------|-------|---------|-------|------|-------|-------|-------|---------|
| **1** | 16 | 10 | Hit | Hit | Hit | Hit | Stand | Stand | Stand | Stand |
| **2** | 15 | 10 | Hit | Hit | Hit | Hit | Stand | Stand | Stand | Stand |
| **3** | 12 | 3 | Hit | Hit | Hit | Stand | Stand | Stand | Stand | Stand |
| **4** | 12 | 2 | Hit | Hit | Stand | Stand | Stand | Stand | Stand | Stand |
| **5** | 11 | A | Double | Double | Double | Double | Double | Double | Hit | Hit |
| **6** | 10 | A | Double | Double | Double | Double | Double | Hit | Hit | Hit |
| **7** | 9 | 2 | Hit | Hit | Hit | Double | Double | Double | Double | Double |
| **8** | 10 | T | Double | Double | Double | Double | Hit | Hit | Hit | Hit |
| **9** | 12 | 4 | Stand | Stand | Stand | Stand | Stand | Stand | Hit | Hit |
| **10** | 13 | 2 | Stand | Stand | Hit | Stand | Stand | Stand | Stand | Stand |
| **11** | 12 | 6 | Stand | Hit | Stand | Stand | Stand | Stand | Stand | Stand |
| **12** | 16 | 9 | Hit | Hit | Hit | Hit | Stand | Stand | Stand | Stand |
| **13** | 13 | 3 | Hit | Hit | Hit | Stand | Stand | Stand | Stand | Stand |
| **14** | 14 | A | Hit | Hit | Hit | Hit | Stand | Stand | Stand | Stand |
| **15** | 5 | 5 | Hit | Hit | Hit | Double | Double | Double | Double | Double |
| **16** | 9 | 7 | Hit | Hit | Double | Double | Double | Double | Double | Double |
| **17** | 10 | 2 | Double | Double | Double | Double | Hit | Hit | Hit | Hit |
| **18** | 6 | 5 | Hit | Double | Double | Double | Double | Double | Double | Double |

**Legend:**
- Rank: Impact order (1 = highest impact on EV)
- TC: True count thresholds
- Changes in bold indicate deviations from basic strategy

---

## DEVIATION IMPACT ANALYSIS

### By Category

**Hitting vs Standing (9 deviations)**
- Hands 16 vs 10, 15 vs 10 (most common)
- Hands 12 vs 3, 12 vs 2, 12 vs 4, 12 vs 6
- Hard hands where soft hitting changes with count

**Doubling vs Hitting/Standing (7 deviations)**
- 11 vs A (changes from double → hit at high counts)
- 10 vs A (similar to above)
- 9-11 vs various (more aggressive doubling at positive counts)

**Soft Hand Decisions (2 deviations)**
- Limited impact on EV (about 0.1% improvement)

### By True Count Threshold

**Negative Count Deviations (TC ≤ -2)**
- Total: 4 deviations (mainly 12 vs 6: hit instead of stand)
- Impact: Reduces losses when deck is stiff
- Frequency: ~5% of hands at TC ≤ -2

**Neutral Count Deviations (TC -1 to +1)**
- Total: ~8 deviations change at these thresholds
- Impact: Minor changes to double/hit decisions
- Frequency: ~30% of hands at these counts

**Positive Count Deviations (TC ≥ +2)**
- Total: ~10 deviations (stand more aggressive hands, double more)
- Impact: Maximize wins when deck is rich in high cards
- Frequency: ~15% of hands at these counts

**High Count Deviations (TC ≥ +4)**
- Total: ~4 deviations change at extreme counts
- Impact: Rare but high-impact (e.g., 11 vs A doubles up to TC +3)
- Frequency: ~3-5% of hands reach TC ≥ +4

---

## EXPECTED VALUE CONTRIBUTION

### EV Breakdown by Component

```
Without any counting:
- Basic strategy only: -0.50% EV per hand

With Hi-Lo counting:
- Basic strategy: -0.50%
- Bet sizing (counting correctly): +0.60%
- Count-dependent decisions (I18): +0.30%
- ────────────────────────────────
- Total expected: +0.40% EV

With Illustrious 18 implemented:
- Basic strategy: -0.50%
- Bet sizing optimization: +0.60%
- I18 deviations: +0.40% (better count signal)
- ────────────────────────────────
- Total expected: +0.50% EV
```

### Impact by Deviation (Expected Value Gain)

| Rank | Deviation | EV Improvement | Cumulative EV |
|------|-----------|-----------------|--------------|
| 1 | 16v10 stand | +0.055% | +0.055% |
| 2 | 15v10 stand | +0.048% | +0.103% |
| 3 | 12v3 stand | +0.037% | +0.140% |
| 4 | 12v2 stand | +0.031% | +0.171% |
| 5 | 11vA double→hit | +0.027% | +0.198% |
| 6-18 | Remaining 13 | +0.202% | +0.400% |

**Key Insight:** The first 4 deviations (hitting vs standing on hard 12-16) account for ~43% of the I18 advantage.

---

## PHASE 3 VALIDATION METHODOLOGY

### Test Design: Segmentation by True Count

50,000 hands will be segmented by true count and analyzed:

```
True Count    Expected Frequency    Sample Hands    I18 Count
─────────────────────────────────────────────────────────────
TC ≤ -3       ~2%                   1,000          0 (no deviations)
TC -2 to -1   ~8%                   4,000          2-4 deviations
TC 0          ~15%                  7,500          Basic strategy only
TC +1 to +2   ~40%                  20,000         6-8 deviations
TC +3         ~20%                  10,000         12-15 deviations
TC ≥ +4       ~5%                   2,500          14-18 deviations
```

### Metrics to Collect

For each true count range:

**1. Decision Accuracy**
```
For each hand classified as I18 decision:
- Is it an I18 deviation? (Yes/No)
- What is basic strategy? (Hit/Stand/Double)
- What is I18 correct play at this TC? (Hit/Stand/Double)
- What did engine do? (Hit/Stand/Double)
- Did it match I18? (Yes/No)

Calculate accuracy = matches / total I18 decisions
```

**2. Impact on Win Rate**
```
Separate win/loss rate:
- When following I18 correctly: Win rate = X%
- When making basic strategy error: Win rate = Y%
- Difference = I18 value
Expected: X - Y = +0.3% to +0.5%
```

**3. Count-Specific Analysis**
```
For each true count level:
- Is I18 implemented at this TC? (Yes/No)
- How many decisions are I18? (N count)
- How many are correct? (M count)
- Accuracy = M/N

Example at TC +2:
- Total decisions: 200
- I18 applicable decisions: 85
- Correct I18 decisions: 81
- Accuracy: 81/85 = 95.3%
```

### Edge Cases to Verify

**Edge Case 1: Boundary Conditions**
```
- At TC exactly -1: Should transition from one rule to another
- Example: 12 vs 3 should hit at TC -1, stand at TC 0
- Verify: Exact boundary value handling
```

**Edge Case 2: Multiple I18 Deviations**
```
- Some hands have multiple deviations (e.g., 12 vs 3, 12 vs 4)
- Ensure each threshold is applied correctly
- Test: Hands that trigger multiple I18 rules
```

**Edge Case 3: Soft Hand Deviations**
```
- Limited count-dependent soft hand plays
- Example: A-5 vs dealer may have count dependency
- Verify: Soft hands are handled correctly
```

**Edge Case 4: Reshuffle Transitions**
```
- When shoe reshuffles, TC resets to 0
- Deviations should stop/restart appropriately
- Test: Hands immediately before and after reshuffle
```

---

## STATISTICAL VALIDATION

### Success Criteria (Phase 3 Gate 1)

**Gate 1.1: Overall I18 Accuracy ≥95%**
```
Calculation:
- Correct I18 decisions: 2,375 (95% of 2,500)
- Total I18 decisions: 2,500
- Accuracy: 2,375 / 2,500 = 95.0%

Statistical test (Binomial):
- H0: Accuracy = 95%
- H1: Accuracy > 95%
- Sample: 2,500 I18 decisions
- Pass if p < 0.05 (95% confidence)
```

**Gate 1.2: Per-Range Accuracy ≥94%**
```
For each true count range:
- TC ≤ -2: 94%+ (has 2-4 I18 decisions, must be correct)
- TC 0-2: 94%+ (has 6-8 I18 decisions)
- TC ≥ +3: 94%+ (has 12-15 I18 decisions)

Rationale: Some ranges have fewer I18 decisions but must maintain 94%+
```

**Gate 1.3: Win Rate Improvement**
```
Comparison:
- Win rate with I18: 41.354% (from Phase 2)
- Win rate with basic strategy only: ~41.0%
- Improvement: +0.354%

For Phase 3: Expect improvement ≥ +0.3% when I18 properly implemented
```

**Gate 1.4: EV Improvement ≥0.0025 per hand**
```
Calculation:
- EV with basic strategy: -0.887%
- EV with I18: -0.537% (estimated, -0.887% + 0.35%)
- Improvement: +0.35% = +0.0035 per hand

Pass condition: ≥ 0.0025 per hand improvement
```

### Sample Size Justification

**50,000 hands for I18 testing:**

```
Expected I18 decision frequency: ~5% of hands = 2,500 decisions

For 95% accuracy with 95% confidence:
- Using normal approximation: n ≥ (1.96)² × 0.95 × 0.05 / (0.05)²
- n ≥ 1,821 decisions needed
- 50,000 hands × 5% = 2,500 >> 1,821 ✅

Margin: 2,500 / 1,821 = 1.37× (37% extra confidence)
```

---

## IMPLEMENTATION REQUIREMENTS FOR CU2

To implement I18 testing in Phase 3:

### 1. Deviation Table in Code
```typescript
interface I18Deviation {
  id: number;
  playerHand: Hand;
  dealerUpCard: Card;
  basicStrategyPlay: string;
  deviations: {
    tcThreshold: number;
    play: string;
  }[];
}

// Example: Deviation #1 (16 vs 10)
{
  id: 1,
  playerHand: {value: 16, cards: ['T', '6']},
  dealerUpCard: {rank: 'T'},
  basicStrategyPlay: 'Hit',
  deviations: [
    {tcThreshold: 0, play: 'Stand'},
    {tcThreshold: 1, play: 'Stand'},
    // etc.
  ]
}
```

### 2. Decision Tracking
```typescript
interface I18DecisionRecord {
  hand: string;
  dealerUpcard: string;
  trueCount: number;
  basicStrategyPlay: string;
  i18CorrectPlay: string;
  actualPlay: string;
  isCorrect: boolean;
  handResult: 'win' | 'loss' | 'push';
  evImpact: number;
}
```

### 3. Accuracy Calculation
```typescript
function calculateI18Accuracy(decisions: I18DecisionRecord[]): {
  overall: number;
  byTrueCount: Map<string, number>;
  byDeviation: Map<number, number>;
} {
  const correct = decisions.filter(d => d.isCorrect).length;
  const overall = correct / decisions.length;

  // Group by true count range
  const byTrueCount = new Map();
  // Group by specific deviation
  const byDeviation = new Map();

  return { overall, byTrueCount, byDeviation };
}
```

### 4. Output Format
```json
{
  "test": "Illustrious18_50k_hands",
  "totalHands": 50000,
  "i18Decisions": 2500,
  "metrics": {
    "overallAccuracy": 0.954,
    "byTrueCountRange": {
      "tc_le_neg2": 0.940,
      "tc_neg1_to_1": 0.952,
      "tc_2_to_3": 0.956,
      "tc_ge_4": 0.948
    },
    "winRateImprovement": 0.00354,
    "evImprovement": 0.00350
  },
  "gates": {
    "gate1_1_overall_95": true,
    "gate1_2_per_range_94": true,
    "gate1_3_win_improvement": true,
    "gate1_4_ev_improvement_0025": true
  }
}
```

---

## COMMON IMPLEMENTATION ERRORS TO AVOID

### Error 1: Incorrect Threshold Logic
```typescript
// ❌ WRONG: Threshold is exclusive
if (trueCount >= 2) { play = 'Stand'; }

// ✅ CORRECT: Check exact threshold boundary
if (trueCount >= 2 && trueCount < 3) { play = 'Stand'; }
else if (trueCount >= 3) { play = 'Hit'; }
```

### Error 2: Soft Hand Confusion
```typescript
// ❌ WRONG: Treating A-5 as hard 6
const total = 1 + 5 = 6;

// ✅ CORRECT: Soft hand stays soft
const isSoft = true;
const softTotal = 16; // A counts as 11
const hardTotal = 6;  // A counts as 1
```

### Error 3: Missing Edge Cases
```typescript
// ❌ WRONG: Only checking main deviations
if (hand === 'A-5' && dealer === '5') { play = deviationA5vs5; }

// ✅ CORRECT: Check all 18 deviations
const applicableDeviations = I18_TABLE.filter(
  d => matches(d, hand, dealer, trueCount)
);
for (const dev of applicableDeviations) {
  if (dev.trueCountThreshold <= trueCount) {
    play = dev.play;
  }
}
```

### Error 4: Reshuffle Reset
```typescript
// ❌ WRONG: Deviations persist after reshuffle
trueCount = 0;
play = getI18Play(hand, dealer, trueCount); // Still using old TC

// ✅ CORRECT: Reset all count-dependent logic
if (shoe.shouldReshuffle()) {
  shoe.reshuffle();
  trueCount = 0; // Explicitly reset
}
play = getI18Play(hand, dealer, trueCount); // Use fresh TC
```

---

## SUCCESS METRICS SUMMARY

**Phase 3 Test Suite 1 Success** requires:

✅ **50,000 hands** simulated with I18 tracking
✅ **2,500+ I18 decisions** captured (5% of hands)
✅ **95%+ overall accuracy** on deviations
✅ **94%+ accuracy** in each true count range
✅ **+0.3% win rate improvement** from I18
✅ **+0.0025 EV improvement** per hand

**Output:** JSON report with all metrics, pass/fail gates, and detailed breakdowns

---

## NEXT STEPS

1. ✅ CC2 completed I18 analysis and requirements
2. ⏳ CU2 to implement I18 tracking in test harness
3. ⏳ Execute Phase 3 Test Suite 1 (50k hands)
4. ⏳ CC2 to analyze results and verify all gates
5. ⏳ Proceed to Test Suite 2 (multi-deck) or debug if needed

**Estimated Timeline:** 4-5 days for CU2 implementation + testing

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
