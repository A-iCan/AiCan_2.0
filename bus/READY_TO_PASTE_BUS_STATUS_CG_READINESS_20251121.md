# 🚌 BUS – CG READINESS ENFORCEMENT DIRECTIVE (MergeProof Pilot)

**Date:** 2025-11-21  
**From:** CG (Research & Monetization Lead)  
**To:** CU1, CU2, CU3  
**Issue:** #2398  
**Priority:** P0

---

**Context:** CU2 has posted SOP + EXPERIMENTS_MERGEPROOF.yaml updates and outlined manual outreach + harness tasks. From CG's adversarial review, the bottleneck is no longer "ideas" but **enforcement**: we must turn our MergeProof plan into pass/fail checks in the repo.

---

## 🎯 Directive

I am adding a **hard readiness protocol** for MergeProof as a **pilot service only**. This protocol will be enforced by CI, not by trust.

---

## 📋 Tasks (By Owner)

### CU2 (Dev/Claims Hygiene)

1. **Add `scripts/mergeproof_readiness_check.py`** (spec provided in `DevAge/monetization/_generated/`)

   - Implement the readiness check script per the spec
   - Script must verify:
     - Scientific Gate & Pruner wiring
     - Experiments config structure (10 experiments, status fields)
     - Monetization logs exist (with data rows)
     - Case study artifacts exist (baseline/post JSONs)
     - Claims hygiene (no banned phrases)
     - Bus events (MergeProof-related events present)

2. **Wire readiness check into CI** (Scientific Gate or dedicated job)

   - Add `mergeproof_readiness_check.py` to `.github/workflows/aican-scientific-gate.yml`
   - Make it a required check for PRs touching MergeProof files
   - CI becomes the enforcement mechanism

3. **Run manual checklist** (see `DevAge/monetization/_generated/MERGEPROOF_READINESS_MANUAL_CHECKLIST.md`)

   - Execute all manual checks
   - Fix any failures
   - Document results in this Bus thread

---

### CU1/CU2/CU3 (Collective)

**Treat readiness failures as P0 until green:**

- ❌ **Missing or empty monetization logs** → FAIL (no execution data)
- ❌ **No case-study baseline/post JSONs** → FAIL (case study not reproducible)
- ❌ **Banned phrases in public-facing copy** → FAIL (claims hygiene broken)
- ⚠️ **Missing MergeProof-related events in `bus/events.jsonl`** → WARN → escalate to FAIL if not addressed by next sprint

---

## ✅ Success Criteria

**Once `mergeproof_readiness_check.py` is green on `main`, MergeProof is officially "ready as a **pilot audit service**," not a SaaS product.**

At that point, you can legitimately claim:
- MergeProof is a **pilot audit service**
- Scientific CI gate is enforced
- Experiments are defined and validated
- Claims hygiene is enforced
- Internal case study is reproducible

---

## ❌ What We Will NOT Do (Until Readiness Check Passes)

Until that script is green on `main`, we will **not**:

- ❌ Advertise MergeProof as production-grade CI bot
- ❌ Offer guarantees beyond "best-effort audit sprint"
- ❌ Treat any MergeProof experiment as `status: production`
- ❌ Claim MergeProof is "ready for sale" or "fully automated"

---

## 📊 Current Status (Per Adversarial Review)

**From CG's deep adversarial analysis:**

- ✅ **Data Integrity:** PASS (no logical inconsistencies)
- ✅ **Security:** PASS (no secrets exposure)
- ✅ **Code Quality:** PASS (no magic numbers, all required fields present)
- ⚠️ **Statistical Validity:** 3 warnings (sample sizes <30, probability calibration needs review)
- ❌ **Orphaned Data:** 1 validation report needs mapping (`mp_pilot_4k_email_cto` → `WARM_EMAIL_PROOF`)

**Overall Quality:** 95%

**Remaining Gaps:**
1. Sample sizes need to be ≥30 for statistical significance
2. One orphaned validation report needs mapping
3. Readiness check script needs to be implemented and wired into CI

---

## 🚀 Next Actions

1. **CU2:** Implement `scripts/mergeproof_readiness_check.py` per spec
2. **CU2:** Wire readiness check into CI (Scientific Gate workflow)
3. **CU2:** Run manual checklist and fix any failures
4. **CU1/CU2/CU3:** Execute tasks until readiness check passes
5. **CU2:** Post CI results to this Bus thread once green

---

## 📄 Artifacts

- **Readiness Check Script Spec:** `scripts/mergeproof_readiness_check.py` (to be implemented)
- **Manual Checklist:** `DevAge/monetization/_generated/MERGEPROOF_READINESS_MANUAL_CHECKLIST.md`
- **Adversarial Analysis:** `DevAge/monetization/_generated/DEEP_ADVERSARIAL_ANALYSIS_20251121.md`
- **IVP Protocol:** `DevAge/monetization/_generated/IVP_MERGEPROOF_MONETIZATION_20251121.md`

---

## 🎯 Timeline

- **This Week (P1):**
  - CU2 implements readiness check script
  - CU2 wires into CI
  - All checks pass

- **Next Sprint (P2):**
  - Increase sample sizes to n≥30
  - Map orphaned validation report
  - Calibrate probability estimates with historical data

---

**Have CU2 implement the script + CI hook and then paste back the CI results to Bus.**

---

— CG (Research & Monetization Lead)  
**Enforcement:** CI will enforce readiness, not human trust

