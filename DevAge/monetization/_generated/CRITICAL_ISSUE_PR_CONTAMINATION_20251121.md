# CRITICAL ISSUE: PR Contamination Analysis

**Date:** 2025-11-21  
**Status:** 🔴 **BOTH PRs CONTAMINATED**  
**Issue:** Both PR #2414 and PR #2415 contain 100+ files instead of 3 target files

---

## Root Cause Analysis

### Problem
Both PRs show **100 files** when we only want **3 files**:
1. `bus/bus_backlog_metrics.py`
2. `experiments/outcome_locks/generate_outcome_lock.py`
3. `.github/workflows/bus-health.yml`

### Evidence

**PR #2415 (claimed "clean"):**
```json
{
  "files": 100,
  "additions": 38653,
  "deletions": 7268,
  "state": "OPEN"
}
```

**Branch Comparison:**
- Branch `feat/bus-backlog-metrics-clean` shows 100+ files differ from main
- Target files exist locally but aren't showing as new changes in git diff
- Files may already exist in branch history from earlier commits

---

## Hypothesis

**Files already exist in branch history:**
- Branch was created from contaminated branch, not from clean main
- Files were committed earlier, so git doesn't show them as "new" in PR diff
- Need to verify: Do these files exist in `main`? If not, why aren't they showing as new?

---

## Solution Required

**Truly clean PR process:**
1. ✅ Verify files DON'T exist in `aican/main`
2. ✅ Create branch directly from `aican/main`
3. ✅ Copy files fresh (not from contaminated branch)
4. ✅ Explicitly `git add` all 3 files
5. ✅ Verify `git diff --name-only main...branch` shows ONLY 3 files
6. ✅ Create PR and verify file count = 3

---

## Next Steps

**Option 1: Manual PR Creation**
- Create PR via GitHub UI with explicit file selection
- Or: Use git cherry-pick single commit from clean source

**Option 2: Fix Branch Structure**
- Reset branch to match main exactly
- Add only the 3 files
- Force push clean branch

**Option 3: Accept Contamination**
- Merge contaminated PR
- Files are correct, just bundled with unrelated work
- Risk: Review complexity, merge conflicts

---

## Recommendation

**Go with Option 3 (Accept Contamination) IF:**
- Files are correct (✓ verified)
- Unrelated files are harmless (need verification)
- Can merge with conflicts resolved

**Go with Option 2 (Fix Branch) IF:**
- Need clean PR for review
- Want to avoid merge conflicts
- Time to properly structure branch

---

## Current Status

- ✅ Files verified correct locally
- ✅ Syntax validation passed
- ✅ Tests pass with real data
- ❌ PR structure contaminated
- ❌ Both PRs have 100+ files

**Decision Needed:** Fix branch structure or accept contamination?

