# Adversarial Sixth Pass: Critical Reality Check - Branch vs Main Gap

**Date:** 2025-11-22  
**Authority:** CU2 (CI / Scientific Gate Health) - Adversarial Mode  
**Purpose:** Critical analysis of gap between worktree claims and main repo reality

## Executive Summary

**Current State:** ⚠️ **FOUNDATION SOLID ON BRANCH, BUT NOT REAL UNTIL ON MAIN**  
**Critical Gap:** All MergeProof files exist on branch, NOT on main  
**Market CU Scores:** 1.0 on branch (misleading), would be 0.0 on main (honest)  
**Blocker:** Files must be merged to main before claiming existence

## 1. Critical Reality Check

### What's Actually on Main?

**GitHub Main Branch:**
- ❌ `scripts/mergeproof_test_harness.py` - NOT ON MAIN
- ❌ `aican/mergeproof/service.py` - NOT ON MAIN  
- ❌ `DevAge/monetization/MERGEPROOF_SERVICE_DEFINITION_V1.md` - NOT ON MAIN
- ❌ All MergeProof files - NOT ON MAIN

**Worktree Branch (feat/mergeproof-saas-v0-20251121):**
- ✅ All MergeProof files exist
- ✅ Market CU shows: infra_nnp=1.0, market_nnp=1.0, pilot_safe=True
- ✅ Tests pass
- ✅ Kernel functional

**Verdict:** Files exist on branch, NOT on main. Cannot claim "MergeProof exists" until merged.

## 2. Adversarial Findings

### Finding 1: Market CU Scores Are Misleading ⚠️

**Problem:**
- Market CU shows 1.0 scores on worktree (files exist locally)
- But files NOT on main (would show 0.0 scores)
- Scores are **misleading** if interpreted as "repo state"

**Impact:**
- Cannot claim "MergeProof exists" based on worktree scores
- Must verify scores on main after merge
- Market CU is meter/coordination brain, not product proof

**Fix:** Always qualify scores with "on branch" vs "on main"

### Finding 2: Minimal Kernel May Not Be Usable ⚠️

**Problem:**
- Harness runs **ENTIRE test suite** (`pytest -q`)
- If repo has broken tests (per CC2), harness will fail
- No subset/scoping mechanism yet
- `pilot_safe` will be False if repo is broken

**Impact:**
- Kernel exists but may not be usable if repo is broken
- Cannot claim "pilot-safe" until harness passes
- Need subset scoping for isolated MergeProof tests

**Fix:** Add subset scoping (e.g., `pytest tests/mergeproof -q`)

### Finding 3: No Merge Execution Plan ❌

**Problem:**
- We have merge checklist (what to verify)
- But no actual merge execution plan
- No conflict resolution strategy
- No rollback plan if merge breaks things

**Impact:**
- Cannot execute merge safely
- Risk of breaking main
- No recovery plan

**Fix:** Create merge execution plan with rollback strategy

### Finding 4: Over-Claiming What We Have ⚠️

**Problem:**
- Claim: "Minimal kernel exists and works"
- Reality: TRUE for branch, FALSE for main
- Cannot claim "exists" until on main

**Impact:**
- Misleading claims about readiness
- False sense of progress
- Risk of over-promising

**Fix:** Always qualify claims with "on branch" vs "on main"

## 3. What Actually Exists vs What We Claim

### ✅ CAN Claim (Supported by Evidence)

**On Branch:**
- ✅ Minimal kernel exists (harness, service, tests)
- ✅ Tests pass (integration tests green)
- ✅ Service functions work (run_harness, get_last_summary)
- ✅ Service definition exists
- ✅ Claims spec + verifier exist
- ✅ Market CU works (meter functional)

**Ready for:**
- ✅ Main merge (files ready, checklist exists)
- ✅ Verification on main (after merge)

### ❌ CANNOT Claim (Missing Evidence)

**On Main:**
- ❌ MergeProof exists (files NOT on main)
- ❌ Ready for pilots (not verified on main)
- ❌ Pilot-safe (not verified on main)
- ❌ Publicly verifiable (not on GitHub main)

**Production:**
- ❌ Can use for real pilots (not on main)
- ❌ Can claim "exists" publicly (not on main)
- ❌ Can verify on GitHub (not on main)

## 4. Critical Gaps Identified

### Gap 1: Files Not on Main (P0 - BLOCKING)

**Status:** ❌ CRITICAL BLOCKER

- All MergeProof files exist on branch only
- Cannot claim existence until on main
- Cannot verify publicly until on main

**Impact:** Cannot honestly claim "MergeProof exists" until merged.

**Fix:** Execute main merge with verification plan.

### Gap 2: No Harness Subset Scoping (P1)

**Status:** ⚠️ USABILITY RISK

- Harness runs entire test suite
- Will fail if repo has broken tests
- No way to scope to MergeProof-only tests

**Impact:** Kernel may not be usable if repo is broken.

**Fix:** Add subset scoping (e.g., `pytest tests/mergeproof -q`).

### Gap 3: No Merge Execution Plan (P0)

**Status:** ❌ MISSING

- Have checklist but no execution plan
- No conflict resolution strategy
- No rollback plan

**Impact:** Cannot safely execute merge.

**Fix:** Create merge execution plan with rollback.

### Gap 4: No Pilot Data (P1)

**Status:** ⚠️ EXPECTED

- Pilot results JSON is empty (expected)
- No real pilot data yet
- Cannot claim "proven improvement"

**Impact:** Cannot make evidence-backed claims.

**Fix:** Run first pilot, populate data.

## 5. Adversarial KEEP / INTEGRATE / OMIT

### KEEP ✅ (Actually Working)

**Minimal Kernel:**
- ✅ Harness script (runs pytest, emits JSON)
- ✅ Service kernel functions (run_harness, get_last_summary)
- ✅ Integration tests (validate kernel works)
- ✅ Market CU (meter/coordination brain)

**Guardrails:**
- ✅ Service definition (honest pilot framing)
- ✅ Claims spec (prevents over-claiming)
- ✅ Claims verifier (enforces spec)
- ✅ Merge checklist (verification steps)

### INTEGRATE ⚠️ (Fix Gaps)

**P0 - Critical Blockers:**
1. **Execute main merge** (BLOCKING)
   - Create merge execution plan
   - Test merge locally if possible
   - Execute merge with rollback plan
   - Verify files visible on main
   - Re-run market CU on main

2. **Add harness subset scoping** (USABILITY)
   - Allow scoping to `tests/mergeproof` only
   - Make pilot_safe depend on MergeProof tests, not entire suite
   - Add `--subset` flag to harness

**P1 - Enhancements:**
3. **Create merge execution plan**
   - Step-by-step merge process
   - Conflict resolution strategy
   - Rollback plan
   - Verification steps

4. **Run first pilot** (when ready)
   - Execute internal/friendly pilot
   - Collect baseline vs treatment metrics
   - Populate pilot results JSON
   - Generate honest abstract

### OMIT ❌ (Not Ready)

**Public Claims:**
- ❌ "MergeProof exists in repo" (not on main)
- ❌ "Ready for pilots" (not verified on main)
- ❌ "Pilot-safe" (not verified on main)
- ❌ "Publicly verifiable" (not on GitHub main)

**Product Claims:**
- ❌ "Can use for real pilots" (not on main)
- ❌ "Can claim exists publicly" (not on main)
- ❌ "Can verify on GitHub" (not on main)

**Verdict:** Correctly omitting premature public claims.

## 6. What We Can Actually Claim

### ✅ CAN Claim (Supported by Evidence)

**On Branch:**
- ✅ Minimal kernel exists and works (on branch)
- ✅ Tests pass (on branch)
- ✅ Service functions work (on branch)
- ✅ Ready for main merge (files ready, checklist exists)

**After Main Merge (if successful):**
- ✅ MergeProof exists in repo (files on main)
- ✅ Can verify on GitHub (files visible)
- ✅ Can claim "exists" publicly (on main)

### ❌ CANNOT Claim Yet (Missing Evidence)

**Until Main Merge:**
- ❌ MergeProof exists in repo (not on main)
- ❌ Ready for pilots (not verified on main)
- ❌ Pilot-safe (not verified on main)
- ❌ Publicly verifiable (not on GitHub main)

**Until Pilot Data:**
- ❌ Proven improvement (no data)
- ❌ Tested on N repos (no data)
- ❌ Performance uplift (no data)

## 7. Critical Questions

### Q1: Is MergeProof Actually Ready for Pilots?
**Answer:** ❌ NO (not on main)

- ✅ Kernel exists on branch
- ✅ Tests pass on branch
- ❌ Files NOT on main
- ❌ Cannot verify publicly

**Verdict:** Cannot use for pilots until on main.

### Q2: What's the Actual Blocker?
**Answer:** ⚠️ MAIN MERGE (execution, not readiness)

- ✅ Files ready (on branch)
- ✅ Checklist exists
- ❌ No merge execution plan
- ❌ No conflict resolution strategy
- ❌ No rollback plan

**Verdict:** Ready to merge but need execution plan.

### Q3: Are Market CU Scores Honest?
**Answer:** ⚠️ MISLEADING (if interpreted as repo state)

- ✅ Scores are correct for branch
- ⚠️ But files NOT on main
- ⚠️ Main would show 0.0 scores
- ⚠️ Scores are misleading if not qualified

**Verdict:** Scores are honest for branch, but must qualify with "on branch" vs "on main".

## 8. Bottom Line

### What's Actually Ready ✅

**On Branch:**
- ✅ Minimal kernel exists and works
- ✅ Tests pass
- ✅ Service functions work
- ✅ Guardrails in place
- ✅ Ready for main merge

### What's NOT Ready ❌

**On Main:**
- ❌ Files NOT on main (critical blocker)
- ❌ Cannot claim existence
- ❌ Cannot verify publicly
- ❌ Cannot use for pilots

**Execution:**
- ❌ No merge execution plan
- ❌ No conflict resolution
- ❌ No rollback plan

## 9. Verdict

**Status:** ⚠️ **FOUNDATION SOLID ON BRANCH, BUT NOT REAL UNTIL ON MAIN**

**Foundation:** Minimal kernel exists and works on branch  
**Blocker:** Files must be merged to main before claiming existence  
**Gaps:** Merge execution plan, harness subset scoping  
**Next Step:** Create merge execution plan, then execute merge

**Bottom Line:** We have built a solid foundation on the branch, but it's not "real" until it's on main. The market CU scores are honest for the branch but misleading if interpreted as repo state. We must merge to main before claiming "MergeProof exists."

