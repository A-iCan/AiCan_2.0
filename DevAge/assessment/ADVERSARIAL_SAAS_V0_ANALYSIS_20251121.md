# Adversarial Analysis: MergeProof SaaS v0 Implementation

**Date:** 2025-11-21  
**Authority:** CG (Production Lead) - Adversarial Mode  
**Purpose:** Brutal reality check of claims vs. implementation

## Executive Summary

**Core Foundation:** ✅ SOLID  
**SaaS Integration:** ⚠️ PARTIAL (needs wiring)  
**Production Readiness:** ❌ FALSE (correctly marked as beta)  
**Over-claims:** ✅ NONE (properly guarded)

## 1. What Actually Exists (Ground Truth)

### Core Library (aican/mergeproof/core/)
- ✅ `models.py` - Data models (CiRunInput, CiRunAnalysis, GateDecision, TestCaseResult)
- ✅ `eval.py` - Pure evaluation logic (evaluate_ci_run)
- ✅ `gate.py` - Gating decision logic (decide_gate)
- ✅ `__init__.py` - Clean exports
- ✅ Tests exist under `tests/mergeproof_core/`

**Verdict:** SOLID foundation. Clean, stateless, testable.

### SaaS API (aican/mergeproof/saas/)
- ✅ `app.py` - FastAPI app with /health and /v1/mergeproof/evaluate-ci
- ✅ `config.py` - Settings (API key, environment)
- ✅ `__init__.py` - Exports
- ⚠️ Dependencies: FastAPI/pydantic may not be in requirements.txt

**Verdict:** Code exists, but dependencies need verification.

### CI Scripts
- ✅ `scripts/collect_ci_metrics_for_mergeproof.py` - Works, tested
- ✅ `scripts/enforce_mergeproof_decision.py` - Works
- ✅ `scripts/audit_wrapper.py` - From earlier work
- ✅ `scripts/validate_mergeproof_claims.py` - From earlier work
- ✅ `scripts/append_science_notebook.py` - From earlier work

**Verdict:** Scripts work, composable design.

### Documentation
- ✅ `DevAge/docs/MERGEPROOF_SAAS_GITHUB_ACTIONS_SNIPPET.md`
- ✅ `DevAge/coordination/MERGEPROOF_SAAS_CLAIMS_SPEC.yaml`
- ✅ `DevAge/assessment/MERGEPROOF_SAAS_KIO_2025-11-21.md`
- ✅ `DevAge/scripts/mergeproof_saas_readiness_check.py`
- ✅ `experiments/monetization/M-002-mergeproof-saas-pilot.md`

**Verdict:** Documentation complete.

### Experiment M-002
- ✅ Added to `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`
- ✅ Schema aligned with existing format
- ⚠️ EV calculation: Verify actual vs. claimed 2500

**Verdict:** Experiment exists, EV needs verification.

## 2. Critical Gaps (P0)

### Gap 1: SaaS Readiness Check NOT Wired into Scientific Gate
**Status:** ❌ MISSING

The `mergeproof_saas_readiness_check.py` exists but is NOT wired into `.github/workflows/aican-scientific-gate.yml`.

**Impact:** SaaS code can regress without CI catching it.

**Fix Required:**
```yaml
- name: 🔬 Guardrail 12 - MergeProof SaaS Readiness
  if: |
    contains(github.event.pull_request.changed_files.*, 'aican/mergeproof/saas/') ||
    contains(github.event.pull_request.changed_files.*, 'DevAge/scripts/mergeproof_saas_readiness_check.py') ||
    github.event_name == 'push'
  run: |
    python3 DevAge/scripts/mergeproof_saas_readiness_check.py || exit 1
```

### Gap 2: SaaS Claims Spec NOT Integrated into verify_claim.py
**Status:** ❌ MISSING

`MERGEPROOF_SAAS_CLAIMS_SPEC.yaml` exists but `verify_claim.py` does NOT check it.

**Impact:** SaaS marketing copy could violate claims hygiene without detection.

**Fix Required:** Extend `verify_claim.py` to:
- Load `MERGEPROOF_SAAS_CLAIMS_SPEC.yaml`
- Check SaaS docs (`DevAge/docs/MERGEPROOF_SAAS_*`)
- Enforce SaaS-specific forbidden phrases

### Gap 3: FastAPI/Pydantic Dependencies
**Status:** ⚠️ UNVERIFIED

SaaS API requires FastAPI and pydantic, but may not be in `requirements.txt`.

**Impact:** CI/local environments may fail to import SaaS app.

**Fix Required:** Verify and add if missing:
```txt
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0
```

### Gap 4: M-002 EV Calculation Verification
**Status:** ⚠️ UNCLEAR

Claimed EV: 2500 USD/month  
Actual calculation from schema: Verify formula matches intent.

**Impact:** Experiment may not have claimed EV priority.

**Fix Required:** Verify calculation formula matches business intent.

## 3. P1 Gaps (Should Fix)

### Gap 5: End-to-End SaaS API Test Not in CI
**Status:** ⚠️ MISSING

No CI test that:
- Starts SaaS app (uvicorn)
- POSTs to /v1/mergeproof/evaluate-ci
- Validates response

**Fix Required:** Add smoke test to CI workflow.

### Gap 6: CI Metrics Collector Not Dogfooded
**Status:** ⚠️ OPTIONAL

Script works but not integrated into own CI workflow.

**Fix Required:** Add to `.github/workflows/aican-scientific-gate.yml` after test step (optional, dogfooding).

## 4. What's Solid (Keep)

### Core Library Design
- ✅ Clean separation of concerns
- ✅ Stateless functions (no network, no disk IO)
- ✅ Type-safe data models
- ✅ Testable (synthetic data tests)

### Claims Hygiene Framework
- ✅ `MERGEPROOF_SAAS_CLAIMS_SPEC.yaml` prevents over-claims
- ✅ Framing: "beta", "pilot", "internal" - honest
- ✅ Forbidden phrases: "self-serve SaaS", "GA autopilot" - correct

### KIO Audit Track
- ✅ Separate SaaS KIO from pilot service KIO
- ✅ Honest initial scores (infra: 0.2, execution: 0.0)
- ✅ Clear upgrade rules

## 5. Adversarial Verdict

### KEEP ✅
- Core library (aican/mergeproof/core/) - solid foundation
- CI metrics collector - works, tested, composable
- Experiment M-002 - schema aligned, ready for execution
- Claims hygiene framework - prevents over-claims

### INTEGRATE (P0) ⚠️
- Wire SaaS readiness check into Scientific Gate
- Extend verify_claim.py to check SaaS claims spec
- Verify/add FastAPI/pydantic dependencies

### OMIT (Not Ready) ❌
- Production SaaS deployment claims - correctly deferred
- Self-serve SaaS marketing - correctly forbidden
- Overstated EV claims - verify actual calculation

## 6. Reality Check

**"Ready for production" claims:**
- Core library: ✅ YES (code works, tested)
- SaaS API: ❌ NO (not deployed, no TLS, beta status correct)
- CI integration: ⚠️ PARTIAL (scripts work, not dogfooded)

**"Zero regression risk" claims:**
- ✅ TRUE (purely additive scripts, existing tests still pass)

**"Highest EV experiment" claims:**
- ⚠️ VERIFY (M-002 EV calculation needs confirmation)

**"Production-ready SaaS" claims:**
- ✅ CORRECTLY FORBIDDEN (claims spec prevents this)

## 7. Next Steps (P0 Priority)

1. **Wire SaaS readiness check into Scientific Gate** (5 min)
2. **Extend verify_claim.py to check SaaS claims spec** (15 min)
3. **Verify FastAPI/pydantic in requirements.txt** (2 min)
4. **Verify M-002 EV calculation** (10 min)

Total P0 fix time: ~30 minutes.

## Conclusion

**Foundation is solid.** Core library, CI scripts, and experiment schema are well-designed and work.

**Integration is incomplete.** SaaS readiness check and claims verification need wiring into CI.

**Claims are honest.** No over-claims detected - correctly frames as beta/pilot.

**Verdict:** ✅ KEEP core, ⚠️ INTEGRATE guardrails, ❌ OMIT production claims until wired.

