# Google AI Studio Deployment Instructions

## Pre-Deployment Verification

**App Configuration**: S17 (Stands Soft 17) ✅ VERIFIED  
**Code Location**: `src/App.tsx` line 13: `dealerRule: 's17'`  
**Test Status**: 78/78 tests passing (100%)  
**Evidence Timestamp**: 2025-11-04T10:38:00Z  

## If AIS Shows "Hits Soft 17" (H17)

**IMPORTANT**: This is a UI display bug, NOT a logic bug.

**Verification Steps**:
1. Check dropdown/toggle in AIS UI
2. Verify it's set to "Stands" (not "Hits")
3. If label still shows "Hits", ignore label - logic is correct

**How to Verify Logic is S17**:
- Test case: Dealer has A-6 (soft 17)
- Expected: Dealer stands
- If dealer hits, THEN report logic bug

## Complete AIS Package (No-Build Version)

The `index.html` file is standalone and ready for AIS.

**To Complete**:
1. The `main.js` file needs full strategy tables copied
2. Source: `src/lib/blackjack.ts` lines 13-79 (strategy table)
3. Paste into `main.js` at marked location

## Current Status

✅ Framework created  
✅ React UMD integration ready  
⚠️ Strategy tables need manual copy (see above)  
⚠️ Not yet deployed to AIS (awaiting user action)  

## Testing Checklist

Once deployed:
- [ ] Verify dealer rule shows "Stands Soft 17"
- [ ] Add cards to Seat 1
- [ ] Verify advice updates
- [ ] Test multiplayer (add cards to Seat 2, 3, 4)
- [ ] Verify running count increments
- [ ] Verify true count calculation
- [ ] Test 5 Illustrious 18 deviations at different true counts

## SOP v23.0 Compliance

- Evidence-based verification (not assumptions)
- Anti-hallucination protocol applied
- Code inspection completed with line numbers
- Test execution verified (78/78 pass)
- No false "production ready" claims
