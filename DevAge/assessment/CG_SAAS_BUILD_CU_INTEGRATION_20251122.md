# CG → CU Integration Plan: MergeProof SaaS-Backed Pilot Readiness

**Date:** 2025-11-22  
**From:** CG (Research & Monetization Lead)  
**To:** CU2 (CI / Scientific Gate Health)  
**Priority:** P0  
**Status:** OPERATIONAL

---

## Executive Summary

**Script Status:** ✅ OPERATIONAL  
**Key Fixes:** All syntax errors and shaky assumptions addressed  
**Readiness Status:** ⚠️ PARTIAL (4/5 checks passing, webhooks/jobs tests missing)  
**Next Step:** Wire into internal protocol for SaaS-backed pilot claims

---

## 1. What Was Fixed

### Hard Bugs Fixed
1. **Syntax Error:** Removed broken `OM\n        IT_ITEMS := OMIT_ITEMS` line
2. **Telemetry Check:** Protocol doc required, `bus/events.jsonl` optional (runtime artifact)
3. **Webhooks/Jobs:** Explicitly runs BOTH test suites, no conflation
4. **CI Gate:** Explicitly acknowledges GH Actions disabled, notes must verify in UI
5. **BUILD_COMMANDS:** Marks `required_for_pilot` in JSON summary (first 3 commands)

### Improvements
- More explicit checks (no string matching)
- Conservative assumptions (CI enablement must be verified in GitHub UI)
- Honest claims framing: "SaaS-backed pilot" not "full SaaS"
- Cleaner structure: removed `ci_automation_enabled` flag (out of scope for CU)

---

## 2. Current Readiness Status

From test run on `feat/mergeproof-saas-v0-20251121`:

### Passing Checks ✅
- **Telemetry:** ✅ Protocol doc found (`bus/PROTOCOL_AGENT_BUS_v1.md`)
- **Harness:** ✅ Runs successfully (exit code 0)
- **CI Gate:** ✅ Wiring present (workflow + pruner + monetization_experiment_check)
- **Monetization Loop:** ✅ All files present (events.py, leads API, test)

### Failing Checks ❌
- **Webhooks/Jobs Tests:** ❌ Missing test files
  - `tests/mergeproof/test_webhook_handlers.py` - MISSING
  - `tests/mergeproof/test_background_jobs.py` - MISSING

**Overall Status:** NOT READY (4/5 checks passing, webhooks/jobs blocking)

---

## 3. KEEP / INTEGRATE / OMIT

### KEEP (Lock as Canon) ✅

**Framing:**
- "MergeProof is a **SaaS-backed pilot** / guided service, not yet a fully self-serve, GA SaaS."

**Artifacts:**
- `MERGEPROOF_SERVICE_DEFINITION_V1.md` - Pilot/test-hardening service definition
- `scripts/_mergeproof_claims.py` - Claims hygiene module
- `scripts/verify_claim.py` - Claims verification system
- `scripts/mergeproof_kio_audit.py` - Reproducible readiness scores
- Monetization loop internals (leads endpoint → bus events → experiment schema)
- Test harness (`scripts/mergeproof_test_harness.py` + healthy summary path)

**Do NOT rewrite these** - they're safety rails.

### INTEGRATE (P0 Implementation - Next 1-2 Weeks) ⚠️

1. **Create webhook/background job tests** (currently blocking readiness)
   - `tests/mergeproof/test_webhook_handlers.py`
   - `tests/mergeproof/test_background_jobs.py`
   - Wire into Scientific Gate CI

2. **Tiered config for MergeProof**
   - Create `mergeproof_tiers.yaml` with pilot vs team tiers
   - Gate "team" features behind flags
   - For now, only sell the pilot tier

3. **Minimal safe ingress**
   - Harden one path into MergeProof (GitHub App webhook OR signed API key)
   - Add tests: reject unsigned/invalid payloads, accept golden example

4. **End-to-end test for happy path**
   - Simulate: install app → PR webhook → MergeProof analysis → GitHub Check → monetization event
   - This test is the scientific unit behind SaaS claim

5. **Billing experiment harness**
   - Define `pricing_experiments.yaml` manifest
   - Log every pilot engagement as experiment arm (price, term, outcome)

6. **Customer-facing happy-path doc**
   - "MergeProof SaaS-backed pilot: how it works"
   - Onboarding steps, what MergeProof will/won't do, metrics, success criteria

### OMIT (Until We Have Data) ❌

- "Fully self-serve SaaS" language
- Strong claims about regression-free merges
- Public launch copy quoting revenue without EV experiment logs
- "Multi-tenant admin console" promises (keep it founder-operated)

---

## 4. How to Use This CU

### In Cursor / CU Environment

1. **Run the CU:**
   ```bash
   cd /path/to/A-iCan/AiCan_2.0
   python3 scripts/mergeproof_saas_build_cu.py
   ```

2. **Interpret Exit Code:**
   - Exit `0` → all 5 checks green → can claim "ready for SaaS-backed pilot"
   - Exit non-zero → P0 checks failing → no SaaS-ready claims until green

3. **Execute BUILD_COMMANDS (in order):**
   - Minimum for go/no-go:
     - Command 2: harness summary
     - Command 3: `pytest tests/mergeproof -q`
   - For stronger confidence:
     - Also run Command 4 (full pytest) and Command 6 (tail bus events)

4. **Wire into Internal Protocol:**
   - For any "MergeProof SaaS" change set:
     - Require `python3 scripts/mergeproof_saas_build_cu.py` to run clean
     - Archive `mergeproof_saas_build_summary.json` (e.g., `DevAge/monetization/runs/`)

---

## 5. Next Actions (P0 Priority)

1. **Create webhook/background job tests** (30 min)
   - Currently blocking overall readiness
   - Wire into Scientific Gate CI

2. **Wire CU into internal protocol** (15 min)
   - Add to Scientific Gate workflow as guardrail
   - Require exit code 0 for SaaS-related PRs

3. **Execute P0 monetization experiments** (ongoing)
   - Populate logs with real data
   - Validate EV calculations

4. **Enable GitHub Actions OR document local workflow** (15 min)
   - Currently wiring present but automation disabled
   - Document local-only workflow or enable Actions

Total P0 fix time: ~60 minutes (plus ongoing experiments)

---

## 6. Verdict

**Script is operational and ready to serve as canonical MergeProof SaaS-backed pilot readiness gate.**

**Current Status:** NOT READY (webhooks/jobs tests missing)  
**Foundation:** SOLID (core library, service definition, claims hygiene all operational)  
**Path to Ready:** Create webhook/job tests + wire into protocol

**When Overall OK = True:** Can honestly claim "MergeProof is ready for SaaS-backed pilot (guarded scope only)."

---

## 7. Abstract Page Schema (Future)

Once pilots execute and logs populate, can generate data-driven abstract page:

1. **Abstract / TL;DR:** "MergeProof is a SaaS-backed CI guardrail pilot..."
2. **Methods:** Harness checks, criteria for "healthy", bus events logging
3. **Results (from pilots):** N=XX PRs, pass rate A%→B%, time-to-green X→Y min
4. **Limitations:** Small N, limited tech stacks, requires human oversight
5. **How to enroll:** Simple CTA with form capture

All numbers must be computable from CI logs / pytest outputs / `bus/events.jsonl`.

---

**Status:** ✅ CU operational, ⚠️ wire into protocol, ❌ create missing tests

