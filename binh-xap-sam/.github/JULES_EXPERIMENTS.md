# Jules Bot - BSX Optimization Experiment Framework

**Authority:** SOP v25.1 - Autonomous Optimization with Human Oversight
**Goal:** Run 250+ optimization experiments to find best stats, math, and logic for card arrangement
**Target Impact:** 5-20pp ROI improvement over baseline greedy algorithm

---

## Experiment Categories

### Category 1: Hand Ranking Strategies (50 experiments)
Test different approaches to evaluating poker hands in Chinese Poker context

**Hypothesis:** Precise hand ranking → Better arrangement selection → Higher royalties

**Experiments:**
1. **Standard Poker Rankings** - Use traditional hand categories (pair, two pair, etc.)
2. **Weighted Kicker Analysis** - Give more weight to kicker cards in hand ranking
3. **Suit Clustering** - Bonus for cards of same suit (flush potential)
4. **Gap Analysis** - Rank consecutive cards higher (straight potential)
5. **Blocker Counting** - Adjust rankings based on opponent cards blocked
6. **Dynamic Ranking** - Adjust hand rankings based on position (front/middle/back)

**Metrics to Collect:**
- Average royalties per experiment
- Foul rate (arrangement validity)
- Execution speed (ms)
- Variance in royalty outcomes

**Success Criteria:** Top 3 strategies achieve >10pp improvement over baseline

---

### Category 2: Arrangement Selection (75 experiments)
Test different strategies for choosing which cards go to front/middle/back

**Hypothesis:** Better arrangement logic → Fewer fouls + more winning combos → Higher score

**Experiments:**
1. **Greedy Best Back** - Always put strongest 5 in back
2. **Balanced Distribution** - Spread strength across positions
3. **Foul Avoidance First** - Prioritize valid arrangements over raw score
4. **Pair Splitting** - Separate pairs strategically
5. **High Card Protection** - Keep high cards in back to protect them
6. **Flush Chasing** - Try to make flushes in higher-value positions
7. **Straight Building** - Prioritize sequential cards in middle/back
8. **Weakness Hiding** - Put weakest hand in front, strongest in back
9. **Counter Play** - Assume opponent strength and block accordingly
10. **Multi-Objective Optimization** - Balance royalties + validity + shape diversity

**Metrics to Collect:**
- Best arrangement score (sum of position strengths)
- Foul avoidance rate
- Arrangement consistency (same cards, different orders)
- Royalty distribution across positions

**Success Criteria:** Top strategy achieves <1% foul rate with >15 avg royalties

---

### Category 3: Optimization Algorithms (50 experiments)
Test computational approaches to finding optimal arrangements

**Hypothesis:** Smarter search strategy → Find better arrangements → Higher scores

**Experiments:**
1. **Greedy Enumeration** - Try top N back hands, top M middle hands (current)
2. **Simulated Annealing** - Gradual search with randomization
3. **Genetic Algorithm** - Mutation + crossover of good arrangements
4. **Branch & Bound** - Prune bad branches early
5. **A* Search** - Use heuristics to guide search
6. **Beam Search** - Keep top K candidates at each step
7. **Neighborhood Search** - Start with good arrangement, swap cards
8. **Exhaustive (Capped)** - Try all combinations up to limit
9. **Random Sampling** - Sample random arrangements and pick best
10. **Hybrid Approach** - Combine multiple strategies

**Metrics to Collect:**
- Execution time (ms)
- Quality of result (royalties, validity)
- Candidates generated
- Computational efficiency (score per ms)

**Success Criteria:** Algorithm finds >90% of optimal solution in <100ms

---

### Category 4: Tuning Parameters (50 experiments)
Optimize the hyperparameters that control algorithm behavior

**Hypothesis:** Right parameter values → Better exploration-exploitation tradeoff → Best results

**Experiments:**
- `backsCap` (20-80): How many back hands to explore
- `middlesCap` (10-50): How many middle hands per back
- `foulPenalty` (50-200): Penalty for invalid arrangements
- `nonFoulBonus` (0-30): Bonus for valid arrangements
- `shapeBonusWeight` (0.5-2.0): How much to reward shape diversity
- `k` (1-20): How many final candidates to return

**Metrics to Collect:**
- Convergence speed
- Solution quality
- Parameter sensitivity
- Tradeoffs (speed vs quality)

**Success Criteria:** Find parameter set that optimizes for speed without losing quality

---

### Category 5: Edge Case Handling (25 experiments)
Test behavior on unusual card distributions

**Hypothesis:** Robust handling of edge cases → Reliable performance across all hands

**Test Cases:**
1. All high cards (A, K, Q, J, T only)
2. All low cards (2, 3, 4, 5, 6 only)
3. Three-of-a-kind distributions
4. Mono-suit distributions
5. Perfect straights
6. Pairs + kickers
7. Balanced random hands
8. Cards designed to create fouls
9. Cards with maximum royalty potential
10. Cards with no valid non-foul arrangements

**Metrics to Collect:**
- Success rate (produces valid arrangement)
- Royalty outcomes
- Error handling quality
- Edge case detection

**Success Criteria:** 100% valid arrangements on all edge cases

---

## Experiment Execution Plan

### Phase 1: Foundation (Experiments 1-50)
**Timeline:** Week 1
**Focus:** Hand ranking strategies
**Jules Tasks:** Generate 50 variants, test each with 100 random hands
**Metrics:** Collect royalty distributions, identify top 5 strategies

### Phase 2: Arrangement Logic (Experiments 51-125)
**Timeline:** Week 2
**Focus:** Selection strategies + algorithm variants
**Jules Tasks:** Generate 75 variants, test with 150 hands each
**Metrics:** Foul rate, royalty outcomes, speed benchmarks

### Phase 3: Optimization (Experiments 126-175)
**Timeline:** Week 3
**Focus:** Parameter tuning for top strategies
**Jules Tasks:** Grid search top 50 parameter combinations
**Metrics:** Pareto frontier (quality vs speed)

### Phase 4: Validation (Experiments 176-250)
**Timeline:** Week 4
**Focus:** Edge cases + final integration
**Jules Tasks:** Test on edge cases, production validation
**Metrics:** Reliability, performance under load

---

## Jules Bot Configuration

### Issue Template for Each Experiment
```
Title: [EXPERIMENT] Category - Strategy Name (#EXP-001)
Labels: jules, optimization, bsx, priority:P0

**Experiment:** Hand Ranking - Standard Poker Classifications
**Category:** Category 1: Hand Ranking Strategies
**Hypothesis:** Traditional poker hand rankings maximize royalty potential
**Implementation:** Use bsx.js handRank5() and handRank3() as-is
**Success Metric:** >12 avg royalties, <2% foul rate

**Test Plan:**
1. Generate 100 random 13-card hands
2. Run optimizer with this strategy
3. Collect metrics (royalties, fouls, time)
4. Compare to baseline greedy approach
5. Calculate effect size (improvement over baseline)

**Automated Validation:**
- [ ] Code compiles without errors
- [ ] All 100 test hands produce valid arrangements
- [ ] Execution time < 500ms per hand
- [ ] Zero security vulnerabilities
- [ ] Results logged to /tmp/experiment-EXP-001.json

**Success Criteria:**
- Effect size > 0 (no regression)
- Foul rate < 5%
- Execution < 100ms per hand

automationMode: AUTO_CREATE_PR
```

### Metrics Dashboard
Each experiment produces:
```json
{
  "experimentId": "EXP-001",
  "category": "Hand Ranking",
  "strategy": "Standard Poker",
  "timestamp": "2025-11-08T12:00:00Z",
  "results": {
    "testsRun": 100,
    "avgRoyalties": 14.2,
    "maxRoyalties": 35,
    "minRoyalties": 2,
    "foulRate": 0.02,
    "avgExecutionMs": 45,
    "effectSizeVsBaseline": 0.18
  },
  "status": "KEEP" | "INTEGRATE" | "OMIT",
  "nativeNetProfit": 0.92
}
```

---

## Integration Workflow

### Step 1: Run Experiment
Jules Bot generates code variant and PR with test results

### Step 2: Validate Results
Automated gates check:
- Zero-Regression Gate: Does new approach perform >= baseline?
- Material Improvement Gate: Does new approach improve by >5pp?

### Step 3: Classify Outcome
- **KEEP** (NNP ≥ 0.70): Deploy to production, strengthen
- **INTEGRATE** (NNP 0.40-0.69): Keep for further testing
- **OMIT** (NNP < 0.40): Archive, extract learning

### Step 4: Update Best Strategy
Top 10 experiments feed into improved `bsxOptimizer.ts`

---

## Expected Results

**Baseline (Current Greedy):**
- Avg Royalties: 12pp
- Foul Rate: 3%
- Speed: 45ms per hand
- ROI Estimate: -87.42%

**Target (After 250 Experiments):**
- Avg Royalties: 18-22pp (+50-83% improvement)
- Foul Rate: <1%
- Speed: <100ms per hand
- ROI Estimate: -70% to -65% (5-20pp improvement)

---

## Authority & Compliance

- **Framework:** SOP v25.1 - AiDSM (NNP + F2S2 + H0M)
- **Autonomy:** Jules Bot runs all 250 experiments automatically
- **Guardrails:** Zero-regression gates block regressions
- **Transparency:** All results posted to Team Bus #525
- **Human Decision:** User approves deployment of "KEEP" strategies

---

## Next Steps

1. **Approve Experiment Plan:** User confirms framework
2. **Initialize Jules:** Create first 50 experiment issues with labels
3. **Monitor Progress:** Weekly summaries of experiment results
4. **Integrate Winners:** Deploy top strategies to production
5. **Measure Impact:** Track ROI improvement in production

---

**Ready to start? Run:**
```bash
/bus "Initialize Jules Bot BSX experiments - 250 tasks ready for autonomous optimization"
```
