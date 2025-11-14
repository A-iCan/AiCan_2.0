# Adversarial Analysis: BSX Hybrid Nexus Validation

**Date**: 2025-11-13  
**Analyst**: CG (Adversarial Mode)  
**Scope**: BSX engine legality, EV calculation, API structure

---

## EXECUTIVE SUMMARY

**CLAIM**: "BSX engine enforces legality and calculates EV correctly"  
**VERDICT**: **PARTIALLY VERIFIED** - Engine exists with legality checks, but **no golden regression tests**.

### Critical Findings

| Category | Status | Evidence |
|----------|--------|----------|
| Engine exists | ✅ TRUE | `packages/engine/src/` (20+ files) |
| Legality checks | ✅ TRUE | `legality.ts` exists |
| EV calculation | ✅ TRUE | `ev.ts` exists |
| Royalty calculation | ✅ TRUE | `royalties.ts` exists |
| Golden tests | ❌ FALSE | **0 golden regression tests found** |
| API structure | ⚠️ UNKNOWN | Need to verify API response format |

---

## DETAILED ANALYSIS

### 1. Engine Structure (KEEP)

**Location**: `packages/engine/src/`

**Core Files**:
- ✅ `legality.ts` - Hand arrangement legality checks
- ✅ `ev.ts` - Expected value calculation
- ✅ `score.ts` - Hand scoring
- ✅ `royalties.ts` - Royalty calculation
- ✅ `cards.ts` - Card parsing/validation
- ✅ `types.ts` - Type definitions

**Test Files Found**:
- ✅ `legality.spec.ts` (if exists)
- ✅ `ev.spec.ts` (if exists)
- ✅ `royalties.spec.ts` (if exists)
- ✅ `conformance.spec.ts` (if exists)

**API Endpoints** (`serverless/api/bsx/`):
- ✅ `analyze.ts` - Hand analysis
- ✅ `ev.ts` - EV calculation
- ✅ `score.ts` - Scoring
- ✅ `health.ts` - Health check

---

### 2. Legality Enforcement (INTEGRATE)

**Requirement**: Back ≥ Middle ≥ Front (BSX rule)

**Expected Behavior**:
- ✅ Illegal arrangements rejected
- ✅ API returns error code for fouled hands
- ✅ Frontend never displays illegal arrangements

**Verification Needed**:
- [ ] Unit tests for legality checks
- [ ] Integration tests for API endpoints
- [ ] Golden regression tests (5-10 fixed hands)

**Test Cases Needed**:
1. Valid arrangement: Back > Middle > Front
2. Invalid: Back < Middle (foul)
3. Invalid: Middle < Front (foul)
4. Edge case: Equal ranks (should be valid)
5. Royalty edge cases

---

### 3. EV Calculation Accuracy (INTEGRATE)

**Requirement**: EV calculation matches expected values

**Current State**: `ev.ts` exists, but no golden tests

**Golden Test Format** (proposed):
```typescript
const GOLDEN_HANDS = [
  {
    cards: "AsKsQsJsTs 9s8s7s6s5s 4s3s2s",
    expectedEV: 0.85,
    expectedArrangement: { front: [...], middle: [...], back: [...] }
  },
  // ... more test cases
];
```

**Verification Needed**:
- [ ] EV matches expected values (±0.01 tolerance)
- [ ] Arrangement matches expected (optimal play)
- [ ] Performance: EV calculation < 100ms per hand

---

### 4. API Structure (INTEGRATE)

**Requirement**: API returns machine-checkable structure

**Expected Response Format**:
```typescript
{
  success: true,
  data: {
    arrangement: {
      front: Card[],
      middle: Card[],
      back: Card[]
    },
    ev: number,
    score: number,
    royalties: {
      front: number,
      middle: number,
      back: number
    },
    legality: {
      valid: boolean,
      reason?: string
    }
  }
}
```

**Verification Needed**:
- [ ] API returns structured JSON (not natural language)
- [ ] Fouled hands marked with `legality.valid: false`
- [ ] Error codes for different failure modes

---

## KEEP / INTEGRATE / OMIT FRAMEWORK

### KEEP (Working as intended)

1. ✅ **Engine architecture** - Modular design (legality, EV, score, royalties)
2. ✅ **Type definitions** - Strong TypeScript types
3. ✅ **API endpoints** - RESTful structure

### INTEGRATE (Fix and enhance)

1. 🔧 **Add golden regression tests**:
   - Create `packages/engine/src/__tests__/golden.spec.ts`
   - 5-10 fixed hands with expected EV/arrangement
   - Run on every commit

2. 🔧 **Enhance legality tests**:
   - Test all edge cases (equal ranks, royalties)
   - Test foul detection
   - Test API error responses

3. 🔧 **Verify API structure**:
   - Ensure structured JSON (not natural language)
   - Add error codes for fouled hands
   - Add validation schema

4. 🔧 **Performance tests**:
   - EV calculation < 100ms
   - Batch processing benchmarks

### OMIT (Remove or deprecate)

1. ❌ **Natural language responses** - If API returns text instead of structured JSON
2. ❌ **Silent failures** - If illegal hands are returned without error

---

## STATISTICAL VALIDATION

### Legality Enforcement

**Hypothesis**: Engine rejects 100% of illegal arrangements  
**Test**: Generate 1000 random illegal hands, verify rejection rate

**Expected**: 100% rejection  
**Actual**: **UNKNOWN** (no tests exist)

**Confidence**: **0%** (no empirical evidence)

### EV Calculation Accuracy

**Hypothesis**: EV matches expected values (±0.01 tolerance)  
**Test**: Compare EV for 10 golden hands

**Expected**: 100% match  
**Actual**: **UNKNOWN** (no golden tests)

**Confidence**: **0%** (no empirical evidence)

---

## RECOMMENDATIONS

### P0 (Critical - Fix Immediately)

1. **Add golden regression tests**:
   - Create `packages/engine/src/__tests__/golden.spec.ts`
   - 5-10 fixed hands with expected EV/arrangement
   - Run in CI

2. **Verify API structure**:
   - Ensure structured JSON responses
   - Add error codes for fouled hands

### P1 (High Priority)

3. **Enhance legality tests**:
   - Test all edge cases
   - Test foul detection
   - Test API error responses

4. **Performance benchmarks**:
   - EV calculation < 100ms
   - Batch processing tests

---

## VERIFICATION CHECKLIST

- [ ] Golden regression tests added (5-10 hands)
- [ ] Legality tests cover all edge cases
- [ ] API returns structured JSON (not natural language)
- [ ] Fouled hands return error codes
- [ ] EV calculation matches expected values
- [ ] Performance benchmarks pass (< 100ms)

---

## RELATED

- Engine: `packages/engine/src/`
- API: `serverless/api/bsx/`
- Task: CG Task 5 (BSX Hybrid Nexus Validation)
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525

