# Fixes Implemented - Internal Case Study

**Date:** 2025-11-20  
**Status:** P0 Fix Complete, Autopilot Unblocked

---

## P0 Fix #1: Schema Normalization (COMPLETE)

### Problem
- Validator expected `mergeproof.experiments` (nested)
- YAML had `experiments` (flat at root)
- Sprint engine was flexible (checked both), but validator was strict
- **Impact**: 100% failure rate on autopilot CONFIG stage

### Solution
- Updated `check_monetization_config.py` to accept both schema formats
- Matches `monetization_sprint.py` behavior for backward compatibility
- Added derivation logic to check nested structures (metrics, offer, cost_tracking)
- Separated warnings (non-blocking) from errors (blocking)

### Changes
- `scripts/check_monetization_config.py`:
  - Accepts both `mergeproof.experiments` and `experiments` structures
  - Derives fields from nested structures (metrics.primary, offer.price_usd_per_repo_per_month, etc.)
  - Warnings for missing derivable fields (sprint engine has defaults)
  - Only errors on missing required fields (like `id`) or invalid values

### Result
- ✅ Autopilot CONFIG stage now passes (exit code 0)
- ✅ Warnings shown but non-blocking (5 experiments have missing derivable fields, but sprint engine has defaults)
- ✅ PLAN stage runs successfully
- ✅ Full autopilot pipeline now executes end-to-end

### Verification
```bash
$ python3 scripts/monetization_autopilot.py
✅ Stage CONFIG completed (exit code 0)
✅ Stage PLAN completed (exit code 0)
[... continues through all stages ...]
```

---

## Remaining Issues (P1 - Nice to Fix)

### Issue #2: Scientific Pruner Git Worktree
- **Status**: Not fixed (P1 priority)
- **Problem**: Pruner cannot checkout PR branches (branches exist on GitHub but not locally)
- **Impact**: Pruner can analyze PRs but cannot test them
- **Fix**: Add `git fetch` step or worktree setup (estimated 2-3 hours)

### Issue #3: Missing Metrics in 2 Experiments
- **Status**: Not fixed (P1 priority)
- **Problem**: `mp_ci_enterprise_custom_linkedin` and `GUMROAD_YT_CREATOR_ACCELERATOR` missing some metrics
- **Impact**: Warnings only (sprint engine has defaults)
- **Fix**: Add missing metrics to YAML (estimated 30 minutes)

---

## Next Steps

1. **Measure improvements** (1-2 weeks):
   - Track daily loop execution time
   - Track days/week with breakage
   - Track outbound execution (emails sent, experiments run)

2. **Finalize case study** document with before/after metrics

3. **Use in outbound** sales conversations

---

## Time Investment

- **P0 Fix**: ~2 hours (schema normalization + derivation logic)
- **Expected ROI**: Unblocks daily monetization loop, enables 30+ emails/day execution

