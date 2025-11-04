# Test Conflict Analysis

## CONFLICTING EXPECTATIONS

**Test Suite A (harness.ts / matrix.ts)** - Original Cursor 2 baseline:
- Hard 15 vs 10 @ TC=0 with Late Surrender → Expects: SURRENDER
- Hard 10 vs T @ TC=0 → Expects: HIT

**Test Suite B (scientific-verification.ts)** - Claude Code 2:
- Hard 15 vs 10 @ TC=0 with Late Surrender → Expects: HIT
- Hard 10 vs T @ TC=0 → Expects: DOUBLE

**Canonical S17 Basic Strategy (Wizard of Odds)**:
- Hard 15 vs 10 WITH Late Surrender = SURRENDER ✅ (Test A correct)
- Hard 10 vs T (dealer 10) = HIT ✅ (Test A correct)

**Conclusion**: Baseline tests (Test A) are CORRECT  
**Action**: Update scientific-verification.ts test expectations
