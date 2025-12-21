# MergeProof Multi-Run Audit Template

Use this template for every MergeProof validation sprint. Copy it into the Science Notebook for each experiment and fill in the sections as you execute.

---

## Experiment Metadata
- **Experiment ID:** `YYYY-MM-DD_repo_phase`
- **URL:** `https://example.com`
- **Phase:** baseline / after
- **Runs:** 5 (minimum)
- **Device / Network:** `mobile / simulated_4g`
- **Operator:** CU1 / CU2

## Run Log
| Run | Timestamp (UTC) | File | Notes |
|-----|-----------------|------|-------|
| 1 |  | `baseline_repo_YYYYMMDD_R1_of_5.json` |  |
| 2 |  |  |  |
| 3 |  |  |  |
| 4 |  |  |  |
| 5 |  |  |  |

## Aggregated Metrics (Median)
| Metric | Baseline | After | Δ | Pass/Fail |
|--------|----------|-------|---|-----------|
| Performance |  |  |  |  |
| Accessibility |  |  |  |  |
| Best Practices |  |  |  |  |
| SEO |  |  |  |  |
| LCP (ms) |  |  |  |  |
| CLS |  |  |  |  |
| INP (ms) |  |  |  |  |

## Guardrail Checks
- [ ] No category regressed by >2 pts
- [ ] LCP median improved or held steady
- [ ] CLS median <= 0.10
- [ ] Harmful merge rate (if applicable) <= 0.5% @ 95% confidence

## Notes & Fix Summary
- Baseline issues discovered:
  - ...
- Fixes applied:
  - ...
- Risks / TODO:
  - ...

## Attachments
- Raw Lighthouse JSON files (5 baseline + 5 after) saved under `DevAge/mergeproof_evals/raw/`
- Aggregated JSON (`*_aggregated_YYYYMMDD_HHMMSS.json`)
- Validation report (`DevAge/mergeproof_evals/reports/*.md`)


