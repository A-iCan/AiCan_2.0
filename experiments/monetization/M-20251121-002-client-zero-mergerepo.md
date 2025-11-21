# Experiment: M-20251121-002 – MergeProof Client Zero (Internal Repo)

**Experiment ID:** M-20251121-002  
**Date:** 2025-11-21  
**Status:** READY_FOR_AGENT  
**Owner:** CU2  
**Profile:** reliability  
**Experiment Type:** dx_internal

## Hypothesis

If we run MergeProof's harness on our own A-iCan/AiCan_2.0 repo for 2 weeks and follow its
recommendations, test pass rate and failure stability will improve measurably compared to
the baseline period.

## Expected Value (EV)

- **Profile**: reliability (no direct revenue gate)
- **Qualitative EV**: stronger case study, safer productization
- **Time cost**: ~10 hours over 2 weeks

## Method

1. **Baseline Phase (Week 0)**:
   - Run `scripts/mergeproof_test_harness.py --summary`
   - Save output: `DevAge/monetization/_generated/mergeproof_baseline.json`
   - Document current state: test count, pass rate, failure patterns
   - Record: total tests, passed tests, failed tests, error patterns

2. **Intervention Phase (Week 1-2)**:
   - Apply recommended fixes from harness output
   - Focus on high-ROI improvements:
     - Flaky test fixes (most impactful)
     - Performance optimizations (test runtime)
     - Test organization improvements
   - Document all changes made (PR links, file changes)

3. **Post Phase (Week 2 end)**:
   - Run `scripts/mergeproof_test_harness.py --summary` again
   - Save output: `DevAge/monetization/_generated/mergeproof_post.json`
   - Compute delta: `scripts/compute_delta.py` or manual comparison
   - Compare: test counts, pass rates, failure patterns

4. **Case Study Generation**:
   - Create `experiments/mergeproof/case_studies/internal-client-zero.md`
   - Include: baseline metrics, changes made, post metrics, delta analysis
   - Format: Markdown with tables, charts (if possible)

## Experiment Design

**Baseline Metrics:**
- Test count: TBD
- Pass rate: TBD
- Failure patterns: TBD
- Mean time to green: TBD

**Intervention Scope:**
- High-ROI fixes only (not gold-plating)
- Focus on flaky tests first
- Performance optimizations second

**Post Metrics:**
- Test count: TBD
- Pass rate: TBD
- Failure patterns: TBD
- Mean time to green: TBD

**Delta Analysis:**
- Improvement in pass rate: TBD
- Reduction in flaky tests: TBD
- Performance improvement: TBD

## Metrics

- **Primary**:
  - Test pass rate (before vs after)
  - Test failure rate reduction
  - Mean time to green for PRs (if instrumentation exists)

- **Secondary**:
  - Subjective developer satisfaction (short internal survey)
  - PR merge time improvements
  - Flaky test count reduction

## Instrumentation

- Harness JSON outputs (baseline and post)
- PR history analysis (optional)
- Developer feedback (informal)

## Artifacts

- `DevAge/monetization/_generated/mergeproof_baseline.json`
- `DevAge/monetization/_generated/mergeproof_post.json`
- `experiments/mergeproof/case_studies/internal-client-zero.md`

## Results

**Status**: PENDING_EXECUTION

- **Started**: TBD
- **Baseline completed**: TBD
- **Post completed**: TBD
- **Delta computed**: TBD
- **Case study published**: TBD
- **Outcome**: TBD

**Metrics:**
- Baseline pass rate: TBD
- Post pass rate: TBD
- Improvement: TBD
- Flaky test reduction: TBD

## Conclusion

**Status**: ⏳ **PENDING EXECUTION**

**Next Action:** Run baseline harness, apply recommended fixes over 2 weeks, run post harness, compute delta, generate case study.

**Verdict:** TBD (will update after execution)

---

**Last Updated**: 2025-11-21  
**Status**: READY_FOR_AGENT

