## MergeProof CI Validation Report — Internal Repository

**Generated:** 2025-11-21T07:20:00Z (UTC)  
**Source Repo:** `worktrees/cu1-merge-deploy`  
**Artifacts:**  
- `DevAge/monetization/_generated/mergeproof_test_run_baseline.json`  
- `DevAge/monetization/_generated/mergeproof_test_run_post_sprint.json`

All metrics below are derived **directly** from the committed JSON artifacts listed above.

### Harness Metrics

| Metric | Baseline | Post-Sprint | Δ (Post − Base) |
| --- | --- | --- | --- |
| Timestamp | 2025-11-21T07:14:42.857898Z | 2025-11-21T07:18:44.341838Z | +4m01s |
| Total Tests | 1 | 1 | 0 |
| Passed | 0 | 0 | 0 |
| Failed | 0 | 0 | 0 |
| Errors (import/setup) | 1 | 1 | 0 |
| Skipped | 0 | 0 | 0 |
| Pass Rate | 0.0% | 0.0% | 0.0 pp |
| Failure Rate | 100.0% | 100.0% | 0.0 pp |
| Duration (s) | 101.74 | 101.62 | -0.12 |
| Pytest Exit Code | 2 | 2 | 0 |

### Interpretation

1. **Structure vs. Behavior:** Both baseline and post-sprint harness runs exit with code `2` and record a single import/setup error before any functional tests execute. No regression was introduced, but **no improvement** is yet observed.
2. **Test Coverage Reality:** The harness confirms only *one* test target is in scope for this cleanup narrative. Until the import error is fixed (bringing `errors → 0` and pass rate > 0%), the case study cannot claim “17 errors → 0”.
3. **Next Action:** Repair the import error highlighted by Pytest (see harness stdout/stderr) and rerun `scripts/mergeproof_test_harness.py`. Once the run completes with `errors = 0`, capture the new JSON as the post-sprint artifact and update this report accordingly.

### Claim Guardrail

- ❌ **Do not** market “Import Error Cleanup” as completed. Current validated data shows identical error counts before and after the sprint.
- ✅ **Do** reference the harness artifacts above when discussing current state; quote the exact error counts and exit codes.

_Prepared by CU1 per GG Validation Protocol. All values verified from committed artifacts (no manual edits)._ 
