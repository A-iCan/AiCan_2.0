# CHINESE POKER RULES: Complete Reference for Jules Bot

**Authority:** Binh Xập Xám (Vietnamese Chinese Poker) Rules
**Purpose:** Ensure correct game implementation in Phase 6
**Critical For:** Arrangement validation, scoring, and optimal strategy

---

## GAME OVERVIEW

### Basic Setup
- **Players:** 3-4 players (our simulation uses 4)
- **Deck:** Standard 52-card deck (13 ranks × 4 suits)
- **Deal:** 13 cards per player
- **Game Duration:** Single hand (all cards dealt at once)
- **Decision Timing:** All arrangements made simultaneously before any reveals

### Objective
**Arrange 13 cards into 3 poker hands to beat opponents' hands**

---

## HAND STRUCTURE (CRITICAL!)

### Three Hands per Player

Each player arranges 13 cards into exactly 3 hands:

```
┌─────────────────────────────────────────┐
│ TOP HAND (3 cards)                      │
│ - Must be ≤ Middle Hand strength        │
│ - Usually weakest of 3 hands            │
└─────────────────────────────────────────┘
        ↓ Must be weaker
┌─────────────────────────────────────────┐
│ MIDDLE HAND (5 cards)                   │
│ - Must be ≤ Bottom Hand strength        │
│ - Standard poker hand (5-card ranking)  │
└─────────────────────────────────────────┘
        ↓ Must be weaker
┌─────────────────────────────────────────┐
│ BOTTOM HAND (5 cards)                   │
│ - Must be strongest of the 3            │
│ - Standard poker hand (5-card ranking)  │
└─────────────────────────────────────────┘
```

**CRITICAL RULE:** `top_strength ≤ middle_strength ≤ bottom_strength`

If this rule is violated → **Hand is "FOULED"** → Automatic loss to all opponents

---

## HAND RANKINGS (ESSENTIAL!)

### TOP HAND (3 cards only)

Ranked from **BEST to WORST:**

```
1. TRIPS (Three of a Kind)
   Examples: AAA, KKK, 222
   Ranking: Based on rank (AAA > KKK > QQQ > ... > 222)

2. PAIR (Two cards same rank)
   Examples: AA, KK, 33
   Ranking: By pair rank (AA > KK > ... > 22)
   Tiebreaker: By third card (AKQ > AKJ, etc.)

3. HIGH CARD (No pair, no trips)
   Examples: AKQ, AKJ, AK2
   Ranking: By highest card (AKQ > AKJ > AK2, etc.)
   Full order: A > K > Q > J > T > 9 > 8 > 7 > 6 > 5 > 4 > 3 > 2
```

**Scoring for Top Hand (3 cards):**
```typescript
// Implementation guide
function scoreTopHand(cards: Card[3]): number {
  const ranks = cards.map(c => getRankValue(c)).sort((a,b) => b-a);

  // TRIPS: rank 30,000 + highest_rank
  if (ranks[0] === ranks[1] && ranks[1] === ranks[2]) {
    return 30000 + ranks[0];
  }

  // PAIR: rank 20,000 + pair_rank + kicker
  if (ranks[0] === ranks[1]) {
    return 20000 + ranks[0] * 100 + ranks[2];
  }
  if (ranks[1] === ranks[2]) {
    return 20000 + ranks[1] * 100 + ranks[0];
  }

  // HIGH CARD: rank 10,000 + top_card
  return 10000 + ranks[0] * 100 + ranks[1] * 10 + ranks[2];
}
```

---

### MIDDLE & BOTTOM HANDS (5 cards each)

**Standard Poker Rankings** (from BEST to WORST):

```
1. ROYAL FLUSH
   Example: A♠ K♠ Q♠ J♠ T♠
   Definition: 10-J-Q-K-A, all same suit

2. STRAIGHT FLUSH
   Example: 9♥ 8♥ 7♥ 6♥ 5♥
   Definition: 5 consecutive cards, all same suit
   Note: Ace can be high (AKQJT) or low (5432A only)

3. FOUR OF A KIND (QUADS)
   Example: AAAA + K
   Definition: 4 cards same rank

4. FULL HOUSE
   Example: AAA + KK
   Definition: 3 of a kind + pair

5. FLUSH
   Example: A♠ K♠ J♠ 9♠ 5♠
   Definition: 5 cards same suit (not consecutive)
   Tiebreaker: By highest card in hand (A > K > Q > ... > 2)

6. STRAIGHT
   Example: 9-8-7-6-5
   Definition: 5 consecutive cards
   Note: Ace can be high (AKQJT) or low (5432A)
   Straight ranking: AKQJT (royal high) > ... > 5432A (wheel low)

7. THREE OF A KIND (TRIPS)
   Example: KKK + AQ
   Definition: 3 cards same rank

8. TWO PAIR
   Example: AA + KK + Q
   Definition: 2 pairs
   Tiebreaker: Higher pair, then lower pair, then kicker

9. PAIR
   Example: AA + KQJ
   Definition: 2 cards same rank
   Tiebreaker: Pair rank, then kickers in order

10. HIGH CARD
    Example: AKQJT (no pairs, no straight, no flush)
    Definition: Highest cards only
    Ranking: AKQJT > AKQJ9 > ... > 54322
```

**Scoring for 5-card hands (Middle/Bottom):**
```typescript
// Implementation guide
function score5CardHand(cards: Card[5]): number {
  const ranks = cards.map(c => getRankValue(c));
  const rankCounts = countRanks(ranks);
  const counts = Object.values(rankCounts).sort((a,b) => b-a);

  // Check for each ranking, return score
  if (isRoyalFlush(cards)) return 1000000; // Highest
  if (isStraightFlush(cards)) return 900000;
  if (counts[0] === 4) return 800000; // Quads
  if (counts[0] === 3 && counts[1] === 2) return 700000; // Full house
  if (isFlush(cards)) return 600000;
  if (isStraight(cards)) return 500000;
  if (counts[0] === 3) return 400000; // Trips
  if (counts[0] === 2 && counts[1] === 2) return 300000; // Two pair
  if (counts[0] === 2) return 200000; // Pair
  return 100000 + highCardValue(cards); // High card
}
```

---

## SCORING SYSTEM (How to Win)

### Per-Hand Comparison

**For each of the 3 hand positions, compare player vs each opponent:**

```
Example: Player A vs Opponent B

Position: TOP (3-card hands)
  Player A: K♠ Q♠ J♠ (high card KQJ)
  Opponent B: 2♠ 3♠ 4♠ (high card 432)
  → Player A wins this position (KQJ > 432)

Position: MIDDLE (5-card hands)
  Player A: K♠ Q♠ J♠ T♠ 9♠ (straight: KQJT9)
  Opponent B: A♦ A♣ 2♥ 2♠ 3♣ (two pair: AA22)
  → Player A wins (straight > two pair)

Position: BOTTOM (5-card hands)
  Player A: A♠ A♦ A♣ K♠ Q♣ (trips: AAA)
  Opponent B: K♠ K♦ K♣ Q♠ J♣ (trips: KKK)
  → Player A wins (AAA > KKK)

Result: Player A wins 3/3 positions vs Opponent B
```

### Points Award

**Simple Version (What We Use):**
```
Per opponent comparison:
- If you win position: +1 point
- If you tie position: 0 points
- If you lose position: -1 point

Example:
  vs Opponent 1: Win top, lose middle, win bottom = +1 point
  vs Opponent 2: Win all 3 = +3 points
  vs Opponent 3: Tie all 3 = 0 points
  Total: +4 points from this hand
```

**Advanced Version (Bonus System - Optional for Phase 6):**
```
"QUILT" or "SCOOP" bonus:
- If you win all 3 positions vs same opponent: 3x point multiplier
- Example: Win top, middle, bottom vs Opponent 1 = 3 points (not 1)

"BOMB" penalty (if hand fouled):
- If arrangement violates top ≤ middle ≤ bottom rule
- Automatic loss to all opponents on all positions
```

---

## FOULED HAND RULE (CRITICAL!)

### What Causes a Foul

**Arrangement violates ordering constraint:**
```
FOUL if: top_strength > middle_strength
FOUL if: middle_strength > bottom_strength

Examples of FOUL hands:
  ❌ Top: AAA, Middle: KK88, Bottom: QQ
     (top too strong, violates constraint)

  ❌ Top: KQJ, Middle: AKQ, Bottom: AK2
     (middle > bottom, violates constraint)
```

### Penalty for Foul

**Automatic loss on all 3 positions to all opponents:**
```
If player fouls hand:
- vs Opponent 1: lose top, lose middle, lose bottom = -3 points
- vs Opponent 2: lose top, lose middle, lose bottom = -3 points
- vs Opponent 3: lose top, lose middle, lose bottom = -3 points
Total: -9 points (catastrophic!)
```

**Implementation Critical Point:**
```typescript
// MUST validate every arrangement before scoring!
function validateArrangement(hand: ChinesePokerHand): boolean {
  const topScore = evaluateTopHand(hand.top);
  const midScore = evaluate5CardHand(hand.middle);
  const botScore = evaluate5CardHand(hand.bottom);

  // CRITICAL: Must return false if any constraint violated
  return topScore <= midScore && midScore <= botScore;
}

// If validation fails → FOUL → return -3 points per opponent
```

---

## EDGE CASES & SPECIAL RULES

### Ace Handling

**Ace has DUAL rank (High and Low):**

| Context | Value |
|---------|-------|
| In Straight AKQJT (royal) | Rank 14 (highest) |
| In Straight 5432A (wheel) | Rank 1 (lowest) |
| In Pair AA | Rank 14 (always high) |
| In Flush A♠ K♠ Q♠ J♠ 9♠ | Rank 14 (highest card) |

**Implementation:**
```typescript
// Ace can be high (14) or low (1) in straights ONLY
function isStraight(cards: Card[5]): boolean {
  let ranks = cards.map(c => getRankValue(c)).sort((a,b) => a-b);

  // Check normal straight (5678...)
  if (ranks[4] - ranks[0] === 4) return true;

  // Check wheel (5432A)
  if (ranks[0] === 2 && ranks[4] === 14) {
    ranks[4] = 1; // Treat ace as 1
    return ranks[4] - ranks[0] === 3;
  }

  return false;
}
```

### Suit Ranking (Usually Not Needed)

**In standard poker, suits DON'T rank.** If two hands tie:
- Different suits: Still a TIE (no ranking between same-rank hands)
- Example: A♠A♦ ties A♣A♥ (both pairs of aces)

**However:** In some house rules, suit rank is used as tiebreaker:
```
Suit order: ♠ (spades) > ♥ (hearts) > ♦ (diamonds) > ♣ (clubs)
```

**Our implementation:** Don't use suit ranking (ties break in favor of human)

### Multiple Suits in Flush

**Flush requires 5 cards, all SAME suit:**
```
Valid flush: 5 cards all ♠
Invalid: 4♠ + 1♥ (NOT a flush)

For 13-card hands, multiple suits present:
- Can make at most 1-2 flushes (depending on suit distribution)
- Arrangement must choose which suits to use
```

---

## PRACTICAL ARRANGEMENT EXAMPLES

### Example 1: Hand with Potential

**Cards:** A♠ K♦ Q♣ J♠ T♥ 9♠ 8♦ 7♣ 6♠ 5♦ 4♠ 3♣ 2♠

**Best Arrangement:**
```
TOP: 9♠ 8♦ 7♣
  → High card 987 (score: ~10987)

MIDDLE: A♠ K♦ Q♣ J♠ T♥
  → Straight AKQJT (score: 1000000) ✅ BEST

BOTTOM: 6♠ 5♦ 4♠ 3♣ 2♠
  → Straight 6543A (Wheel straight) (score: 500000) ✅ GOOD

Validation: 10987 < 1000000 < 500000
  ⚠️ FOUL! Middle > Bottom!

Better Arrangement:**
```
TOP: 3♣ 2♠ A♠
  → High card 3A2 (score: ~10302)

MIDDLE: 9♠ 8♦ 7♣ 6♠ 5♦
  → Straight 9876A (Wheel) (score: 500000)

BOTTOM: A♠ K♦ Q♣ J♠ T♥
  → Straight AKQJT (score: 1000000)

Validation: 10302 < 500000 < 1000000 ✅ VALID!
```

### Example 2: Identifying Trips

**Cards:** 5♠ 5♦ 5♣ 9♠ 8♦ 7♣ 6♠ 4♦ 4♣ 4♠ 3♣ 2♠ A♥

**Best Arrangement:**
```
TOP: 4♠ 4♦ 2♠
  → Pair (44) (score: 20400)

MIDDLE: 5♠ 5♦ 5♣ 9♠ 8♦
  → Trips AAA (score: 400000) ✅

BOTTOM: 7♣ 6♠ 4♣ 3♣ A♥
  → High card (score: ~100763)

Validation: 20400 < 400000... but 400000 > 100763 ⚠️ FOUL!

Better Arrangement:**
```
TOP: 4♠ 4♦ 2♠
  → Pair (44)

MIDDLE: 7♣ 6♠ 4♣ 3♣ A♥
  → High card 7643A

BOTTOM: 5♠ 5♦ 5♣ 9♠ 8♦
  → Trips (555)

Validation: 20400 < 100000 < 400000 ✅ VALID!
```

---

## CRITICAL IMPLEMENTATION NOTES FOR JULES

### 1. Validation is Non-Negotiable
```typescript
// EVERY arrangement must be validated
// Fouled hands are catastrophic (-3 points per opponent)
// This is the #1 reason for algorithm failure
if (!validateArrangement(hand)) {
  return -3 * numberOfOpponents; // Instant loss
}
```

### 2. Top Hand is Different
```typescript
// Top hand uses 3-card poker rankings (different from 5-card poker)
// TRIPS (3 of a kind) > PAIR > HIGH CARD
// This is the only 3-card position in the game
```

### 3. Arrangement is Once and Final
```typescript
// All 13 cards arranged before ANY comparison
// No play-by-play adjustments
// No sequential decisions
// This is pure combinatorial optimization!
```

### 4. Score Calculation is Simple
```typescript
// For each opponent:
//   For each position (top, middle, bottom):
//     if you win position: +1 point
//     if you lose position: -1 point
// Total: sum of all points
```

### 5. Greedy Algorithm Fails Because
```typescript
// Greedy places: lowest 3 in top, next 5 in middle, highest 5 in bottom
// Problem: Doesn't consider hand synergies
// Example: Places A♠K♠Q♠ in top (flush?), but it's weak for top position
// Real strategy: Build bottom first (strongest), middle next, top last
```

---

## TESTING CHECKLIST FOR JULES

### Before Phase 6A Submission

- [ ] Validate top hand scoring (trips > pair > high card)
- [ ] Validate 5-card hand scoring (royal flush > ... > high card)
- [ ] Test validation function (rejects fouls, accepts valid)
- [ ] Test score calculation (per-opponent comparison)
- [ ] Test 10 example hands manually, verify arrangement logic
- [ ] Run 10k game simulation, verify no crashes
- [ ] Compare to greedy: should beat it significantly

### Before Phase 6B Submission

- [ ] Validate opponent detection (aggressive/conservative/balanced)
- [ ] Test counter-arrangement vs each type
- [ ] Verify hand validation still works
- [ ] Run 10k games per opponent type
- [ ] Compare win rates: should improve vs all types

### Before Phase 6C Submission

- [ ] Validate Kelly Criterion bet sizing
- [ ] Test bankroll survival (>99% survive 1000 hands)
- [ ] Test risk of ruin calculation (<5% target)
- [ ] Verify all previous tests still pass

---

## REFERENCE DOCUMENTS FOR JULES

**Read These First:**
1. FINAL_SESSION_REPORT.md (overview)
2. LIVE_PLAYER_ANALYSIS_CHINESE_POKER.md (context)
3. CRITICAL_CLARIFICATION_CHINESE_POKER_MECHANICS.md (game mechanics)
4. PHASE_6_DELEGATION_SPEC.md (this document's companion)

**Then Proceed With:**
5. CHINESE_POKER_RULES_FOR_JULES.md (THIS DOCUMENT)
6. Implement Phase 6A, 6B, 6C in sequence

---

**Status:** Rules complete and documented for Jules Bot
**Authority:** SOP v23.0 - Jules Bot Delegation Protocol
**Critical:** Validation and foul-handling are success/failure factors
**Timestamp:** 2025-11-06T12:40:00Z
