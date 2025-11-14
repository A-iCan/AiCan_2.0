# Guardrail Checklist for Subagent Tasks

**Version**: 1.0.0  
**SOP Compliance**: v23.0  
**Purpose**: Ensure subagent tasks maintain zero regressions and strategy correctness

---

## Pre-Execution Guardrails

**Must verify BEFORE starting any task**:

- [ ] **Baseline Tests Passing**
  - `npm run test:harness` → 22/22 PASS ✅
  - `npm run test:workhorse` → 20/20 PASS ✅
  - `npx tsx tests/phase3-illustrious18-harness.ts` → 36/36 PASS ✅
  - `npx tsx tests/scientific-verification.ts` → 36/36 PASS ✅
  - **Total**: 114/114 (100%)

- [ ] **No Uncommitted Changes to Forbidden Files**
  - `git status` shows NO changes to:
    - `src/lib/blackjack.ts`
    - `lib/blackjack.ts`
    - `src/App.tsx`
    - `src/types.ts`
    - `src/state/reducer.ts`
    - `ais-workhorse/main.js`
    - `ais-workhorse/index.html`

- [ ] **Clean Working Directory**
  - All previous task outputs committed or stashed
  - No conflicting JSON result files

---

## Strategy Correctness Gates

**These must ALWAYS hold true** (verified in every PR):

### Gate 1: Basic Strategy Parity (S17, DAS, LS)

- [ ] **Hard Totals** (S17 rules):
  - Hard 17-21: Always STAND
  - Hard 18 vs 9,10,A: HIT (exception)
  - Hard 12 vs 4,5,6: STAND; vs 2,3,7-A: HIT
  - Hard 11: DOUBLE (all dealer cards)
  - Hard 10: DOUBLE vs 2-9; HIT vs 10,A
  - Hard 9: DOUBLE vs 3-6; HIT otherwise
  - Hard 13-16 vs 2-6: STAND; vs 7-A: HIT (or SURRENDER if Late Surrender)

- [ ] **Soft Totals** (S17 rules):
  - Soft 19-21: Always STAND
  - Soft 18 vs 2,7,8: STAND; vs 9,10,A: HIT; vs 3-6: DOUBLE
  - Soft 17: DOUBLE vs 3-6; HIT otherwise
  - Soft 13-16: DOUBLE vs 5-6; HIT otherwise

- [ ] **Pairs**:
  - Always split: A,A and 8,8
  - Never split: 5,5 and 10,10 (treat as hard totals)
  - 9,9: Split vs 2-9 except 7; STAND vs 7,10,A
  - 7,7: Split vs 2-7; HIT vs 8-A
  - 6,6: Split vs 2-6; HIT vs 7-A
  - 4,4: Split vs 5-6; HIT otherwise
  - 3,3 and 2,2: Split vs 2-7; HIT vs 8-A

### Gate 2: Illustrious 18 Deviations

- [ ] **Insurance**: Only at dealer Ace, TC ≥ +3, and player would STAND anyway
- [ ] **16 vs 10**: STAND at TC ≥ 0 (deviation from basic strategy HIT)
- [ ] **15 vs 10**: STAND at TC ≥ +4 (deviation from basic strategy HIT/SURRENDER)
- [ ] **10,10 vs 5**: SPLIT at TC ≥ +6 (deviation from basic strategy STAND)
- [ ] **10,10 vs 6**: SPLIT at TC ≥ +5 (deviation from basic strategy STAND)
- [ ] **10 vs 10**: DOUBLE at TC ≥ +4 (deviation from basic strategy HIT)
- [ ] **12 vs 3**: STAND at TC ≥ +2 (deviation from basic strategy HIT)
- [ ] **12 vs 2**: STAND at TC ≥ +4 (deviation from basic strategy HIT)
- [ ] **11 vs A**: DOUBLE at TC ≥ +1 (deviation from basic strategy HIT)
- [ ] **9 vs 2**: DOUBLE at TC ≥ +1 (deviation from basic strategy HIT)
- [ ] **10 vs A**: DOUBLE at TC ≥ +4 (deviation from basic strategy HIT)
- [ ] **9 vs 7**: DOUBLE at TC ≥ +4 (deviation from basic strategy HIT)
- [ ] **16 vs 9**: SURRENDER at TC ≥ +5 (deviation from basic strategy HIT)
- [ ] **13 vs 2**: STAND at TC ≥ -1 (deviation from basic strategy HIT)
- [ ] **13 vs 3**: STAND at TC ≥ -2 (deviation from basic strategy HIT)
- [ ] **12 vs 4**: STAND at TC ≥ 0 (deviation from basic strategy STAND - actually confirms BS)
- [ ] **12 vs 5**: STAND at TC ≥ -1 (deviation from basic strategy STAND)
- [ ] **12 vs 6**: STAND at TC ≥ -1 (deviation from basic strategy STAND)

### Gate 3: Double Discipline

- [ ] **Double on Two Cards Only**: Never allow DOUBLE if player has 3+ cards
- [ ] **Verify**: Test with 3-card 11 (e.g., 2+3+6) → must return HIT, not DOUBLE

### Gate 4: Late Surrender Discipline

- [ ] **Late Surrender Availability**:
  - Only when `rules.surrender === 'late'`
  - 15 vs 10: SURRENDER (S17)
  - 16 vs 9,10,A: SURRENDER (S17)
- [ ] **No Surrender vs Non-10/A**: Never SURRENDER vs 2-9 (except 16 vs 9)

### Gate 5: Insurance Discipline

- [ ] **Insurance Conditions** (ALL must be true):
  1. Dealer shows Ace
  2. True Count ≥ +3
  3. Player would otherwise STAND (not HIT/DOUBLE/SPLIT/SURRENDER)
  4. NOT playing CSM (continuous shuffle machine)

### Gate 6: AIS No-Build Render

- [ ] **AIS Compatibility**:
  - `ais-workhorse/index.html` opens in browser without build step
  - No blank screen (check console for errors)
  - Advice updates when cards change
  - No malformed strategy map keys

### Gate 7: True Count Calculation

- [ ] **Formula**: `trueCount = runningCount / decksRemaining`
- [ ] **Decks Remaining**: `(numberOfDecks * 52 - cardsDealt) / 52`
- [ ] **Rounding**: Truncate to integer (floor for positive, ceil for negative)

---

## Post-Execution Guardrails

**Must verify AFTER completing task**:

- [ ] **Zero Regressions**
  - All 114 baseline tests still pass (100%)
  - No new test failures introduced

- [ ] **Output Schema Valid**
  - JSON files parse correctly
  - Required fields present: `test`, `totalHands`, `metrics`, `gates`, `timestamp`
  - Metrics include: `overallAccuracy`, `byTrueCountRange` (if applicable)

- [ ] **Git State Clean**
  - Only allowed files modified (tests/**, docs/**, phase3-results-*.json)
  - No forbidden files changed
  - Commit message follows format: `[Agent XX] task_type: description`

- [ ] **PR Requirements Met**
  - Branch: `phase3/{suite|variant}/{agent_id}`
  - Labels: `auto`, `subagent`, `tests`
  - Title: `[Agent {ID}] {Task Type}: {Brief Description}`
  - PR body includes: task description, success criteria, test results

---

## Emergency Stop Conditions

**Immediately HALT and alert user if ANY of these occur**:

- ❌ Baseline tests drop below 114/114 (any regression)
- ❌ Forbidden file modified by mistake
- ❌ Strategy correctness gate fails (wrong advice generated)
- ❌ AIS blank screen (render failure)
- ❌ Git conflict with other agents
- ❌ Out of memory or resource exhaustion

---

## SOP v23.0 Compliance Checks

- [ ] **Anti-Hallucination**: All metrics verified with actual test runs (not assumptions)
- [ ] **Evidence-Based**: Command output, timestamps, exact numbers provided
- [ ] **H0M**: User controls all critical decisions (no autonomous merges)
- [ ] **NNP**: Parallel execution, zero blocking
- [ ] **F2S2**: Fast feedback via CI gates

---

**Last Updated**: 2025-11-04  
**Maintained By**: Cursor 2  
**Correlation**: cursor-2-guardrails-1762264413

