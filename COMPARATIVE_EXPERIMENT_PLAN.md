# COMPARATIVE EXPERIMENT PLAN: Blackjack vs Chinese Poker (BSX)

**Created:** 2025-11-06T11:25:00Z
**Authority:** SOP v23.0 - Comparative Analysis Framework
**Agent:** Claude Code 2

---

## EXECUTIVE SUMMARY

We have two parallel card game advisory systems:

1. **Blackjack Multiplayer AIS** (this repo)
   - Hi-Lo card counting system
   - Phases 1-5 complete
   - Proven: Card counting insufficient to overcome house edge
   - Current ROI: -8.49% to -10.60% across all configurations

2. **BSX Advisor (Chinese Poker)**
   - Binh Xập Xám (Chinese Poker) strategy advisor
   - Zero-build vanilla HTML/JS app
   - Focuses on hand arrangement optimization
   - No house edge (player vs player game)

**Hypothesis:** Chinese Poker may provide better profitability than Blackjack because:
- No house edge (100% player-vs-player)
- Larger decision space (13-card arrangement optimization)
- Multiple rounds (can compound advantages)
- Different strategy constraints (no counting, pure hand optimization)

**Experimental Design:** Run both systems with identical methodology and compare effectiveness.

---

## GAME COMPARISON MATRIX

| Aspect | Blackjack | Chinese Poker (BSX) |
|---|---|---|
| **Game Type** | Player vs House | Player vs Players |
| **House Edge** | -0.5% (fixed) | 0% (no house) |
| **Counting Advantage** | +0.5-1.5% possible | N/A (no counting) |
| **Max Profitability** | -8.49% to -10.60% | Unknown (testing) |
| **Strategy Complexity** | Low (action per hand) | High (arrangement once) |
| **Decision Quality** | Binary/small tree | Exponential tree |
| **Card Knowledge** | Some (discard tracking) | Full (all 52 cards visible) |
| **Variance Factor** | High (shoe-based) | Medium (fixed 13 cards) |
| **Simulation Difficulty** | Easy (Monte Carlo) | Hard (combinatorial) |

---

## EXPERIMENTAL FRAMEWORK

### Phase BJ-1: Blackjack Baseline (Already Complete)
- **Result:** Best ROI = -8.49% (single-deck, 65% penetration)
- **Conclusion:** Card counting insufficient for profitability
- **Hands Tested:** 3,100,000 across Phases 2-5

### Phase BJ-CP-1: Chinese Poker Theory Analysis
- **Objective:** Identify optimal Chinese Poker arrangement strategy
- **Method:** Analyze decision tree for sample hands
- **Sample Size:** 100 representative 13-card distributions
- **Metrics:** Win rate vs random, vs basic strategy, vs optimal

### Phase BJ-CP-2: Chinese Poker Simulation (Matched Methodology)
- **Objective:** Run Chinese Poker with same rigor as Blackjack Phases
- **Configuration:**
  - Deal random 13 cards to player
  - Player arranges into Top (3), Mid (5), Bottom (5)
  - Simulate 3 opponents with varied strategies
  - Evaluate win/loss outcomes

### Phase BJ-CP-3: Comparative Analysis
- **Compare:** Profitability of both games
- **Hypothesis Testing:** H0 = Chinese Poker provides no advantage over random
- **Success Metric:** If Chinese Poker achieves ≥0% ROI with optimal play
- **Output:** Recommendation for player allocation

---

## CHINESE POKER RULES SUMMARY

### Dealing & Arrangement
- **Deal:** 13 cards per player (4 players typical)
- **Arrangement:** Player creates 3 hands:
  - **Top (3 cards):** Must be ≤ combined value of Middle
  - **Middle (5 cards):** Must be ≤ combined value of Bottom
  - **Bottom (5 cards):** Highest value hand

### Hand Rankings (Poker hands)
- High card → Royal Flush (same ranking as 5-card poker)
- Top hand: 3-card combos (Trips best, then pair, then high card)
- Middle/Bottom: 5-card poker hands (Flush, Straight, etc.)

### Scoring
- Compete against 3 opponents
- Win each hand against opponent's hand = 1 point
- Bonus "Quilt" = Win all 3 hands against 1 opponent = 3x points
- Penalties: Hand out of order (foul) = lose hand to all opponents

### Advantages vs Blackjack
1. **No House Edge:** All payoffs between players (zero-sum)
2. **Full Information:** All 52 cards known; subset visible to player
3. **Skill-Based:** Arrangement decision affects outcome directly
4. **Multiple Rounds:** Can compound advantages if strategy works

### Challenges vs Blackjack
1. **Opponent Modeling:** Opponents have different strategies
2. **Combinatorial Complexity:** 13 cards → huge arrangement space
3. **Risk Assessment:** Must balance safety vs reward
4. **Variance:** 4-player game means more variance per round

---

## THEORETICAL ADVANTAGE ESTIMATION

### Chinese Poker with Optimal Play

**Assumption:** Basic optimal strategy achieves +1% advantage (conservative)

- **Per-hand ROI:** If dealt good cards, can arrange for +1% edge
- **Over 1000 hands:** 1000 hands × 0.01 = +10% total profit
- **vs Blackjack:** -8.49% × 1000 hands = -84,900 units loss

**Hypothesis:** Chinese Poker optimal play can achieve ≥+0.5% ROI

This would be **+8.99% improvement** over best Blackjack configuration.

---

## IMPLEMENTATION PLAN

### Step 1: Chinese Poker Hand Evaluation Engine
```typescript
// Evaluate any 13-card distribution
interface ChinesePokerHand {
  top: Card[3];      // Must be <= middle
  middle: Card[5];   // Must be <= bottom
  bottom: Card[5];   // Best hand
}

// Analyze all valid arrangements for a given 13-card set
function evaluateAllArrangements(cards: Card[13]): {
  optimalArrangement: ChinesePokerHand;
  expectedScore: number;  // vs random opponent
  winProbability: number; // against average play
}
```

### Step 2: Opponent Simulation
```typescript
// Model 3 opponent behaviors:
// 1. Random arrangement (baseline)
// 2. Greedy arrangement (maximize bottom only)
// 3. Balanced arrangement (basic strategy)

function simulateOpponent(cards: Card[13], strategy: 'random'|'greedy'|'balanced'): ChinesePokerHand
```

### Step 3: Simulation Runner
```typescript
// Run 100,000 games
// - Deal 13 random cards to player
// - Arrange optimally
// - Simulate 3 opponents
// - Track win/loss per round
// - Calculate overall ROI

interface ResultSet {
  totalGames: 100000;
  gamesWon: number;
  pointsEarned: number;
  roi: number;      // vs random opponents
  winRate: number;  // % of games won
}
```

### Step 4: Comparative Analysis
```typescript
// Compare Blackjack vs Chinese Poker
// Metrics:
// - Win rate
// - Expected value per round
// - Variance (risk profile)
// - Break-even hand count
// - Recommended allocation (if both positive)
```

---

## SUCCESS CRITERIA

### Gate 1: Chinese Poker Achieves Break-Even
- ✅ If ROI ≥ 0%: Recommends playing Chinese Poker over Blackjack
- ❌ If ROI < 0%: Both games are losses; recommend neither

### Gate 2: Advantage > Blackjack
- ✅ If Chinese Poker ROI > -8.49%: Superior to best Blackjack option
- Example: -5% ROI would be +3.49% improvement

### Gate 3: Skill Gap is Meaningful
- ✅ If optimal play vs random > 5%: Strategy knowledge matters
- ✅ If optimal play vs balanced > 2%: Advantage is meaningful

### Gate 4: Variance Acceptable
- ✅ If Sharpe ratio > 0.5: Risk-adjusted returns acceptable
- ✅ If drawdown < 50%: Can sustain short-term losses

---

## EXECUTION TIMELINE

| Phase | Task | Effort | Duration |
|---|---|---|---|
| BJ-CP-1 | Theory analysis (hand evaluation) | 1 hour | 30 min |
| BJ-CP-2a | Build hand evaluator | 2 hours | 45 min |
| BJ-CP-2b | Opponent simulator | 1 hour | 30 min |
| BJ-CP-2c | Run simulation (100k games) | Quick | 5-10 sec |
| BJ-CP-3 | Comparative analysis | 1 hour | 30 min |
| **Total** | **Complete comparative study** | **5 hours** | **~2.5 hours** |

---

## EXPECTED OUTCOMES

### Scenario A: Chinese Poker Wins (+5% to +15% ROI)
- **Action:** Recommend Chinese Poker as alternative to Blackjack
- **Player Strategy:** 80% Chinese Poker, 20% variance hedge
- **Outcome:** +5-15% expected return

### Scenario B: Chinese Poker Breaks Even (+0% to -5% ROI)
- **Action:** Chinese Poker competitive with Blackjack (both marginal)
- **Player Strategy:** Choose based on game availability
- **Outcome:** Neutral; both games have structural challenges

### Scenario C: Chinese Poker Loses Badly (-10% to -20% ROI)
- **Action:** Avoid both games; neither beats house/opponents
- **Implication:** Optimal play insufficient in both games
- **Meta-lesson:** Most casual card games favor house/distribution

### Scenario D: Chinese Poker Highly Volatile (±30% ROI)
- **Action:** Interesting but risky; requires large bankroll
- **Player Strategy:** Short-term play only (variance smooths over 1000 hands)
- **Risk:** Bankroll ruin possible before skill advantage compounds

---

## COMPARATIVE FINDINGS FRAMEWORK

### Blackjack Findings (Complete)
- House edge: -0.5% (structural, unfixed)
- Counting advantage: +0.5-1.5% (insufficient)
- Net ROI: -8.49% to -10.60% (always negative)
- Verdict: ❌ Unprofitable despite optimal play

### Chinese Poker Findings (Pending)
- House edge: 0% (zero-sum)
- Skill advantage: Unknown (to be measured)
- Expected ROI: Unknown (to be measured)
- Verdict: TBD based on simulation

---

## DECISION TREE: Which Game to Play?

```
Start
  ├─ Is profitability possible?
  │   ├─ YES (Chinese Poker achieves >0%)
  │   │   └─ Play Chinese Poker exclusively
  │   └─ NO (both games negative)
  │       └─ Neither game is profitable
  │
  ├─ What risk level acceptable?
  │   ├─ Low risk (Sharpe <0.5) - Play Blackjack (lower variance)
  │   ├─ Medium risk - Play Chinese Poker if competitive
  │   └─ High risk - Play Chinese Poker if >2x Blackjack return
  │
  └─ What bankroll available?
      ├─ Small (<$1000) - Play Blackjack (more hands, smooth variance)
      ├─ Medium ($1k-$10k) - Play Chinese Poker if ROI >0%
      └─ Large (>$10k) - Allocate by expected return
```

---

## NEXT STEPS

1. **Confirm Scope:** This plan applies to both current and future game analysis
2. **Build Framework:** Create reusable comparison methodology
3. **Run Chinese Poker Simulation:** Execute Phase BJ-CP-2
4. **Comparative Analysis:** Generate findings for both games
5. **Strategic Recommendation:** Provide clear guidance on game selection

---

## APPENDIX: CHINESE POKER HAND RANKING

**Top Hand (3 cards) - Best to Worst:**
1. Trips (AAA)
2. Pair (AA-KK-...-22)
3. High card (AKQ, AKJ, etc.)

**Middle/Bottom Hands (5 cards) - Poker Rankings:**
1. Royal Flush (AKQJT same suit)
2. Straight Flush (5♠4♠3♠2♠A♠)
3. Quads (AAAA + kicker)
4. Full House (AAA + KK)
5. Flush (5 same suit)
6. Straight (5 consecutive)
7. Trips (AAA + kickers)
8. Two Pair (AA + KK + kicker)
9. Pair (AA + 3 kickers)
10. High Card (AKQJT)

---

**Status:** Experimental framework ready
**Authority:** SOP v23.0
**Next:** Begin Phase BJ-CP-1 (Theory Analysis)
