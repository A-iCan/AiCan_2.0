# KIO Analysis: GG Research Integration into BSX App
## Keep, Integrate, Omit - Strategic Refactoring Plan

**Date:** 2025-11-08  
**Correlation ID:** `gg-bsx-kio-analysis-20251108-001`  
**Authority:** SOP v25.0  
**Research Source:** GG (Google Ultra) Deep Analysis  
**Current Implementation:** BSX API v1.0.0

---

## Executive Summary

**Current State:** BSX app has solid foundation (foul-proof enumeration, hand evaluators, royalty calculation) but lacks the mathematical rigor and strategic heuristics required for world-class solver performance.

**Integration Priority:** P1 (High-value work, maximizes $260/mo Jules subscription ROI)

**Estimated Effort:** 2-3 days (research integration + testing + validation)

---

## ✅ KEEP (Already Implemented Correctly)

### 1. Foul-Proof Enumeration ✅
**Current:** `src/core/enumerate.ts` - `enumerateLegalSplits()`
- ✅ Filters all fouls during enumeration (Back ≥ Middle ≥ Front)
- ✅ Pruning logic prevents invalid combinations
- ✅ Returns only legal splits (72,072 max combinations)

**GG Research Alignment:** ✅ Perfect match
- GG's "Core Constraint" requirement fully satisfied
- `is_valid_arrangement(back, middle, front)` logic exists in `compareLane()`

**Action:** **KEEP AS-IS** - No changes needed

---

### 2. Hand Evaluators ✅
**Current:** `src/core/score.ts` - `rank5()`, `rank3()`, `compareLane()`
- ✅ Complete 5-card evaluator (high → straight flush)
- ✅ Complete 3-card evaluator (high, pair, three)
- ✅ Handles A-2-3-4-5 (wheel) straight correctly
- ✅ Complete tie-breaking logic

**GG Research Alignment:** ✅ Perfect match
- 3-card Front rankings: Three > Pair > High Card ✅
- 5-card rankings match standard poker hierarchy ✅

**Action:** **KEEP AS-IS** - No changes needed

---

### 3. Royalty Calculation ✅
**Current:** `src/core/score.ts` - `royaltyFor()`
- ✅ Front: Pair of Aces (1), Three of a Kind (3)
- ✅ Middle/Back: Flush (2), Straight (4), Full House (6), Four (10), Straight Flush (15), Royal Flush (25)

**GG Research Alignment:** ✅ Perfect match
- Royalty values match GG's research exactly

**Action:** **KEEP AS-IS** - No changes needed

---

## 🔄 INTEGRATE (Critical Missing Components)

### 1. E+ Expected Value Formula ⚠️ **CRITICAL MISSING**

**GG Research Requirement:**
```
E+ = p_f + p_m + p_b + p_f*p_m + p_f*p_b + p_m*p_b - 2*p_f*p_m*p_b
```

**Current Implementation:** `src/core/ev.ts` - `evAgainstPool()`
- ❌ Uses simplified Monte Carlo (random outcomes)
- ❌ Does NOT use E+ formula
- ❌ Does NOT estimate p_f, p_m, p_b probabilities
- ❌ Placeholder implementation: `return Math.random() * 10 - 5`

**Integration Required:**
1. **Add probability estimation function:**
   ```typescript
   function estimateWinProbability(
     hand: Card[],
     lane: "front"|"middle"|"back",
     rank: HandRank
   ): number {
     // Use GG's percentile benchmarks to estimate p_f, p_m, p_b
     // Map hand rank to percentile, convert to probability
   }
   ```

2. **Replace EV calculation with E+ formula:**
   ```typescript
   function calculateEPlus(
     p_f: number,
     p_m: number,
     p_b: number
   ): number {
     return p_f + p_m + p_b 
          + p_f*p_m + p_f*p_b + p_m*p_b 
          - 2*p_f*p_m*p_b;
   }
   ```

3. **Update `evAgainstPool()` to:**
   - Estimate p_f, p_m, p_b for each arrangement
   - Calculate E+ using formula
   - Factor in royalties
   - Return total EV (E+ + royalties)

**Priority:** P0 (Core solver logic)

**Files to Modify:**
- `src/core/ev.ts` - Replace placeholder with E+ formula
- `src/core/score.ts` - Add `estimateWinProbability()` function

---

### 2. Statistical Percentile Benchmarks ⚠️ **CRITICAL MISSING**

**GG Research Requirement:**
Percentile table mapping hand ranks to win probabilities:
- 80%: Front `Q-Q-x`, Middle Straight, Back Full House
- 70%: Front `8-8-x`, Middle Three, Back Flush
- 60%: Front `5-5-x`, Middle Two Pair, Back Straight
- 50%: Front `A-K-Q`, Middle Two Pair, Back Two Pair
- 40%: Front `A-Q-x`, Middle Two Pair, Back Pair
- 20%: Front `K-J-x`, Middle Pair, Back High Card

**Current Implementation:**
- ❌ No percentile benchmarks exist
- ❌ No probability estimation based on hand strength
- ❌ EV calculation cannot estimate p_f, p_m, p_b

**Integration Required:**
1. **Create percentile lookup table:**
   ```typescript
   // src/core/percentiles.ts
   export const PERCENTILE_BENCHMARKS = {
     front: {
       "Q-Q-x": 0.80,
       "8-8-x": 0.70,
       "5-5-x": 0.60,
       "A-K-Q": 0.50,
       "A-Q-x": 0.40,
       "K-J-x": 0.20
     },
     middle: {
       "straight": 0.80,
       "three": 0.70,
       "two-pair-high": 0.60,
       "two-pair-mid": 0.50,
       "two-pair-low": 0.40,
       "pair": 0.20
     },
     back: {
       "fullhouse": 0.80,
       "flush": 0.70,
       "straight": 0.60,
       "two-pair": 0.50,
       "pair": 0.40,
       "high": 0.20
     }
   };
   ```

2. **Add hand-to-percentile mapping function:**
   ```typescript
   function mapHandToPercentile(
     hand: Card[],
     lane: "front"|"middle"|"back",
     rank: HandRank
   ): number {
     // Match hand rank to percentile benchmark
     // Return probability estimate (p_f, p_m, or p_b)
   }
   ```

**Priority:** P0 (Required for E+ formula)

**Files to Create:**
- `src/core/percentiles.ts` - Percentile benchmarks and mapping logic

---

### 3. Strategic Heuristics ⚠️ **PARTIALLY MISSING**

**GG Research Requirements:**
1. **Anchor the Back:** Start with strongest valid back hand
2. **Balance the Hands:** Avoid "over-setting" back if it weakens front/middle
3. **Split Pairs Dilemma:** Split pairs vs stack pairs (most cases: split)
4. **Value the Front:** Prioritize strong front hands (high p_f, protects against scoop)

**Current Implementation:** `src/services/arranger.ts`
- ⚠️ Has basic heuristics (strongest 5 to back, pair-front if available)
- ❌ Does NOT implement "split pairs" logic
- ❌ Does NOT implement "balance hands" logic
- ❌ Does NOT prioritize front hand strength

**Integration Required:**
1. **Add "Split Pairs" heuristic:**
   ```typescript
   function shouldSplitPairs(pairs: Card[][]): boolean {
     // GG Research: "In most cases, it is correct to split the pairs"
     // Logic: Split if it allows balanced arrangement
     // Example: A-A, K-K, 8-8, 5-5 → Front: 8-8-A, Middle: K-K-J-3-2, Back: A-A-5-5-4
   }
   ```

2. **Add "Balance Hands" heuristic:**
   ```typescript
   function isBalancedArrangement(
     front: Card[],
     middle: Card[],
     back: Card[]
   ): boolean {
     // Check if arrangement balances strength across all three hands
     // Prevents "over-setting" back hand
     // Ensures scoop possibility (all three hands competitive)
   }
   ```

3. **Add "Value Front" heuristic:**
   ```typescript
   function prioritizeFrontStrength(
     candidates: Arrangement[]
   ): Arrangement[] {
     // Sort by front hand strength (p_f)
     // Prioritize arrangements with strong front (protects against scoop)
     // Example: Front: K-K-Q is more valuable than Front: A-K-Q
   }
   ```

**Priority:** P1 (Strategic optimization)

**Files to Modify:**
- `src/services/arranger.ts` - Add strategic heuristics
- `src/core/ev.ts` - Factor heuristics into EV calculation

---

### 4. Scoop Probability Estimation ⚠️ **MISSING**

**GG Research Requirement:**
- Scoop = win all three hands (worth 6 points total: 1+1+1+3 bonus)
- Surrender threshold: P(scoop) ≥ 40% (EV < -3)
- Bottom 6.7% of hands should be surrendered

**Current Implementation:**
- ❌ No scoop probability calculation
- ❌ No surrender threshold logic
- ❌ No "bottom 6.7%" identification

**Integration Required:**
1. **Add scoop probability calculation:**
   ```typescript
   function estimateScoopProbability(
     p_f: number,
     p_m: number,
     p_b: number
   ): number {
     // P(scoop) = p_f * p_m * p_b
     return p_f * p_m * p_b;
   }
   ```

2. **Add surrender threshold check:**
   ```typescript
   function shouldSurrender(
     p_f: number,
     p_m: number,
     p_b: number
   ): boolean {
     const scoopProb = estimateScoopProbability(p_f, p_m, p_b);
     const ev = calculateEPlus(p_f, p_m, p_b);
     // Surrender if P(scoop) ≥ 40% AND EV < -3
     return scoopProb >= 0.40 && ev < -3;
   }
   ```

3. **Add bottom percentile identification:**
   ```typescript
   function isBottomHand(
     arrangement: Arrangement,
     percentile: number
   ): boolean {
     // Identify if hand is in bottom 6.7% (percentile < 0.067)
     return percentile < 0.067;
   }
   ```

**Priority:** P1 (Strategic decision-making)

**Files to Create:**
- `src/core/scoop.ts` - Scoop probability and surrender logic

---

## ❌ OMIT (Remove or Deprecate)

### 1. Placeholder EV Simulation ❌
**Current:** `src/core/ev.ts` - `simulateGame()`
- ❌ Returns random values: `Math.random() * 10 - 5`
- ❌ No actual game simulation
- ❌ Misleading function name

**Action:** **REPLACE** with E+ formula implementation (see Integration #1)

---

### 2. Simplified Monte Carlo ❌
**Current:** `src/lib/ev.ts` - `runMonteCarlo()`
- ❌ Placeholder implementation
- ❌ Does not use E+ formula
- ❌ Does not estimate probabilities

**Action:** **REPLACE** with E+ formula + percentile-based probability estimation

---

### 3. Redundant Foul Checks ⚠️
**Current:** Multiple `isFoul()` functions across codebase
- `src/lib/poker.ts` - `isFoul()`
- `src/services/handValidation.ts` - `isFoul()`
- `src/core/enumerate.ts` - Inline foul check

**Action:** **CONSOLIDATE** to single source of truth:
- Keep: `src/core/enumerate.ts` inline check (most efficient)
- Deprecate: Other `isFoul()` functions (keep for backward compatibility, mark as deprecated)

---

## 📊 Integration Roadmap

### Phase 1: Core EV Formula (P0 - 1 day)
1. ✅ Create `src/core/percentiles.ts` with GG's percentile benchmarks
2. ✅ Add `estimateWinProbability()` function
3. ✅ Implement E+ formula in `src/core/ev.ts`
4. ✅ Replace placeholder `evAgainstPool()` with E+ calculation
5. ✅ Add unit tests for E+ formula

### Phase 2: Strategic Heuristics (P1 - 1 day)
1. ✅ Implement "Split Pairs" heuristic
2. ✅ Implement "Balance Hands" heuristic
3. ✅ Implement "Value Front" heuristic
4. ✅ Integrate heuristics into `arranger.ts`
5. ✅ Add integration tests

### Phase 3: Scoop & Surrender (P1 - 0.5 days)
1. ✅ Add scoop probability calculation
2. ✅ Add surrender threshold logic
3. ✅ Add bottom percentile identification
4. ✅ Update API response to include scoop probability
5. ✅ Add tests

### Phase 4: Testing & Validation (P1 - 0.5 days)
1. ✅ End-to-end tests with known hands
2. ✅ Validate against GG's research examples
3. ✅ Performance testing (latency guards)
4. ✅ Statistical validation (n≥300 samples)

---

## 🎯 Success Criteria

**Integration Complete When:**
- ✅ E+ formula implemented and tested
- ✅ Percentile benchmarks integrated
- ✅ Strategic heuristics operational
- ✅ Scoop probability calculated
- ✅ Surrender threshold functional
- ✅ All tests passing (unit + integration)
- ✅ Latency guards respected (<300ms deterministic, <1.5s EV)

**Validation:**
- ✅ Compare solver output against GG's research examples
- ✅ Verify E+ formula matches expected values
- ✅ Confirm strategic heuristics improve EV

---

## 📝 Notes

**GG Research Sources:**
- [Paul Hankin's Blog](https://blog.paulhankin.net/chinesepoker/) - E+ formula
- [Primedope](https://www.primedope.com/chinese-poker-rules-strategy-tips/) - Percentile benchmarks
- [Pokerfuse](https://pokerfuse.com/learn-poker/how-to-play/chinese-poker/) - Royalty values

**Current Implementation Status:**
- ✅ Foundation: Solid (foul-proof, evaluators, royalties)
- ⚠️ EV Calculation: Placeholder (needs E+ formula)
- ⚠️ Strategic Logic: Basic (needs GG's heuristics)
- ❌ Statistical Benchmarks: Missing (needs percentile table)

**Next Steps:**
1. Review this KIO analysis with team
2. Prioritize Phase 1 (E+ formula) as P0
3. Begin implementation per roadmap
4. Post STATUS updates to Team Bus per SOP v25.0

---

**Status:** ✅ KIO Analysis Complete  
**Ready for:** Implementation per roadmap  
**Correlation ID:** `gg-bsx-kio-analysis-20251108-001`

