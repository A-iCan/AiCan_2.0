# PHASE 4 PRELIMINARY SPECIFICATION: Bet Spread Optimization

**Agent:** Claude Code 2 (Analysis Agent)
**Status:** PRELIMINARY (Ready upon Phase 3 completion)
**Created:** 2025-11-04T12:50:00Z
**Based On:** Phase 2 baseline + Phase 3 specifications
**SOP Version:** v23.0 (Operative)

---

## EXECUTIVE SUMMARY

Phase 4 transitions from **validating strategy accuracy** (Phases 2-3) to **optimizing profit through bet spreading and game selection**.

**Objective:** Identify the optimal balance between:
- Bet spread ratio (1:6 to 1:100)
- Game selection (2-deck to 8-deck shoes)
- Risk management (bankroll sizing, risk of ruin)
- Profitability (expected return per hand)

**Expected Outcome:** Ranked betting strategies with profit/risk profiles for Phase 5+ deployment

---

## PHASE 4 DECISION GATE (From Phase 3)

**Prerequisite:** Phase 3 must PASS all 7 gates
- All gates must pass ≥94-95% thresholds
- No gate adjustments allowed
- If Phase 3 fails → Debug and re-test (do not proceed to Phase 4)

**If Phase 3 Passes:** Proceed immediately to Phase 4

---

## TEST SUITE 1: BET SPREAD PROFITABILITY (1M hands)

### Objective
Compare profitability across 6 bet spread configurations to identify optimal spread ratio.

### Configurations

**Config A: Flat Betting (1:1 ratio) - Baseline**
```
Every hand: $10 bet
Total hands: 100,000
Expected profit: -$887 (house edge without counting advantage)
Purpose: Baseline for comparison (no advantage from counting)
```

**Config B: Conservative Spread (1:6)**
```
TC ≤ -1:  $10
TC  0:    $10
TC +1:    $20
TC +2:    $30
TC +3:    $40
TC ≥ +4:  $60
Expected profit per 100k hands: ~$400-600
Risk profile: Low variance, slow growth
```

**Config C: Moderate Spread (1:12)**
```
TC ≤ -1:  $10
TC  0:    $10
TC +1:    $20
TC +2:    $40
TC +3:    $60
TC ≥ +4:  $120
Expected profit per 100k hands: ~$1,000-1,400
Risk profile: Medium variance, steady growth
```

**Config D: Balanced Spread (1:25)**
```
TC ≤ -1:  $10
TC  0:    $10
TC +1:    $40
TC +2:    $80
TC +3:    $150
TC ≥ +4:  $250
Expected profit per 100k hands: ~$2,500-3,500
Risk profile: Medium-high variance, strong growth
```

**Config E: Aggressive Spread (1:50)**
```
TC ≤ -1:  $10
TC  0:    $10
TC +1:    $80
TC +2:    $200
TC +3:    $350
TC ≥ +4:  $500
Expected profit per 100k hands: ~$5,000-7,000
Risk profile: High variance, rapid growth
```

**Config F: Very Aggressive (1:100)**
```
TC ≤ -1:  $10
TC  0:    $10
TC +1:    $150
TC +2:    $400
TC +3:    $700
TC ≥ +4:  $1,000
Expected profit per 100k hands: ~$10,000-15,000
Risk profile: Very high variance, detection risk increases
```

### Metrics to Collect

For each configuration (across 100,000+ hands):

1. **Total Profit/Loss**
   - Sum of all hand outcomes
   - Reported as profit per 100,000 hands

2. **Win Rate**
   - Hands won / total hands
   - Should remain ~41% across all configurations (counting edge doesn't change win%)

3. **Standard Deviation**
   - Volatility measure
   - Increases with spread size
   - Used for risk of ruin calculation

4. **Average Bet Size**
   - Total wagered / total hands
   - Config A: $10.00
   - Config B: ~$18-22
   - Config F: ~$60-80

5. **Confidence Interval (95%)**
   - Mean profit ± 1.96 × SE
   - Shows profit range with 95% confidence

### Output Format (Each Config)

```json
{
  "config_id": "Config_D_1:25_spread",
  "hands_simulated": 100000,
  "spread_ratio": "1:25",
  "metrics": {
    "total_profit_dollars": 3247,
    "profit_per_100k_hands": 3247,
    "win_rate": 0.41354,
    "average_bet_size": 58.50,
    "standard_deviation": 2847.30,
    "confidence_interval_95": [2891, 3603],
    "coefficient_of_variation": 0.877
  },
  "gates": {
    "profit_scales_with_spread": true,
    "win_rate_consistent": true,
    "variance_acceptable": true
  }
}
```

### Gate 1.1: Spread Profitability Scaling

- [ ] Flat (A): Profit ≈ -$887 (baseline)
- [ ] Conservative (B): Profit ≈ +$400-600
- [ ] Moderate (C): Profit ≈ +$1,000-1,400
- [ ] Balanced (D): Profit ≈ +$2,500-3,500 ← RECOMMENDED
- [ ] Aggressive (E): Profit ≈ +$5,000-7,000
- [ ] Very Aggressive (F): Profit ≈ +$10,000-15,000

**Pass Condition:** Profit scaling matches expected multipliers
- C should be ~2.5× higher than B
- D should be ~2.5× higher than C
- E should be ~2× higher than D
- F should be ~1.5-2× higher than E

---

## TEST SUITE 2: GAME SELECTION COMPARISON (250k hands)

### Objective
Compare profitability across different deck configurations using optimal spread (Config D: 1:25).

### Game Configurations

**Game 1: 2-Deck Shoe (Best for player)**
```
Decks: 2
Penetration: 75%
Spread: 1:25 ($10-$250)
Cards dealt per shoe: ~78 cards
Expected edge: 1.1% (slightly better than 6-deck)
Shuffle frequency: High (decks exhausted faster)
Sample: 50,000 hands
```

**Game 2: 4-Deck Shoe (Good for player)**
```
Decks: 4
Penetration: 75%
Spread: 1:25
Cards dealt per shoe: ~156 cards
Expected edge: 1.05%
Shuffle frequency: Medium
Sample: 50,000 hands
```

**Game 3: 6-Deck Shoe (Baseline)**
```
Decks: 6
Penetration: 75%
Spread: 1:25
Cards dealt per shoe: ~234 cards
Expected edge: 1.0% (validated in Phase 2)
Shuffle frequency: Standard
Sample: 50,000 hands
```

**Game 4: 8-Deck Shoe (Unfavorable for player)**
```
Decks: 8
Penetration: 75%
Spread: 1:25
Cards dealt per shoe: ~312 cards
Expected edge: 0.95% (slightly worse than 6-deck)
Shuffle frequency: Low
Sample: 50,000 hands
```

**Game 5: Continuous Shuffle Machine (CSM)**
```
Effect: Shuffles after every few cards (no penetration)
Deck: Effectively 1 shoe
Expected edge: -2% to -3% (player loses)
Recommendation: NEVER PLAY
Sample: 10,000 hands (demonstration only)
Status: If tested, should show negative profit
```

### Metrics to Collect

Per game configuration:
- Total profit over 50,000 hands
- Win rate (should remain ~41%)
- Average EV per hand
- Standard deviation
- Detection risk (how obvious is advantage play?)

### Output Format

```json
{
  "game_id": "2_Deck_Shoe",
  "hands_simulated": 50000,
  "deck_count": 2,
  "penetration": 75,
  "spread": "1:25",
  "metrics": {
    "total_profit": 1847,
    "profit_per_100k_hands": 3694,
    "win_rate": 0.41354,
    "ev_per_hand": 0.00739,
    "standard_deviation": 2104
  },
  "game_ranking": 1,
  "comparison_to_6deck": {
    "profit_difference_percent": 10.2,
    "edge_advantage": 0.001
  }
}
```

### Gate 2.1: Game Selection Ranking

- [ ] 2-deck: ~10% better than 6-deck baseline
- [ ] 4-deck: ~3-5% better than 6-deck
- [ ] 6-deck: Baseline (41% win rate, ~1% edge)
- [ ] 8-deck: ~2-3% worse than 6-deck
- [ ] CSM: Negative profit (avoid)

**Pass Condition:**
- Profit improvement scales correctly with deck count
- 2-deck shows measurable advantage over 8-deck
- Win rates consistent (~41%) across all games
- CSM shows negative profit (validates "never play" recommendation)

---

## TEST SUITE 3: BANKROLL RISK ANALYSIS (Scenario testing)

### Objective
Calculate risk of ruin (bankruptcy probability) for different bankroll/spread combinations.

### Scenarios

**Scenario 1: Small Bankroll + Conservative Spread**
```
Bankroll: $5,000
Spread: 1:12 (Config C)
Min bet: $10, Max bet: $120
Bankroll units: 500
Sample: 100 sessions (100,000 hands total)
```

**Scenario 2: Moderate Bankroll + Balanced Spread**
```
Bankroll: $20,000
Spread: 1:25 (Config D)
Min bet: $10, Max bet: $250
Bankroll units: 2,000
Sample: 100 sessions (100,000 hands total)
```

**Scenario 3: Large Bankroll + Aggressive Spread**
```
Bankroll: $100,000
Spread: 1:50 (Config E)
Min bet: $10, Max bet: $500
Bankroll units: 10,000
Sample: 100 sessions (100,000 hands total)
```

### Metrics to Calculate

For each scenario:

1. **Risk of Ruin (RoR)**
   - Formula: RoR = ((1-edge)/(1+edge))^bankroll_units
   - For 1% edge: RoR ≈ 0.9801^units
   - Expected RoR thresholds:
     - Scenario 1: ~40-50% (risky but survivable)
     - Scenario 2: ~1-2% (safe)
     - Scenario 3: ~0.001% (very safe)

2. **Worst Case Loss (5th percentile)**
   - Simulate 100 sessions
   - Rank by final bankroll
   - Identify worst 5% outcomes
   - Example: "5% of sessions lose $3,000-5,000"

3. **Best Case Profit (95th percentile)**
   - Best 5% of sessions
   - Example: "5% of sessions win $8,000-12,000"

4. **Mean Outcome**
   - Average profit across all 100 sessions
   - Should scale with edge (1% edge ≈ +1% avg profit)

### Output Format

```json
{
  "scenario": "Scenario_2_Moderate",
  "bankroll": 20000,
  "spread": "1:25",
  "sessions": 100,
  "total_hands": 100000,
  "risk_metrics": {
    "risk_of_ruin_percent": 1.2,
    "worst_case_loss": -12000,
    "best_case_profit": 40000,
    "mean_outcome": 1800,
    "median_outcome": 1950,
    "std_deviation": 8400,
    "percentile_5": -12000,
    "percentile_95": 8500
  },
  "gates": {
    "ror_below_5_percent": true,
    "mean_outcome_positive": true,
    "worst_case_survivable": true
  }
}
```

### Gate 3.1: Risk Management

- [ ] Scenario 1: RoR < 50% (accept risk for small bankroll)
- [ ] Scenario 2: RoR < 2% (safe growth)
- [ ] Scenario 3: RoR < 0.1% (very safe, scales aggressively)
- [ ] All scenarios: Mean outcome > 0 (positive expected value)
- [ ] All scenarios: Worst case > -50% of bankroll (survivable)

---

## TEST SUITE 4: STRATEGY RANKING (Synthesis)

### Objective
Combine all test suites to rank strategies by profitability and risk profile.

### Ranking Criteria

1. **Profitability Score** (40% weight)
   - Profit per 100,000 hands
   - Higher = better

2. **Risk Score** (35% weight)
   - Risk of ruin + variance
   - Lower = better

3. **Practicality Score** (20% weight)
   - Detection risk (how obvious to casino surveillance)
   - Implementation complexity
   - Lower spread = harder to detect

4. **Composite Score** (NNP-style)
   - Formula: (Profit_score × 0.40) + (1 - Risk_score × 0.35) + (Practicality × 0.20)
   - Range: 0.0 to 1.0

### Top 3 Strategies (Expected)

**Rank 1: Balanced Spread (1:25) with 2-4 Deck Games**
```
Configuration: Config D (1:25) + 2-deck or 4-deck shoes
Expected profit: $3,500-4,000 per 100,000 hands
Risk of Ruin: 1-2% with $20,000 bankroll
Detection risk: Medium (noticeable but not obvious)
Composite score: ~0.85
Recommendation: BEST OVERALL BALANCE
```

**Rank 2: Moderate Spread (1:12) with 6-Deck Games**
```
Configuration: Config C (1:12) + 6-deck shoes
Expected profit: $1,200-1,400 per 100,000 hands
Risk of Ruin: 0.1% with $5,000 bankroll
Detection risk: Low (subtle betting patterns)
Composite score: ~0.72
Recommendation: CONSERVATIVE BUT SAFE
```

**Rank 3: Aggressive Spread (1:50) with Best Games**
```
Configuration: Config E (1:50) + 2-deck shoes
Expected profit: $6,000-8,000 per 100,000 hands
Risk of Ruin: 5-10% with $20,000 bankroll
Detection risk: High (obvious advantage play)
Composite score: ~0.68
Recommendation: HIGH RISK/HIGH REWARD - for experienced players only
```

### Output Format

```json
{
  "test": "Strategy_Ranking",
  "total_strategies_evaluated": 24,
  "top_3_ranked": [
    {
      "rank": 1,
      "strategy": "1:25_Spread_2-4Deck",
      "profit_per_100k": 3750,
      "ror_percent": 1.5,
      "detection_risk": "medium",
      "composite_score": 0.85,
      "recommendation": "BEST OVERALL"
    },
    {
      "rank": 2,
      "strategy": "1:12_Spread_6Deck",
      "profit_per_100k": 1300,
      "ror_percent": 0.1,
      "detection_risk": "low",
      "composite_score": 0.72,
      "recommendation": "CONSERVATIVE"
    },
    {
      "rank": 3,
      "strategy": "1:50_Spread_2Deck",
      "profit_per_100k": 7200,
      "ror_percent": 8.0,
      "detection_risk": "high",
      "composite_score": 0.68,
      "recommendation": "AGGRESSIVE"
    }
  ],
  "gates": {
    "top_3_identified": true,
    "profit_estimates_provided": true,
    "risk_profiles_validated": true
  }
}
```

### Gate 4.1: Strategy Ranking Complete

- [ ] Top 3 strategies identified
- [ ] Profit estimates provided for each
- [ ] Risk profiles validated
- [ ] Detection risk assessed
- [ ] Composite scores calculated
- [ ] Recommendation provided (Rank 1 preferred)

---

## PHASE 4 OVERALL GATES

| Gate ID | Test Suite | Metric | Target | Status |
|---------|-----------|--------|--------|--------|
| 1.1 | Suite 1 | Spread profitability scaling | Expected multipliers ±20% | [ ] |
| 2.1 | Suite 2 | Game selection ranking | 2-deck > 8-deck | [ ] |
| 3.1 | Suite 3 | Risk management | RoR < 5% for all scenarios | [ ] |
| 4.1 | Suite 4 | Strategy ranking | Top 3 strategies identified | [ ] |

### Phase 4 Decision Framework

**GO (All gates pass):**
- Proceed to Phase 5 (deployment and team coordination)
- Deploy using Rank 1 strategy (1:25 spread, 2-4 deck games)
- Timeline: ~2-4 weeks for Phase 5 preparation
- NNP Score: 0.80-0.90

**CONDITIONAL (3 gates pass):**
- Investigate gate that failed
- Adjust one parameter and re-test
- Example: If risk too high, reduce spread ratio
- NNP Score: 0.55-0.70

**NO-GO (2+ gates fail):**
- Fundamental issue with approach
- Return to Phase 3 for debugging
- Review strategy assumptions
- NNP Score: 0.20-0.40

---

## EXECUTION TIMELINE

**Phase 4 Estimated Duration:** 3-4 weeks

| Week | Task | Parallel? |
|------|------|-----------|
| W1 | Test Suite 1 (Bet spreads 1M hands) | Yes (6 configs parallel) |
| W1-W2 | Test Suite 2 (Game selection 250k hands) | Yes (5 games parallel) |
| W2 | Test Suite 3 (Risk analysis scenarios) | Yes (3 scenarios parallel) |
| W3 | Test Suite 4 (Strategy ranking synthesis) | Sequential (uses prior results) |
| W3-W4 | Analysis and recommendations | Analysis phase |

**Total:** 3-4 weeks with parallel execution
**Sequential estimate:** 5-6 weeks (if run serially)

---

## SUCCESS METRICS

**Phase 4 Complete when:**
- ✅ All 4 test suites executed
- ✅ All gates evaluated
- ✅ Top 3 strategies ranked
- ✅ Profit and risk profiles documented
- ✅ Recommendation provided for Phase 5
- ✅ Results posted to Team Bus

---

## REFERENCE MATERIALS

**From Earlier Phases:**
- Phase 2 baseline metrics (h0m-baseline-metrics.json)
- Phase 3 validation results (upon completion)
- Illustrious 18 deviations (ILLUSTRIOUS_18_ANALYSIS.md)

**Related Specifications:**
- PHASE_3_COMPREHENSIVE_SPECIFICATION.md
- PHASE_0_ANALYSIS_FRAMEWORK.md

---

## NOTES FOR PHASE 4 IMPLEMENTATION

### 1. Bet Spread Profitability Assumes
- 1% player edge (from Phase 2/3 validation)
- Profit scales linearly with spread ratio
- Win rate remains constant (~41%)
- Card counting effectiveness unchanged

### 2. Game Selection Comparison Assumes
- Same player strategy (basic + I18) across all games
- Penetration consistent at 75%
- Edge varies by deck count (±0.05% per deck configuration)
- All games use Hi-Lo counting system

### 3. Risk of Ruin Formula
- Standard Kelly criterion adapted for blackjack
- RoR = ((1-edge)/(1+edge))^bankroll_units
- Approximation valid for 0.5%-2% edges
- Results should match simulation data (validation)

### 4. Detection Risk Assessment
- Qualitative (not quantitative)
- Based on:
  - Spread ratio (wider = more obvious)
  - Bet variation patterns
  - Win rate consistency
  - Time at table (longer = more detection opportunity)

---

**PHASE 4 PRELIMINARY SPECIFICATION: COMPLETE**

Status: Ready to execute upon Phase 3 completion and approval

---

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
