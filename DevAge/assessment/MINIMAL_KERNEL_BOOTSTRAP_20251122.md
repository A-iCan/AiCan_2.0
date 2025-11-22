# Minimal MergeProof Kernel Bootstrap

**Date:** 2025-11-22  
**Authority:** CU2 (CI / Scientific Gate Health) - Adversarial Reality Check  
**Purpose:** Document minimal kernel bootstrap to make MergeProof actually exist in repo

## Executive Summary

**Reality Check:** ✅ ACKNOWLEDGED  
**Market CU Status:** Shows 1.0 scores in worktree (files exist locally)  
**Main Repo Status:** Would show 0.0 scores (files NOT on main)  
**Action:** Bootstrap minimal kernel files to make MergeProof real in repo

## 1. Reality Check Acknowledgment

### Current State

**Worktree (feat/mergeproof-saas-v0-20251121):**
- ✅ All MergeProof files exist
- ✅ Market CU reports: infra_nnp=1.0, market_nnp=1.0, pilot_safe=True
- ✅ Tests pass

**Main GitHub Repo:**
- ❌ No MergeProof code visible (via GitHub connector)
- ❌ Would report: infra_nnp≈0.0, market_nnp≈0.0, pilot_safe=False
- ❌ Cannot claim "MergeProof exists" until on main

**Verdict:** Market CU is the "coordination brain" (meter), not the actual product. Files must exist on main to be real.

## 2. Minimal Kernel Files Created

### P0 Core Files

**1. `scripts/mergeproof_test_harness.py`** ✅
- Minimal harness that runs pytest
- Produces JSON summary on stdout and file
- Stdlib only (no deps)
- Exit code 0 if tests pass, 1 if fail

**2. `aican/mergeproof/service.py` (kernel functions)** ✅
- `run_harness()` - Execute harness and return structured result
- `get_last_summary()` - Read last JSON summary
- `HarnessRunResult` - Structured result type
- `ok_for_pilot()` - Check if result is OK for pilot use

**3. `tests/mergeproof/test_harness_integration.py`** ✅
- Validates harness script exists and runs
- Validates JSON output is well-formed
- Validates service functions work
- Must stay green before selling anything

### Design Principles

**Minimal:**
- Only core functionality (run tests, get summary)
- No SaaS features in kernel
- No external dependencies

**Adversarial:**
- Conservative: treats pytest failure as harness failure
- Requires tests to pass for pilot safety
- No hand-waving or optimistic defaults

**Stdlib Only:**
- No external dependencies
- Works in any Python environment
- Can run in CI without setup

## 3. Integration with Validated System

### Measurement / Meter

**`mergeproof_market_cu.py`:**
- Reads infra + market state from actual files
- Computes infra_nnp and market_nnp (0-1)
- Writes `mergeproof_market_summary.json`
- Exits 0 only when `pilot_safe == True`

**Health Gate for Selling Pilots:**
```
Production Rule:
- We do NOT sell MergeProof pilots unless:
  * mergeproof_market_cu.py exits 0, AND
  * scripts/mergeproof_test_harness.py exits 0 on our own repo (or defensible subset)
```

### Claims Hygiene

**Enforcement:**
- `MERGEPROOF_CLAIMS_SPEC.md` - Canonical spec
- `verify_mergeproof_claims.py` - Standalone verifier
- Wire into Scientific Gate (Guardrail 11d)

**Pre-Publication Check:**
```bash
python scripts/verify_mergeproof_claims.py website DevAge/monetization
```

**If it fails:** Marketing copy is over-claiming. Fix before publishing.

### Monetization Experiments

**Each Pilot = Experiment:**
- Log as monetization experiment with:
  - Price
  - ICP type
  - Outcome (payment/no payment, interest, etc.)
- Feeds back into EV estimates
- Updates `mergeproof_market_summary.json` over time

## 4. Agent Task Delegation

### Production Agents (Money Now)

**Tasks from Market CU:**

**MP-P0-KERNEL** ✅ DONE
- Minimal kernel implemented
- Harness + service + tests exist
- Ready for next steps

**MP-P0-CLAIMS** ✅ DONE
- Claims spec exists
- Claims verifier exists
- CI integration wired

**MP-P1-FIRST-EVAL** ⚠️ PENDING
- Need first real pilot run
- Create `DevAge/mergeproof_evals/pilot_001_summary.json`
- Populate with baseline vs treatment metrics

**MP-P1-OUTBOUND** ⚠️ PENDING
- Draft outbound templates
- Verify with `verify_mergeproof_claims.py`
- Ensure honest pilot framing

### R&D Agents (SaaS Later)

**Tasks from Market CU:**

**MP-RND-SAAS-ARCH** ⚠️ PENDING
- Design SaaS architecture
- Multi-tenant decisions
- API surface design
- Marked as "R&D; not yet productized"

**MP-RND-PRICING-EXP** ⚠️ PENDING
- Design pricing experiments
- Test different fee levels
- Test different ICP segments
- Log in experiment manifest

## 5. What This Gets You

### Immediate Benefits

**Real Kernel Exists:**
- `mergeproof_test_harness.py` actually runs tests
- `service.run_harness()` provides programmatic access
- Integration tests verify it works

**Claims Guardrail:**
- `MERGEPROOF_CLAIMS_SPEC.md` prevents over-selling
- `verify_mergeproof_claims.py` enforces spec
- Machine-checkable before publication

**Meter CU:**
- `mergeproof_market_cu.py` tells you when pilot-safe
- Objective assessment (not vibes)
- Task backlog for delegation

### Long-Term Benefits

**Validated Protocol:**
- Clear health gate (CU exits 0 = safe to sell)
- Scientific method integration (pilots = experiments)
- Evidence-driven evolution

**Parallel Work:**
- Production agents work on monetization
- R&D agents work on future SaaS
- Neither blocks the other

## 6. Next Steps

### Immediate (P0)

1. ✅ **Minimal Kernel Created** (DONE)
   - Harness, service, tests all exist
   - Verified working

2. ⚠️ **Commit to Main** (PENDING)
   - Merge branch to main
   - Verify files visible on GitHub
   - Re-run market CU on main to verify scores

3. ⚠️ **Verify Health Gate** (PENDING)
   - Run `mergeproof_market_cu.py` on main
   - Ensure `pilot_safe == True` or identify blockers
   - Fix any issues blocking pilot safety

### Short-Term (P1)

4. **First Pilot Eval** (MP-P1-FIRST-EVAL)
   - Run internal or friendly pilot
   - Collect baseline vs treatment metrics
   - Create `pilot_001_summary.json`

5. **Outbound Templates** (MP-P1-OUTBOUND)
   - Draft email/LinkedIn templates
   - Verify claims compliance
   - Test with warm leads

### Long-Term (P2/RND)

6. **Web Abstract** (MP-P2-WEB-ABSTRACT)
   - Publish pilot abstract with real data
   - Update website copy
   - Maintain honest framing

7. **SaaS Architecture** (MP-RND-SAAS-ARCH)
   - Design future SaaS
   - Multi-tenant decisions
   - API surface design

8. **Pricing Experiments** (MP-RND-PRICING-EXP)
   - Test different pricing models
   - Evaluate ICP segments
   - Feed back into EV estimates

## 7. Verdict

**Status:** ✅ MINIMAL KERNEL CREATED (on branch)

**What Exists:**
- ✅ Harness script (runs tests, emits JSON)
- ✅ Service layer (kernel functions)
- ✅ Integration tests (verify it works)
- ✅ Claims guardrails (prevent over-claiming)
- ✅ Market CU (objective assessment)

**What's Missing:**
- ⚠️ Files NOT on main (still on branch)
- ⚠️ First pilot eval (no real data yet)
- ⚠️ Outbound templates (not drafted yet)

**Next Step:** Merge to main, verify scores, then execute P1 tasks.

**Bottom Line:** Minimal kernel exists and works. Now need to merge to main and populate with real pilot data before claiming pilot-safe.

