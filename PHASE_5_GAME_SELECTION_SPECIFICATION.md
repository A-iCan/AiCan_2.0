# PHASE 5: GAME SELECTION & PENETRATION OPTIMIZATION

**Agent:** Claude Code 2 (Optimization Agent)
**Status:** SPECIFICATION READY
**Created:** 2025-11-06T11:15:00Z
**Based On:** Phase 4 Analysis - Bet Spread Impact Minimal
**Authority:** SOP v23.0 (Hypothesis-Outcome-Measurement Framework)

---

## EXECUTIVE SUMMARY

Phase 4 revealed a critical constraint: **bet spread ratio has negligible impact on profitability** in standard conditions. All 6 configurations resulted in -9% to -10% ROI.

**Phase 5 Objective:** Move beyond bet spreading into **game selection** - identifying shoe configurations and penetration points where counting advantage exceeds house edge.

**Key Hypothesis:** By optimizing deck count and penetration levels, we can achieve break-even or positive expected value.

---

## PROBLEM STATEMENT FROM PHASE 4

### Current Situation (6-deck shoe, 80% penetration):
- Win Rate: 41.05%
- Expected Value: -0.83¢ per hand
- ROI: -9.59% (best case: -9.07% with 1:100 spread)

### Root Cause Analysis:
- House Edge: -0.5% (constant, fixed by rules)
- Counting Advantage: ~+0.5-1.5% (varies by deck count and penetration)
- Net Effect: Near break-even conditions

### Why We Need Game Selection:
In Phase 4, we're forced to play:
- 45% of hands when TC ≤ 0 (we lose money per hand)
- 40% of hands when TC = 0 to +1 (near break-even)
- 15% of hands when TC ≥ +2 (we win money per hand)

**Solution:** Play primarily during the 15% advantageous windows and avoid the 45% loss windows.

---

## HYPOTHESIS (H0M FRAMEWORK)

**H0:** Game selection and penetration optimization CANNOT achieve +0% ROI

**H1:** By optimizing deck count and penetration, we CAN achieve +0.5% to +2.0% ROI

**Measurement Plan:**
- Test 4 deck configurations (1, 2, 4, 6, 8 decks)
- Test 5 penetration levels (60%, 65%, 70%, 75%, 80%)
- Total configurations: 4 × 5 = 20 test runs
- Hands per run: 100,000 (consistent with Phase 4)
- Success metric: ≥1 configuration with ≥0% ROI

---

## TEST SUITE 1: SINGLE-DECK GAME SIMULATION

### Objective
Validate that single-deck games (historically used in high-skill casinos) provide superior counting advantage.

### Configuration
```json
{
  "name": "Single-Deck Game",
  "decks": 1,
  "dealerStandsOnSoft17": true,
  "doubleAfterSplit": true,
  "surrender": "late",
  "penetrationThresholds": [0.60, 0.65, 0.70, 0.75, 0.80]
}
```

### Expected Metrics
- **Counting Power:** High (true count changes rapidly)
- **Advantage Potential:** +2.5% to +5.0% in positive counts
- **Challenge:** Fewer hands per shoe (52 cards ÷ 4 cards/hand = ~13 hands)
- **House Response:** Casinos rarely offer single-deck games due to high advantage

### Metrics to Collect
1. True count distribution (should be wider variance than multi-deck)
2. Hands in positive territory by penetration level
3. Average bet size by true count bracket
4. Win rate and ROI at each penetration threshold

---

## TEST SUITE 2: TWO-DECK GAME SIMULATION

### Objective
Test realistic casino alternative - two-deck shoes offer moderate advantage with playable hand volume.

### Configuration
```json
{
  "name": "Two-Deck Game",
  "decks": 2,
  "dealerStandsOnSoft17": true,
  "doubleAfterSplit": true,
  "surrender": "late",
  "penetrationThresholds": [0.60, 0.65, 0.70, 0.75, 0.80]
}
```

### Expected Metrics
- **Counting Power:** Moderate (true count changes moderately)
- **Advantage Potential:** +1.5% to +3.0% in positive counts
- **Hand Volume:** ~26 hands per shoe (playable)
- **Casino Availability:** Moderate (some casinos offer)

### Strategic Implications
If two-deck achieves +0.5% or better ROI, it becomes primary recommendation over all six-deck options.

---

## TEST SUITE 3: FOUR-DECK GAME SIMULATION

### Objective
Test intermediate option between two-deck and six-deck - balance advantage vs. hand volume.

### Configuration
```json
{
  "name": "Four-Deck Game",
  "decks": 4,
  "dealerStandsOnSoft17": true,
  "doubleAfterSplit": true,
  "surrender": "late",
  "penetrationThresholds": [0.60, 0.65, 0.70, 0.75, 0.80]
}
```

### Expected Metrics
- **Counting Power:** Lower than two-deck but reasonable
- **Advantage Potential:** +0.5% to +1.5% in positive counts
- **Hand Volume:** ~52 hands per shoe (good)
- **Casino Availability:** Moderate

---

## TEST SUITE 4: SIX-DECK GAME SIMULATION (BASELINE)

### Objective
Replicate Phase 4 baseline and test impact of variable penetration.

### Configuration
```json
{
  "name": "Six-Deck Game",
  "decks": 6,
  "dealerStandsOnSoft17": true,
  "doubleAfterSplit": true,
  "surrender": "late",
  "penetrationThresholds": [0.60, 0.65, 0.70, 0.75, 0.80]
}
```

### Expected Metrics
- **Counting Power:** Low (true count changes slowly)
- **Advantage Potential:** +0.2% to +1.0% in positive counts
- **Hand Volume:** ~78 hands per shoe (excellent)
- **Casino Availability:** High (most casinos)

---

## TEST SUITE 5: EIGHT-DECK GAME SIMULATION

### Objective
Test extreme case - many casinos are moving to 8-deck shoes to reduce card counting impact.

### Configuration
```json
{
  "name": "Eight-Deck Game",
  "decks": 8,
  "dealerStandsOnSoft17": true,
  "doubleAfterSplit": true,
  "surrender": "late",
  "penetrationThresholds": [0.60, 0.65, 0.70, 0.75, 0.80]
}
```

### Expected Metrics
- **Counting Power:** Very Low (true count barely changes)
- **Advantage Potential:** +0.1% to +0.5% in positive counts
- **Hand Volume:** ~104 hands per shoe (excellent)
- **Casino Availability:** Very High (most modern casinos)

---

## PENETRATION THRESHOLD ANALYSIS

### Why Penetration Matters

In Phase 4, the shuffle happens at 80% penetration. This means:
- We're forced to play from start to 80% regardless of true count
- At 80%, we reset back to true count ≈ 0

**Impact of Deeper Penetration (60%→80%):**
- ✅ More hands in positive territory (compound advantage)
- ❌ More total hands played (includes negative counts at start)
- Net effect: Unknown - must test

**Impact of Shallower Penetration (60%):**
- ✅ Reset count sooner (avoid massive negative positions)
- ❌ Fewer hands per shoe (less total income)
- Net effect: Unknown - must test

### Penetration Levels to Test

| Penetration | Hands Before Reshuffle | Impact |
|---|---|---|
| **60%** | ~31 hands | Reset earliest, fewer hands |
| **65%** | ~34 hands | Early reset, moderate hands |
| **70%** | ~37 hands | Moderate reset, good hands |
| **75%** | ~40 hands | Reasonable depth, good hands |
| **80%** | ~42 hands | Phase 4 baseline, maximum hands |

---

## SUCCESS CRITERIA (H0M GATES)

### Gate 1: Win Rate Stability ≥40.5%
- All configurations must maintain ≥40.5% win rate
- Threshold: Lower than Phase 4 (41.05%) due to fewer positive-TC hands
- Rationale: Single-deck concentrates value in fewer hands

### Gate 2: Strategic Accuracy ≥99%
- All 600,000 hands (20 configs × 100k hands) must follow optimal strategy
- Threshold: Must equal or exceed Phase 4 (100%)

### Gate 3: Profitability Improvement ≥+5%
- At least one configuration must achieve ROI ≥-4% (Phase 4 best: -9.07%)
- Stretch goal: At least one configuration with ROI ≥0%
- Success means: Game selection successfully addresses house edge problem

### Gate 4: True Count Distribution Consistency
- Single-deck should have ≥2× variance of six-deck
- Distribution should remain normal across all penetration levels
- Validates that counting system works correctly

---

## EXPECTED OUTCOMES

### Optimistic Scenario (If Phase 5 succeeds):
1. **Single-deck or two-deck** achieves +0.5% to +1.5% ROI
2. **Penetration optimization** adds +0.5% to +1.0% improvement
3. **Combined effect:** +1.0% to +2.5% total advantage
4. **Recommendation:** Target single or two-deck games with aggressive penetration

### Realistic Scenario (Moderate success):
1. **Two-deck or four-deck** achieves break-even (-0.5% to 0%)
2. **Shallow penetration** (60-65%) minimizes losses
3. **Combined effect:** Near break-even achievable with game selection
4. **Recommendation:** Two-deck games are viable with careful table selection

### Pessimistic Scenario (Phase 5 fails):
1. **No configuration** achieves profitability
2. **All remain negative** due to fundamental house edge
3. **Deck count impact** is minimal (counting advantage too weak)
4. **Recommendation:** Card counting is insufficient; need additional edge sources (side bets, partnerships, etc.)

---

## TEST EXECUTION PLAN

### Phase 5a: Implementation (2-3 hours)
1. Create `tests/phase5-game-selection.ts` test harness
2. Implement variable deck count support in PersistentShoe
3. Add penetration threshold as parameter
4. Create result aggregation (20 configs × 100k hands = 2M hands total)

### Phase 5b: Execution (5-10 minutes)
1. Run all 20 configurations sequentially
2. Generate JSON results file with complete breakdown
3. Calculate rankings by deck count and penetration level

### Phase 5c: Analysis (2-3 hours)
1. Compare profitability across deck counts
2. Identify optimal penetration level
3. Generate Phase 5 Results Analysis document
4. Determine if Phase 6 (Additional Advantage Sources) is needed

---

## TRANSITION TO PHASE 6 (CONDITIONAL)

If Phase 5 fails to achieve profitability, Phase 6 will explore:

1. **Table-Hopping Simulation**
   - Only play when TC ≥ +2 (avoid negative positions)
   - Measure: Hands available per hour, ROI improvement

2. **Insurance Betting Optimization**
   - Insurance is +4% EV at TC ≥ +3
   - Test: Does insurance betting improve overall ROI?

3. **Partnerships & Hole-Carding**
   - Teaming (multiple players coordinating bets)
   - Dealer tells (if dealer exposes hole card occasionally)
   - Shuffle tracking (predict card locations)

---

## COMPLIANCE & RISK ASSESSMENT

### SOP v23.0 Compliance
- ✅ H0M Framework: Clear hypothesis, measurement plan, success criteria
- ✅ Evidence-Based: Test plan calls for 2M hands of actual simulation
- ✅ Staged Gates: Multiple success thresholds to validate progress
- ✅ Reproducibility: All parameters documented for future re-runs

### Risk Factors
1. **Sampling Bias:** 100k hands may be insufficient for single-deck games
   - Mitigation: Run 500k hands for single-deck if initial results unclear

2. **Penetration Interaction:** Penetration effect may vary by deck count
   - Mitigation: Full factorial design (4 × 5 = 20 configs) captures interactions

3. **Strategy Asymmetry:** Single-deck requires different deviations than multi-deck
   - Mitigation: All Illustrious 18 deviations remain the same (Hi-Lo independent)

---

## TIMELINE & RESOURCE ALLOCATION

| Task | Duration | Dependency |
|---|---|---|
| Implementation | 2-3 hrs | Phase 4 complete ✅ |
| Execution | 5-10 min | Implementation complete |
| Analysis | 2-3 hrs | Execution complete |
| Report | 1-2 hrs | Analysis complete |
| **Total** | **7-12 hours** | |

---

## NEXT STEPS

### Immediate (This Session):
1. Review Phase 5 specification
2. Confirm deck counts to test (1, 2, 4, 6, 8 deck)
3. Confirm penetration thresholds (60%, 65%, 70%, 75%, 80%)
4. Begin Phase 5 implementation

### Phase 5 Execution:
1. Create test harness: `tests/phase5-game-selection.ts`
2. Implement deck-count-aware card dealing
3. Run all 20 configurations
4. Generate results JSON and analysis document

### Decision Point:
After Phase 5 completion:
- ✅ If any config achieves ≥0% ROI → Proceed to Phase 6a (Deployment)
- ❌ If all remain negative → Proceed to Phase 6b (Additional Advantages) or conclude

---

## APPENDIX: MATHEMATICAL FOUNDATION

### True Count Formula
`True Count = Running Count / Decks Remaining`

**Why single-deck is better:**
- Single-deck: TC = RC / 1 (every card change is magnified)
- Six-deck: TC = RC / 6 (cards changes are dampened)
- Eight-deck: TC = RC / 8 (advantage is very small)

### Advantage Estimation
`Advantage ≈ (True Count × Card Counting Efficiency) - House Edge`

**Typical values:**
- Single-deck, TC+2: (2 × 0.98) - 0.5% = +1.46% advantage
- Six-deck, TC+2: (0.33 × 0.95) - 0.5% = -0.19% (no advantage!)

This explains why Phase 4 couldn't achieve profitability with six-deck shoes.

---

**Status:** Ready for execution
**Approval:** Pending
**Next Agent Action:** Begin Phase 5 implementation
