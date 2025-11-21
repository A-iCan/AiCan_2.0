# M-20251121-002: MergeProof Client Zero Case Study

**Experiment ID:** `M-20251121-002`  
**Owner:** CU2 (Infrastructure)  
**Status:** `running`  
**Created:** 2025-11-21  
**Type:** `dx_internal`

---

## Hypothesis

**Primary Hypothesis:**
Running MergeProof on our own codebase (AiCan_2.0) can measurably reduce test failures and/or increase test coverage within one sprint, making a high-credibility case study for prospects.

**Secondary Hypothesis:**
A focused improvement sprint (adding tests, fixing flaky tests, improving coverage) will show clear positive deltas with no net CI regressions.

---

## Target Repository

- **Repository:** AiCan_2.0 (internal)
- **Scope:** Focused on 1-2 subsystems (e.g., `scripts/`, `tests/`)
- **Baseline Date:** 2025-11-21
- **Sprint Duration:** 3-5 days

---

## Metrics

### Primary Metrics
- **Δ Failing Tests:** Target reduction (e.g., 5 → 2)
- **Δ Total Tests:** Target increase (e.g., 89 → 95+)
- **Δ Test Coverage:** Target increase (if measurable)
- **CI Health:** No net regressions (all existing tests still pass)

### Secondary Metrics
- **Δ Flaky Tests:** Reduction in intermittently failing tests
- **Δ Test Execution Time:** Improvement or neutral
- **Code Quality:** No new linting/type errors

### Measurement
- Baseline: `scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_baseline.json`
- Post-sprint: `scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_post_sprint.json`
- Delta: `scripts/mergeproof_compute_delta.py` (to be created)

---

## Expected Value (EV)

**Assumptions:**
- Case study credibility: Enables 2-3x higher conversion rate in outreach
- Time investment: 8-16 hours (focused sprint)
- Revenue impact: $3,000-4,500 (2-3 additional paid sprints from improved conversion)

**Calculation:**
- Expected revenue lift: $3,000-4,500
- Time investment: 8-16 hours
- **EV per hour: $187-281/hour**

**Conservative estimate:** $100-200/hour (accounting for indirect impact)

---

## Execution Plan

### Phase 1: Baseline (Day 1)
1. Run baseline harness:
   ```bash
   python scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_baseline.json
   ```
2. Document baseline metrics:
   - Total tests
   - Passed/failed/errors
   - Test execution time
   - Coverage (if available)

### Phase 2: Improvement Sprint (Day 2-4)
1. Focus on 1-2 subsystems (e.g., `scripts/`, `tests/`)
2. Actions:
   - Add missing tests for critical paths
   - Fix flaky tests (timing, race conditions)
   - Improve test coverage for high-risk modules
   - Refactor tests for maintainability
3. Ensure no regressions:
   - All existing tests still pass
   - No new linting/type errors
   - CI remains green

### Phase 3: Post-Sprint Measurement (Day 5)
1. Run post-sprint harness:
   ```bash
   python scripts/mergeproof_test_harness.py --json-out _generated/mergeproof_post_sprint.json
   ```
2. Compute delta:
   ```bash
   python scripts/mergeproof_compute_delta.py
   ```
3. Document results in this experiment file

### Phase 4: Case Study Creation (Day 5)
1. Create case study document:
   - Before/after metrics table
   - Key improvements summary
   - Visualizations (if applicable)
2. Use as anchor artifact for outreach (M-20251121-001)

---

## Success Criteria

**Minimum Viable Success:**
- ≥2 additional tests added
- ≥1 failing test fixed
- No net CI regressions
- Clear positive delta visible

**Target Success:**
- ≥5 additional tests added
- ≥2 failing tests fixed
- ≥5% test coverage increase (if measurable)
- No net CI regressions
- Compelling case study narrative

**Kill Criteria:**
- No measurable improvement
- Net CI regressions introduced
- Time investment >20 hours without clear value

---

## Results

**Status:** `running`  
**Last Updated:** 2025-11-21

### Baseline Metrics
- **Total Tests:** TBD
- **Passed:** TBD
- **Failed:** TBD
- **Errors:** TBD
- **Coverage:** TBD
- **Execution Time:** TBD

### Post-Sprint Metrics
- **Total Tests:** TBD
- **Passed:** TBD
- **Failed:** TBD
- **Errors:** TBD
- **Coverage:** TBD
- **Execution Time:** TBD

### Delta
- **Δ Total Tests:** TBD
- **Δ Passed:** TBD
- **Δ Failed:** TBD
- **Δ Errors:** TBD
- **Δ Coverage:** TBD
- **Δ Execution Time:** TBD

### Analysis
_To be filled after measurement phase_

### Decision
_To be filled after measurement phase: `double_down | refine | kill`_

---

## Case Study Narrative

_To be filled after completion:_

**Title:** "How MergeProof Improved Our Own Test Suite: A 5-Day Sprint Case Study"

**Key Points:**
1. Baseline state (before)
2. Focused improvements (what we did)
3. Measurable results (after)
4. Lessons learned (what worked, what didn't)

**Use Cases:**
- Reference in warm outreach (M-20251121-001)
- Include in sales deck/pitch
- Publish as blog post (optional)

---

## Notes

- This is an **internal case study** to build credibility
- Focus on **measurable, defensible metrics** (no overclaims)
- Use as **proof point** for paid pilot sprints
- All metrics must be reproducible via harness

