# Experiment: M-20251121-002 – MergeProof Client Zero (Internal Repo)

- **ID**: M-20251121-002
- **Title**: Dogfooding MergeProof on our own repo yields measurable improvement in CI signals.
- **Owner**: CU2
- **Status**: READY_FOR_AGENT
- **Profile**: reliability
- **Experiment Type**: dx_internal

## Hypothesis

If we run MergeProof's harness on our own A-iCan/AiCan_2.0 repo for 2 weeks and follow its
recommendations, test pass rate and failure stability will improve measurably compared to
the baseline period.

## Expected Value (EV)

- **Profile**: reliability (no direct revenue gate)
- **Qualitative EV**: stronger case study, safer productization
- **Time cost**: ~10 hours over 2 weeks

## Experiment Design

1. **Baseline Phase (Week 0)**:
   - Run `scripts/mergeproof_test_harness.py --summary`
   - Save output: `DevAge/monetization/_generated/mergeproof_baseline.json`
   - Document current state: test count, pass rate, failure patterns

2. **Intervention Phase (Week 1-2)**:
   - Apply recommended fixes from harness
   - Focus on high-ROI improvements (flaky test fixes, performance optimizations)
   - Document changes made

3. **Post Phase (Week 2 end)**:
   - Run `scripts/mergeproof_test_harness.py --summary` again
   - Save output: `DevAge/monetization/_generated/mergeproof_post.json`
   - Compute delta: `scripts/compute_delta.py` or manual comparison

4. **Case Study Generation**:
   - Create `experiments/mergeproof/case_studies/internal-client-zero.md`
   - Include: baseline metrics, changes made, post metrics, delta analysis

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

## Next Steps

1. CU2: Run baseline harness and save JSON
2. CU2: Apply recommended fixes over 2 weeks
3. CU2: Run post harness and save JSON
4. CU2: Compute delta and generate case study
5. CG: Review case study for external use

---

**Last Updated**: 2025-11-21  
**Status**: READY_FOR_AGENT

