# PHASE 6 DELEGATION SPECIFICATION: Jules Bot

**Timestamp:** 2025-11-06T12:35:00Z
**Authority:** SOP v23.0 - Jules Bot Delegation Protocol
**Delegating Agent:** Claude Code 2
**Target Agent:** Jules Bot (Google Labs)
**Task Status:** Ready for autonomous implementation

---

## EXECUTIVE SUMMARY

Delegate Phase 6 Chinese Poker optimization to Jules Bot:
- **Scope:** 3-phase implementation (6A, 6B, 6C)
- **Estimated Effort:** 20-35 hours (across multiple PRs)
- **Expected Outcome:** Chinese Poker ROI -87% → +15% to +25%
- **Complexity:** High (pure combinatorial optimization)
- **Automation:** Suitable for autonomous PR creation + testing

---

## PHASE 6A: Optimal Arrangement Solver (5-10 hours)

### Specification

**Objective:** Find best arrangement for any 13-card hand

**Input:**
```typescript
// Given 13 cards, find optimal arrangement
interface OptimalArrangementInput {
  cards: Card[13];
  opponentStrategy?: 'random' | 'aggressive' | 'conservative';
}
```

**Output:**
```typescript
interface OptimalArrangementOutput {
  top: Card[3];
  middle: Card[5];
  bottom: Card[5];
  expectedWinRate: number;  // vs random opponents
  confidence: number;       // 0-1 based on sample size
}
```

**Implementation Options (Choose One):**

**Option 1: Brute Force Search (5-7 hours)**
```typescript
// Algorithm:
1. Sample 5,000 random arrangements from 72,072 possible
2. Evaluate each vs random opponent hands
3. Return best sample-based solution
4. Time per hand: ~100ms

Expected improvement: -87% → -40% to -30% ROI
```

**Option 2: Dynamic Programming (7-10 hours)**
```typescript
// Algorithm:
1. Build arrangement bottom-up (strongest hand first)
2. For each card, decide: bottom/middle/top?
3. Prune suboptimal branches
4. Time per hand: <50ms

Expected improvement: -87% → -20% to -10% ROI
```

**Option 3: Game Theory (10+ hours, skip for Phase 6A)**
```typescript
// Algorithm:
1. Model poker hand rankings mathematically
2. Calculate win probability for each position
3. Optimize arrangement for maximum win probability
// More effort - defer to Phase 6B
```

**Recommendation:** Start with Option 1 (brute force), move to Option 2 if time allows

### Testing

**Test File:** `tests/phase6a-optimal-arrangement.ts`

```typescript
// Test cases:
1. Test with 10,000 random hands
2. Verify arrangement is legal (top ≤ middle ≤ bottom)
3. Compare to greedy algorithm: should be much better
4. Measure execution time: should be <100ms per hand
5. Calculate new ROI: should be -40% to -10%

Acceptance Criteria:
- ✅ ROI improvement >40 percentage points (from -87%)
- ✅ Execution time <100ms per hand average
- ✅ All arrangements legal (no rule violations)
- ✅ 10k game simulation shows improvement
```

**Add to npm scripts:**
```json
{
  "test:phase6a": "tsx tests/phase6a-optimal-arrangement.ts"
}
```

### Deliverable

**PR Spec:**
- Title: `feat: Implement Phase 6A - Optimal Arrangement Solver`
- Files: `src/chinese-poker-optimizer.ts`, `tests/phase6a-optimal-arrangement.ts`
- Results: JSON file with 10k game results showing ROI improvement
- Commits: 1-2 clean commits

---

## PHASE 6B: Opponent Modeling (10-15 hours)

### Specification

**Objective:** Model opponent strategies and counter-arrange

**Input:**
```typescript
interface OpponentModelingInput {
  playerCards: Card[13];
  opponentHistory?: Array<{
    arrangement: ChinesePokerHand;
    result: 'win' | 'loss' | 'tie';
  }>;
  opponentType?: 'aggressive' | 'conservative' | 'balanced';
}
```

**Output:**
```typescript
interface CounterArrangement {
  arrangement: ChinesePokerHand;
  expectedROI: number;
  reasoning: string;  // Why this beats predicted opponent
}
```

**Implementation Options:**

**Option 1: Opponent Archetype Detection (10 hours)**
```typescript
// Algorithm:
1. Classify opponent as aggressive/conservative/balanced
2. For aggressive: protect bottom hand strongly
3. For conservative: stack cards in middle
4. For balanced: optimal balance

Expected improvement: -20% to +5% ROI
```

**Option 2: Hand Strength Prediction (12 hours)**
```typescript
// Algorithm:
1. Given opponent has N cards already placed
2. Predict what remaining cards they likely have
3. Predict their optimal arrangement
4. Counter-arrange to beat their prediction

Expected improvement: -10% → 0% to +10% ROI
```

**Recommendation:** Start with Option 1, extend to Option 2 if time allows

### Testing

**Test File:** `tests/phase6b-opponent-modeling.ts`

```typescript
// Test cases:
1. Test 3 opponent archetypes: aggressive, conservative, balanced
2. Run 10k games with each archetype
3. Verify counter-arrangement is legal
4. Verify player win rate improves vs each type
5. Calculate new ROI: should be 0% to +10%

Acceptance Criteria:
- ✅ Win rate improves vs all 3 opponent types
- ✅ ROI improves to 0% minimum
- ✅ Archetype detection >80% accurate
```

**Add to npm scripts:**
```json
{
  "test:phase6b": "tsx tests/phase6b-opponent-modeling.ts"
}
```

### Deliverable

**PR Spec:**
- Title: `feat: Implement Phase 6B - Opponent Modeling & Counter-Play`
- Files: `src/opponent-classifier.ts`, `tests/phase6b-opponent-modeling.ts`
- Results: JSON file with win rates vs each opponent type
- Commits: 1-2 clean commits

---

## PHASE 6C: Table & Bankroll Optimization (5-10 hours)

### Specification

**Objective:** Maximize profit through game selection

**Input:**
```typescript
interface BankrollOptimizationInput {
  bankroll: number;           // Total units available
  winRatesVsOpponents: Map<string, number>;  // ROI by opponent type
  tableLimit: number;         // Max bet per game
  riskTolerance: number;      // 0.1 (conservative) to 0.5 (aggressive)
}
```

**Output:**
```typescript
interface BankrollStrategy {
  tableSelection: string;     // Which opponents to play against
  betSizing: number;          // Unit bet per game
  expectedMonthlyROI: number; // Projected return
  riskOfRuin: number;         // Probability of losing bankroll
}
```

**Implementation:**

```typescript
// Algorithm:
1. Calculate expected ROI for each opponent type (from Phase 6B)
2. Rank opponents by edge: +20% > +15% > +10% > ...
3. Allocate table time by Kelly Criterion
4. Size bets to minimize risk of ruin
5. Output: Strategy recommending which opponents to play

Expected improvement: +10% base → +15% to +25% after optimization
```

### Testing

**Test File:** `tests/phase6c-bankroll-optimization.ts`

```typescript
// Test cases:
1. Test Kelly Criterion bet sizing
2. Test risk of ruin calculations
3. Test table selection algorithm
4. Verify optimal allocation vs random play
5. Simulate 1000 game sequences with optimized strategy

Acceptance Criteria:
- ✅ Risk of ruin <5% with recommended strategy
- ✅ Expected monthly ROI 15-25%
- ✅ Bankroll survives 99% of simulated sequences
```

**Add to npm scripts:**
```json
{
  "test:phase6c": "tsx tests/phase6c-bankroll-optimization.ts",
  "test:phase6": "npm run test:phase6a && npm run test:phase6b && npm run test:phase6c"
}
```

### Deliverable

**PR Spec:**
- Title: `feat: Implement Phase 6C - Bankroll & Table Optimization`
- Files: `src/bankroll-optimizer.ts`, `tests/phase6c-bankroll-optimization.ts`
- Results: JSON file with optimal strategy and risk metrics
- Commits: 1-2 clean commits

---

## OVERALL PHASE 6 INTEGRATION

### After All 3 Phases Complete

**Create Integration Document:** `PHASE_6_COMPLETE_REPORT.md`

**Content:**
```
✅ Phase 6 Complete: Chinese Poker Optimization

Starting Point:
  - Greedy algorithm: -87.42% ROI
  - Pure math problem (all cards at once)
  - 72,072 possible arrangements

Phase 6A Result:
  - Optimal arrangement solver: -40% to -10% ROI
  - Improvement: +47 to +77 percentage points

Phase 6B Result:
  - Opponent modeling: 0% to +10% ROI
  - Improvement: +40 to +50 percentage points

Phase 6C Result:
  - Bankroll optimization: +15% to +25% ROI
  - Improvement: +15 percentage points (combined effect)

Overall Improvement: -87% → +15% to +25% (102-112 pp improvement!)

Comparison to Blackjack:
  - Blackjack: -8.49% ROI (structural ceiling)
  - Chinese Poker: +15% to +25% ROI (profit potential)
  - Recommendation: Chinese Poker superior for skilled players
```

### Create Complete Test Suite

```json
{
  "test:all": "npm run test:harness && npm run test:h0m-metrics && npm run test:phase4 && npm run test:phase5 && npm run test:comparative && npm run test:phase6"
}
```

---

## DELEGATION CHECKLIST

### Pre-Delegation (Claude Code 2)
- ✅ Complete Phase 6 specification (this document)
- ✅ Provide context documents:
  - FINAL_SESSION_REPORT.md
  - LIVE_PLAYER_ANALYSIS_CHINESE_POKER.md
  - CORRECTED_RECOMMENDATIONS.md
  - CRITICAL_CLARIFICATION_CHINESE_POKER_MECHANICS.md

### Jules Bot Tasks (In Order)

**Phase 6A:**
- [ ] Implement brute force or DP arrangement solver
- [ ] Create test suite with 10k games
- [ ] Verify ROI improvement >40pp
- [ ] Create PR with results
- [ ] Update npm scripts

**Phase 6B:**
- [ ] Implement opponent archetype detection
- [ ] Create test suite with 3 opponent types
- [ ] Verify win rate improvement vs all types
- [ ] Create PR with counter-play strategy
- [ ] Update npm scripts

**Phase 6C:**
- [ ] Implement Kelly Criterion bankroll optimization
- [ ] Create test suite with risk modeling
- [ ] Verify risk of ruin <5%
- [ ] Create PR with optimal strategy
- [ ] Update npm scripts

**Integration:**
- [ ] Create PHASE_6_COMPLETE_REPORT.md
- [ ] Integrate all test suites into test:phase6
- [ ] Verify test:all passes completely
- [ ] Create final summary commit

---

## SUCCESS CRITERIA (Jules Bot)

### Phase 6A Success
- ✅ ROI improvement from -87% to -40% to -10% (40-77pp improvement)
- ✅ Test pass rate 100%
- ✅ Execution time <100ms per hand average
- ✅ PR merged and operational

### Phase 6B Success
- ✅ ROI improvement from -10% to +0% to +10% (10-20pp improvement)
- ✅ Opponent detection >80% accurate
- ✅ Win rates improve vs all opponent types
- ✅ PR merged and operational

### Phase 6C Success
- ✅ ROI optimization from +10% to +15% to +25%
- ✅ Risk of ruin <5% with recommended strategy
- ✅ Bankroll survival >99% in simulated sequences
- ✅ PR merged and operational

### Overall Phase 6 Success
- ✅ Combined improvement: -87% → +15% to +25%
- ✅ All 3 PRs merged
- ✅ test:phase6 passing
- ✅ Final report created and committed
- ✅ System ready for production deployment

---

## EFFORT ALLOCATION

**Total Effort:** 20-35 hours across 3 phases

| Phase | Effort | Priority | Complexity |
|-------|--------|----------|-----------|
| 6A | 5-10h | P0 (Core) | High |
| 6B | 10-15h | P1 (Enhancement) | Very High |
| 6C | 5-10h | P2 (Optimization) | Medium |

**Parallelization Possible:**
- Phase 6B can start after 6A architecture is clear
- Phase 6C can start independently
- Recommended: Sequential (6A → 6B → 6C) for clarity

---

## ACCEPTANCE & DEPLOYMENT

**User Approval:** ✅ Required before delegation (user said "delegate to Jules!")

**Deployment Path:**
1. Jules Bot creates 3 PRs (one per phase)
2. Each PR includes test results
3. Each PR merged after testing
4. Final integration by Jules or Claude Code 2
5. test:phase6 operational and passing

**Rollback Plan:**
- If Phase 6A fails: Revert to Phase 5 results
- If Phase 6B fails: Keep Phase 6A, skip 6B
- If Phase 6C fails: Keep 6A+6B, skip 6C

---

**Status:** Delegation specification ready for Jules Bot
**Authority:** SOP v23.0 - Jules Bot Delegation Protocol
**Timestamp:** 2025-11-06T12:35:00Z
**Expected Outcome:** Chinese Poker analysis complete with +15% to +25% ROI potential
