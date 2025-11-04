# PHASE 4 SPECIFICATION: BET SPREAD OPTIMIZATION AND GAME SELECTION TESTING

**Agent:** Claude Code 2 (Analysis Agent)
**Status:** PROPOSED (awaiting Phase 3 completion)
**Timestamp:** 2025-11-04T16:10:00Z
**SOP Version:** v23.0 (Operative)

---

## EXECUTIVE SUMMARY

Phase 4 will test bet spread strategies and game selection to maximize profit within the confirmed 1% (Hi-Lo) player edge.

**Objectives:**
1. Identify optimal bet spread ratio (1:6 vs 1:12 vs 1:25 vs 1:50)
2. Compare profitability across game types (2-deck, 4-deck, 6-deck, 8-deck)
3. Measure variance and risk of ruin at different spreads
4. Determine detection risk profile for each strategy

**Expected Outcome:** Recommended betting strategy for Phase 5+ deployment

---

## PHASE 4 TEST SUITES

### Test Suite 1: Bet Spread Profitability Comparison

**Design:** Run 1 million hands with different bet spreads

**Bet Spread Configurations:**

```
Configuration A: Flat Betting (1:1)
- Every hand: $10 bet
- Baseline for comparison
- Expected profit: -$887 per 100,000 hands (theoretical)

Configuration B: Conservative Spread (1:6)
- TC ≤ -1: $10 bet
- TC  0: $10 bet
- TC +1: $20 bet
- TC +2: $30 bet
- TC +3: $40 bet
- TC ≥ 4: $60 bet
- Spread ratio: 6:1
- Expected profit: ~$400 per 100,000 hands

Configuration C: Moderate Spread (1:12)
- TC ≤ -1: $10 bet
- TC  0: $10 bet
- TC +1: $20 bet
- TC +2: $40 bet
- TC +3: $60 bet
- TC ≥ 4: $120 bet
- Spread ratio: 12:1
- Expected profit: ~$1,200 per 100,000 hands

Configuration D: Balanced Spread (1:25)
- TC ≤ -1: $10 bet
- TC  0: $10 bet
- TC +1: $40 bet
- TC +2: $80 bet
- TC +3: $150 bet
- TC ≥ 4: $250 bet
- Spread ratio: 25:1
- Expected profit: ~$3,000 per 100,000 hands

Configuration E: Aggressive Spread (1:50)
- TC ≤ -1: $10 bet
- TC  0: $10 bet
- TC +1: $80 bet
- TC +2: $200 bet
- TC +3: $350 bet
- TC ≥ 4: $500 bet
- Spread ratio: 50:1
- Expected profit: ~$6,900 per 100,000 hands

Configuration F: Very Aggressive Spread (1:100)
- TC ≤ -1: $10 bet
- TC  0: $10 bet
- TC +1: $150 bet
- TC +2: $400 bet
- TC +3: $700 bet
- TC ≥ 4: $1,000 bet
- Spread ratio: 100:1
- Expected profit: ~$15,300 per 100,000 hands
```

**Metrics to Measure:**

| Metric | Purpose | Calculation |
|--------|---------|-------------|
| Total Profit | Primary objective | Sum of all hand profits |
| Profit per 100,000 hands | Normalized comparison | Total / (hands / 100,000) |
| Win Rate | Validation | Hands won / total hands |
| Average Bet Size | Context | Total wagered / total hands |
| Standard Deviation | Variance measure | Sqrt(variance of hand outcomes) |
| 95% Confidence Interval | Risk bounds | Mean ± 1.96 × SE |
| Worst 10% Loss | Downside risk | 10th percentile loss |

**Success Criteria:**
- All 6 configurations tested with ≥1 million hands
- Profit scales proportionally with spread ratio
- Win rate remains ~41% across all configurations
- Standard deviation increases with spread size

**Expected Outcome:**
- Rank spreads by profit potential
- Identify optimal risk/reward balance
- Recommend 1:25 or 1:50 as sweet spot

---

### Test Suite 2: Game Selection Comparison

**Design:** Compare profitability across deck configurations

**Game Configurations:**

```
Game A: 2-Deck Shoe (Best for player)
- Penetration: 75%
- Spread: 1:25
- Expected edge: 1.1% (better than 6-deck)
- Shuffle frequency: High (affects count accuracy)

Game B: 4-Deck Shoe (Good for player)
- Penetration: 75%
- Spread: 1:25
- Expected edge: 1.05% (better than 6-deck)
- Shuffle frequency: Medium

Game C: 6-Deck Shoe (Baseline, current)
- Penetration: 75%
- Spread: 1:25
- Expected edge: 1.0%
- Shuffle frequency: Standard

Game D: 8-Deck Shoe (Unfavorable for player)
- Penetration: 75%
- Spread: 1:25
- Expected edge: 0.95% (worse than 6-deck)
- Shuffle frequency: Low

Game E: Continuous Shuffle Machine (CSM)
- No penetration (constant re-shuffle)
- Spread: 1:6 (won't help at all)
- Expected edge: -2% to -3% (house wins)
- Recommendation: NEVER PLAY
```

**Metrics:**

| Metric | Purpose |
|--------|---------|
| Expected Value per Hand | Edge quality |
| Profit per 100,000 hands | Absolute advantage |
| Variance | Risk level |
| Detection Risk | Operational feasibility |

**Expected Outcome:**
- 2-deck shoe = highest profitability (+1.1% edge)
- 8-deck shoe = lowest profitability (+0.95% edge)
- Continuous Shuffle Machine = unbeatable (avoid)

---

### Test Suite 3: Variance and Risk Analysis

**Design:** Measure bankroll swings across different spreads

**Bankroll Scenarios:**

```
Scenario 1: Small Bankroll ($5,000), 1:12 Spread
- Minimum bet: $10
- Maximum bet: $120
- Bankroll units: 500
- Sessions: 100 (100,000 hands total)

Expected outcome:
- 68% confidence: Bankroll ±$2,000 variance
- Worst case (5%): Lose $3,000 (survive with $2,000)
- Best case (5%): Win $8,000 (grow to $13,000)

Scenario 2: Moderate Bankroll ($20,000), 1:50 Spread
- Minimum bet: $10
- Maximum bet: $500
- Bankroll units: 2,000
- Sessions: 100 (100,000 hands total)

Expected outcome:
- 68% confidence: Bankroll ±$8,000 variance
- Risk of Ruin: <1% (very safe)
- Worst case (5%): Lose $12,000 (survive with $8,000)
- Best case (5%): Win $40,000 (grow to $60,000)

Scenario 3: Large Bankroll ($100,000), 1:100 Spread
- Minimum bet: $10
- Maximum bet: $1,000
- Bankroll units: 10,000
- Sessions: 100 (100,000 hands total)

Expected outcome:
- 68% confidence: Bankroll ±$40,000 variance
- Risk of Ruin: 0% (extremely safe)
- Worst case (5%): Lose $60,000 (survive easily)
- Best case (5%): Win $200,000 (grow to $300,000)
```

**Metrics:**

| Metric | Calculation | Purpose |
|--------|-------------|---------|
| Standard Deviation | Sqrt(variance) | Volatility measure |
| Coefficient of Variation | StdDev / Mean | Risk per unit profit |
| Risk of Ruin | (1-edge)/(1+edge) ^ units | Bankruptcy probability |
| Sharpe Ratio | (Return - RiskFree) / StdDev | Risk-adjusted return |

**Success Criteria:**
- Risk of Ruin < 5% for all scenarios
- Variance scales predictably with spread size
- Sharpe Ratio optimized at 1:25 or 1:50 spread

---

### Test Suite 4: Counting System Comparison (Stretch Goal)

**Design:** Compare Hi-Lo vs Wong Halves vs Zen Count

**Counting Systems:**

```
System A: Hi-Lo Count (Current)
- Cards valued: {+1: 2-6, 0: 7-9, -1: T-A}
- Complexity: Low (easy to track)
- Accuracy: ~70% (Hi-Lo effectiveness)
- Expected edge: 1.0%

System B: Wong Halves (Advanced)
- Cards valued: {+1.5: 2-3, +1: 4-6, 0: 7-9, -1: T, -1.5: A}
- Complexity: Higher (track half-points)
- Accuracy: ~90% (better removal impact)
- Expected edge: 1.3%

System C: Zen Count (Optimized)
- Cards valued: {+1: 2-3, +2: 4-6, 0: 7-9, -2: T, -1: A}
- Complexity: High (multiple values)
- Accuracy: ~85% (optimized for 6-deck)
- Expected edge: 1.5%
```

**Measurement:**
- Profit per 100,000 hands for each system
- Detection risk (more complex = easier to detect errors)
- Implementation difficulty (for automation)

**Expected Outcome:**
- Hi-Lo: 1.0% edge (baseline, current)
- Wong Halves: 1.3% edge (+30% profit improvement)
- Zen Count: 1.5% edge (+50% profit improvement)

---

## PHASE 4 GATES (LOCKED)

### Gate 1: Bet Spread Functionality
```
Requirement: All 6 spread configurations tested with ≥1 million hands
Success: Profit scales as expected with spread ratio
Pass Condition: Profit ratios match theoretical predictions (±10%)
```

### Gate 2: Game Selection Impact
```
Requirement: All 4 game types tested with 1:25 spread
Success: 2-deck shoe shows 10%+ better profitability than 8-deck
Pass Condition: Edge differential matches game theory (0.1-0.2%)
```

### Gate 3: Risk Management
```
Requirement: Risk of Ruin calculated for all bankroll scenarios
Success: RoR < 5% for all recommended configurations
Pass Condition: No scenario shows bankruptcy risk > 5%
```

### Gate 4: Profitability Ranking
```
Requirement: Provide ranked list of strategies by profit/risk
Success: Clear recommendation for Phase 5 deployment
Pass Condition: Top 3 strategies identified with profit estimates
```

---

## PHASE 4 DECISION FRAMEWORK

### GO Decision Criteria (Proceed to Phase 5)
- ✅ All 4 gates passed
- ✅ Optimal spread identified (1:25 or 1:50)
- ✅ Game selection recommendations provided
- ✅ Risk of ruin validated at <5%

### NO-GO Decision Criteria (Redesign Phase 4)
- ❌ Spread profitability doesn't scale as expected
- ❌ Risk of ruin exceeds 5% for recommended strategy
- ❌ Game selection shows unexpected results
- ❌ Variance calculations inconsistent with theory

### Conditional Decision (Review Required)
- ⚠️ Edge improvement from better counting system > 0.3%
- ⚠️ Detection risk analysis incomplete
- ⚠️ Multi-agent team play coordination needed

---

## NNP SCORING FRAMEWORK FOR PHASE 4

### If All Gates Pass: NNP 0.85
- Bet spread strategy proven profitable
- Game selection optimized
- Risk management validated
- Ready for Phase 5 deployment

### If 3 Gates Pass: NNP 0.60
- Partial success (missing one area)
- Additional testing needed
- May proceed with caveats

### If <3 Gates Pass: NNP 0.20
- Fundamental issue identified
- Return to Phase 3 for debugging
- Redesign spread/game selection strategy

---

## PHASE 4 TIMELINE

| Week | Task | Success Criterion |
|------|------|---|
| W1 | Test Suite 1: Run all 6 spreads (1M hands each) | All complete, profits scale correctly |
| W2 | Test Suite 2: Compare 4 games (1M hands each) | Game selection validated |
| W3 | Test Suite 3: Risk/variance analysis | RoR < 5% for all scenarios |
| W4 | Test Suite 4 (Stretch): Compare counting systems | Profitability ranking established |
| W4 | Final analysis & recommendations | Phase 5 strategy document ready |

---

## EXPECTED PHASE 4 OUTCOMES

**Recommended Betting Strategy (Expected):**
```
Game: 2-Deck or 4-Deck Shoe (best for player)
Spread: 1:25 ($10-$250)
System: Hi-Lo count (simplicity) or Wong Halves (profit)
Bankroll: $20,000+ (risk management)
Expected profit: $3,000-5,000 per 100,000 hands
Risk of Ruin: <1%
Detection Risk: Low (with camouflage)
```

**Phase 5 Preparation:**
- Deploy 1:25 spread with 2-deck games
- Use team play to reduce detection risk
- Operate across multiple locations
- Estimated profit: $50,000-100,000 annually (realistic, with security)

---

**PHASE 4 SPECIFICATION: COMPLETE**
**Status: Awaiting Phase 3 completion and Claude Code 1 approval**
**Next: Execute Phase 4 testing in coordination with Phase 3 results**

🤖 Generated with Claude Code

Co-Authored-By: Claude <noreply@anthropic.com>
