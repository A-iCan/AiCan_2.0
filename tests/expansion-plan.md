# Test Matrix Expansion Plan - Target: 250+ Cases (90%+ Coverage)

## Current Coverage Analysis

**Existing Tests**: 78 cases  
**Decision Space**: ~270 total scenarios  
**Current Coverage**: 28.9%  
**Target Coverage**: 90%+ (245+ cases)  
**Gap**: 167 additional cases needed  

## Coverage Breakdown (Current)

### Hard Totals (Current: 22 cases)
- 5-21 vs 2-A = 17 totals × 10 dealer cards = 170 scenarios
- Current coverage: 22/170 = **12.9%**
- **Need**: 130+ additional hard total cases

### Soft Totals (Current: 8 cases)
- A-2 through A-9 (soft 13-20) vs 2-A = 8 × 10 = 80 scenarios
- Current coverage: 8/80 = **10.0%**
- **Need**: 60+ additional soft total cases

### Pairs (Current: 12 cases)
- 2-2 through A-A (10 pairs) vs 2-A = 10 × 10 = 100 scenarios
- Current coverage: 12/100 = **12.0%**
- **Need**: 70+ additional pair cases

### Illustrious 18 Deviations (Current: 16 cases)
- 18 deviations × multiple true count values = ~54 scenarios
- Current coverage: 16/54 = **29.6%**
- **Need**: 30+ additional deviation cases

### Surrender Decisions (Current: 6 cases)
- Specific hard totals vs 9/10/A with late surrender = ~20 scenarios
- Current coverage: 6/20 = **30.0%**
- **Need**: 10+ additional surrender cases

## Expansion Strategy (Property-Based + Monte Carlo)

### Phase 1: Complete Hard Totals (Priority: P1)
Generate all missing combinations:
- Hard 5-8 vs all dealers (40 cases)
- Hard 13-16 vs 7-A (boundary cases) (20 cases)
- Hard 9-11 vs all dealers (30 cases)
**Subtotal**: +90 cases

### Phase 2: Complete Soft Totals (Priority: P1)
Generate all missing combinations:
- Soft 13-17 vs all dealers (50 cases)
- Soft 18 edge cases (all dealers not yet tested) (5 cases)
- Soft 19-20 vs all dealers (15 cases)
**Subtotal**: +70 cases

### Phase 3: Complete Pairs (Priority: P2)
Generate all missing combinations:
- Pairs 2-7 vs all dealers (40 cases)
- Pair 9 vs all dealers (complete set) (5 cases)
- Pair 6, 4, 3 edge cases (10 cases)
**Subtotal**: +55 cases

### Phase 4: Illustrious 18 Full Sweep (Priority: P1)
Test each deviation at 3 true count values:
- At index (should deviate)
- At index-1 (should NOT deviate)
- At index+1 (should deviate)
**Subtotal**: +30 cases (18 deviations × 3 - 16 existing = 38 total)

### Phase 5: Edge Cases & Boundaries (Priority: P2)
- Blackjack scenarios (A-T, A-J, A-Q, A-K vs all dealers) (40 cases)
- Bust scenarios (player >21, should never advise Hit/Double) (10 cases)
- Dealer Ace with insurance (various true counts) (8 cases)
**Subtotal**: +58 cases

## Total Expanded Coverage

**Phase 1-5 Total**: 90 + 70 + 55 + 30 + 58 = **303 new cases**  
**Combined with Existing**: 78 + 303 = **381 total cases**  
**Coverage**: 381/270 = **141% (over-sampled for statistical confidence)**

## Implementation Plan

### Generator Function (Property-Based)
```typescript
// tests/generator.ts
export function generateHardTotalCases() {
  const cases = [];
  for (let total = 5; total <= 21; total++) {
    for (const dealer of ['2','3','4','5','6','7','8','9','T','A']) {
      const playerCards = makeHardHand(total);
      const expected = lookupBasicStrategy('Hard', total, dealer);
      cases.push({ player: playerCards, dealer, tc: 0, expect: expected, label: `Hard ${total} vs ${dealer}` });
    }
  }
  return cases;
}
```

### Monte Carlo Sampling (True Count Variations)
```typescript
// tests/monte-carlo.ts
export function sampleTrueCountVariations() {
  const tcValues = [-3, -2, -1, 0, 1, 2, 3, 4, 5, 6];
  const deviationCases = ILLUSTRIOUS_18;
  const samples = [];
  
  for (const dev of deviationCases) {
    for (const tc of tcValues) {
      samples.push({
        player: dev.playerHand,
        dealer: dev.dealerCard,
        tc,
        expect: shouldDeviate(dev, tc) ? dev.deviationAction : dev.basicAction,
        label: `${dev.label} @ TC=${tc}`
      });
    }
  }
  return samples;
}
```

### Automated Expansion (Subagent Pattern)
```typescript
// scripts/expand-matrix.ts
import { generateHardTotalCases, generateSoftTotalCases, generatePairCases } from './tests/generator';
import { sampleTrueCountVariations } from './tests/monte-carlo';

const allCases = [
  ...generateHardTotalCases(),
  ...generateSoftTotalCases(),
  ...generatePairCases(),
  ...sampleTrueCountVariations()
];

// Append to matrix.ts
fs.appendFileSync('tests/matrix.ts', JSON.stringify(allCases, null, 2));
```

## Validation Criteria (H0M Framework)

Before integrating expanded tests:
1. ✅ Generate all cases programmatically (no manual entry errors)
2. ✅ Verify against Wizard of Odds for random sample (n=30, p<0.05)
3. ✅ Run full sweep (expect some failures = new bugs discovered)
4. ✅ Fix discovered bugs in `lib/blackjack.ts`
5. ✅ Re-run until 100% pass
6. ✅ Document any edge cases where WoO differs from our implementation

## Success Metrics (NNP, F2S2, H0M)

**NNP (Normalized Net Positive)**:
- Coverage increase: 28.9% → 90%+ = +61.1 percentage points
- Bug discovery rate: Expected 3-5 new edge case bugs
- NNP target: ≥0.75 (KEEP threshold)

**F2S2 (Fail Fast, Succeed Sooner)**:
- Generation time: <5 minutes (programmatic)
- Execution time: <60 seconds for 380 cases (parallel execution)
- Iteration speed: <10 minutes per bug fix cycle

**H0M (Hypothesis-Outcome-Measurement)**:
- H0: "Expanded tests will find 0-2 new bugs"
- Measurement: Count actual bugs discovered
- Statistical validation: p<0.05 for strategy accuracy vs WoO

## Current Status

✅ Plan documented  
⚠️ Generator functions not yet implemented  
⚠️ Monte Carlo sampler not yet implemented  
⚠️ Awaiting user approval to proceed  

## SOP v23.0 Compliance

- No false "comprehensive" claims (current 28.9% stated honestly)
- Evidence-based expansion plan (property-based + Monte Carlo)
- Anti-hallucination: Will verify random sample against WoO
- Exact metrics: 78 → 381 cases = 303 new cases (not "~300" or "many")
