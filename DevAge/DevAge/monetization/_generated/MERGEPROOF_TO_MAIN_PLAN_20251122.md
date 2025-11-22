# MergeProof to Main: Concrete Execution Plan
**SOP v25.2 Compliant | Brutal Honest Assessment**  
**Date:** 2025-11-22  
**Agent:** CU4 (Merge Execution Planning)

---

## Executive Summary

**CURRENT STATE:**
- ✅ Currently on branch `feat/mergeproof-mvp-engine`
- ✅ MergeProof files exist on this branch
- ✅ `scripts/mergeproof_test_harness.py` exists on branch
- ❌ **CONFIG import issue still present** (blocks tests)
- ⚠️ Files **NOT verified on main** (need to check diff)

**P0 BLOCKER:** CONFIG import error prevents test execution

**PLAN:** Fix CONFIG → Verify tests → Merge to main → Run verification ritual

---

## Step 1: Verify Current State

### What We Know

**Current Branch:** `feat/mergeproof-mvp-engine`

**MergeProof Files on Branch:**
- `mergeproof/config.py` ✅ (but missing CONFIG export)
- `mergeproof/github_client.py` ✅ (tries to import CONFIG)
- `mergeproof/server.py` ✅ (tries to import CONFIG)
- `scripts/mergeproof_test_harness.py` ✅
- Multiple other mergeproof files ✅

**Critical Issue Found:**
```python
# mergeproof/config.py defines MergeProofSettings but does NOT export CONFIG
# mergeproof/github_client.py tries: from .config import CONFIG  # ❌ FAILS
```

**Action Required:** Fix CONFIG export before merging to main

---

## Step 2: Fix CONFIG Import Issue (P0 - Blocking)

### Problem

`mergeproof/github_client.py` and `mergeproof/server.py` both try to import `CONFIG` from `mergeproof.config`, but `config.py` only exports `MergeProofSettings`, not `CONFIG`.

### Solution

**Option 1: Create CONFIG instance in config.py (Recommended)**

Add to `mergeproof/config.py`:

```python
# At end of mergeproof/config.py
from pathlib import Path

# Create default CONFIG instance
REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG = MergeProofSettings.from_repo_root(REPO_ROOT)
```

**Option 2: Use AppConfig pattern (Alternative)**

If the Core Service API expects a different config structure, create `AppConfig` alongside `MergeProofSettings`.

**Option 3: Fix imports to use MergeProofSettings directly**

Change imports to:
```python
from .config import MergeProofSettings
CONFIG = MergeProofSettings.from_repo_root(Path(__file__).resolve().parents[1])
```

**Recommendation:** Start with Option 1 (simplest), verify tests pass, then refine.

---

## Step 3: Verify Tests Pass on Branch (Before Merge)

**Commands:**

```bash
# 1. Fix CONFIG import issue first
# (Apply fix from Step 2)

# 2. Verify import works
python3 -c "from mergeproof.config import CONFIG; print('✅ CONFIG import OK')"

# 3. Run MergeProof subset tests
python3 scripts/mergeproof_test_harness.py --subset mergeproof

# 4. If harness doesn't exist or fails, run pytest directly
pytest tests/mergeproof/ -v --tb=short

# 5. Check for other import errors
python3 -m compileall mergeproof/
```

**Expected:** All imports work, at least some tests pass

**If Failures:** Document and fix before proceeding to main

---

## Step 4: Create/Update Subset-Aware Harness

**Current State:** `scripts/mergeproof_test_harness.py` exists but may not have `--subset` support

**Action:** Read current harness, update if needed to support:
- `--subset mergeproof` (run only `tests/mergeproof/`)
- `--subset all` (run full suite)
- `pilot_safe` flag (true only when mergeproof subset passes)

**File:** See section 3 of user's message for full implementation

---

## Step 5: Merge Execution (Local Git Commands)

**IMPORTANT:** Run these commands locally, not via this tool (we can't create PRs)

```bash
# 0) Ensure you're on the mergeproof branch
cd /Users/nguythe/DevAge
git checkout feat/mergeproof-mvp-engine
git pull origin feat/mergeproof-mvp-engine

# 1) Verify branch has all MergeProof files
ls mergeproof/*.py | head -5
ls scripts/mergeproof_test_harness.py

# 2) Run tests on branch (should pass after CONFIG fix)
python3 scripts/mergeproof_test_harness.py --subset mergeproof

# 3) Switch to main and update
git checkout main
git pull origin main

# 4) Check what's on main vs branch
git diff main...feat/mergeproof-mvp-engine --name-status | grep mergeproof | head -10

# 5) Merge (no-ff to preserve history)
git merge --no-ff feat/mergeproof-mvp-engine

# 6) Resolve any conflicts (prefer branch version for MergeProof files)

# 7) Verify tests still pass on main
python3 scripts/mergeproof_test_harness.py --subset mergeproof || echo "⚠️ Tests failing on main"

# 8) Commit and push
git commit -am "feat(mergeproof): merge MVP engine from branch to main"
git push origin main
```

**Expected:** Clean merge, tests pass on main

**If Conflicts:** Resolve carefully, preferring branch version for MergeProof files

---

## Step 6: Post-Merge Verification Ritual (Run on Main)

**After merging to main, run this verification sequence:**

```bash
# From repo root on main

# 1) MergeProof subset harness (P0 - must pass)
python3 scripts/mergeproof_test_harness.py --subset mergeproof

# Expected output: pilot_safe: true, exit_code: 0

# 2) Optional: Full suite run (P1 - inform but don't block)
python3 scripts/mergeproof_test_harness.py --subset all

# 3) Readiness check (if script exists)
[ -f scripts/mergeproof_readiness_check.py ] && \
  python3 scripts/mergeproof_readiness_check.py || \
  echo "⚠️ Readiness check script not found"

# 4) Claims verification (if script exists)
[ -f scripts/verify_mergeproof_claims.py ] && \
  python3 scripts/verify_mergeproof_claims.py || \
  [ -f DevAge/scripts/validate_mergeproof_claims.py ] && \
  python3 DevAge/scripts/validate_mergeproof_claims.py || \
  echo "⚠️ Claims verification script not found"

# 5) Scientific Gate (if Makefile target exists)
[ -f Makefile ] && make scientific-gate || echo "⚠️ Scientific Gate target not found"
```

**Success Criteria:**

✅ `mergeproof_test_harness.py --subset mergeproof` exits 0 with `pilot_safe: true`  
✅ No P0 failures in readiness/claims checks  
⚠️ Full suite may fail (not blocking if MergeProof subset passes)

**Once All Pass:** Update KIO doc to say "Minimal kernel exists and works on main"

---

## Step 7: Adversarial Honesty Check

**Before claiming "MergeProof is on main":**

1. ✅ Verify files are actually committed to main:
   ```bash
   git log main --oneline --grep="mergeproof" -i | head -3
   git show main:mergeproof/config.py | head -5
   ```

2. ✅ Verify tests actually pass on main:
   ```bash
   git checkout main
   python3 scripts/mergeproof_test_harness.py --subset mergeproof
   ```

3. ✅ Verify imports work on main:
   ```bash
   python3 -c "from mergeproof.config import CONFIG; print('OK')"
   ```

**If any fail:** Do not claim "MergeProof exists on main" until fixed

---

## Current Blocker: CONFIG Import Issue

**P0 Fix Required Before Merge:**

**File:** `mergeproof/config.py`

**Current State:** Exports `MergeProofSettings` class but no `CONFIG` instance

**Fix Required:** Add CONFIG instance export (see Step 2 for options)

**Impact:** Blocks all test execution, prevents verification before merge

---

## Next Action: Immediate

**Priority Order:**

1. **P0: Fix CONFIG import** (5 min)
   - Add CONFIG instance to `mergeproof/config.py`
   - Verify import works

2. **P0: Run tests on branch** (10 min)
   - Run `mergeproof_test_harness.py --subset mergeproof`
   - Fix any failures

3. **P0: Merge to main** (15 min)
   - Follow git commands in Step 5
   - Verify merge succeeds

4. **P1: Run verification ritual** (10 min)
   - Execute Step 6 commands
   - Document results

**Total Time Estimate:** 40 minutes to get MergeProof on main (if no unexpected issues)

---

## Files to Update/Create

1. **Fix:** `mergeproof/config.py` (add CONFIG export)
2. **Update:** `scripts/mergeproof_test_harness.py` (add --subset support if missing)
3. **Create:** `DevAge/monetization/_generated/MERGEPROOF_ON_MAIN_VERIFICATION_20251122.md` (verification log)

---

**Report Generated:** 2025-11-22  
**Agent:** CU4 (Merge Execution Planning)  
**Status:** Plan ready, awaiting CONFIG fix and merge execution

