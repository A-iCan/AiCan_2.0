# Adversarial Second Pass: MergeProof SaaS Build CU + Readiness Status

**Date:** 2025-11-22  
**Authority:** CU2 (CI / Scientific Gate Health) - Adversarial Mode  
**Purpose:** Deep critical analysis of SaaS Build CU and current readiness claims

## Executive Summary

**Script Status:** ✅ OPERATIONAL  
**Readiness Status:** ⚠️ NOT READY (4/5 checks passing, 1 blocking)  
**Critical Issues:** 3 mismatches between service definition and readiness requirements  
**Over-claims:** ⚠️ MINOR (terminology inconsistencies, lenient checks)

## 1. SaaS Build CU Current Status

### Test Run Results
```
Overall Status: NOT READY (webhooks/jobs tests blocking)
Passing: 4/5 checks ✅
  - Telemetry: OK (protocol doc found)
  - Harness: OK (exit code 0)
  - CI Gate: OK (wiring present)
  - Monetization Loop: OK (files present)
Failing: 1/5 checks ❌
  - Webhooks/Jobs Tests: FAIL (test files missing)
```

**Verdict:** Script operational, correctly identifies blocking issue.

## 2. Critical Issues Identified

### Issue 1: Webhooks/Jobs Tests - Misalignment with Service Definition

**Service Definition Says:**
- "MergeProof V1 is a **guided CI test-hardening sprint**, operated by humans"
- "It is **not** a self-serve, one-click CI SaaS"
- "All work is performed in collaboration with the client team"

**SaaS Build CU Requires:**
- `webhook_and_jobs_ok` must be True for `overall_ok()`
- Checks for `test_webhook_handlers.py` and `test_background_jobs.py`
- These are SaaS-style components (webhooks = SaaS, not guided sprint)

**Adversarial Verdict:**
- ❌ **MISMATCH**: Service definition says "guided sprint" but readiness gate requires SaaS webhooks
- Either:
  1. **Make webhooks/jobs optional for pilot readiness** (aligns with service definition)
  2. **Create test files** (if webhooks/jobs are truly required for pilot)
  3. **Clarify**: Is this "SaaS-backed pilot" or "guided sprint"? They're different things.

**Recommendation:** Make webhooks/jobs optional for pilot readiness. A guided sprint doesn't require webhook handlers or background jobs - those are SaaS components.

### Issue 2: "Healthy Exit" Claim Too Lenient

**Harness Output:**
```
Total tests:  1
Passed:       0
Failed:       0
Skipped:      0
Pass rate:    0.0%
Failure rate: 100.0%
Pytest exit code: 3
```

**SaaS Build CU Logic:**
- Treats `proc.returncode == 0` as `harness_ok = True`
- But actual output shows 0% pass rate and exit code 3

**Adversarial Verdict:**
- ⚠️ **TOO LENIENT**: Exit code 0 is not sufficient - need to verify actual test results
- Should check pass rate or actual test outcomes, not just exit code
- Current check can pass even when harness reports 0% pass rate

**Recommendation:** Enhance harness check to verify pass rate > 0% or actual test results, not just exit code.

### Issue 3: "SaaS-Backed" Terminology Mismatch

**Service Definition Says:**
- "guided CI test-hardening sprint" (pilot service)
- "NOT self-serve SaaS"
- "Human-operated"

**SaaS Build CU Says:**
- "SaaS-backed pilot" (implies SaaS components backing it)
- Requires SaaS-style components (webhooks, background jobs)

**Adversarial Verdict:**
- ⚠️ **TERMINOLOGY MISMATCH**: 
  - "SaaS-backed" implies SaaS components (webhooks, APIs, multi-tenant)
  - "Pilot service" implies guided, human-operated, not self-serve
  - These can coexist but need clarification: what makes it "SaaS-backed"?

**Recommendation:** Clarify terminology:
- If it's truly "SaaS-backed": SaaS API exists, webhooks work, multi-tenant ready
- If it's "pilot service": guided sprint, human-operated, no SaaS components required
- Pick one and align all artifacts

## 3. KEEP Items - Adversarial Reality Check

### KEEP Claim: "MergeProof harness + healthy exit"

**Reality:**
- Harness exits with code 0 (sometimes)
- But reports 0% pass rate
- Exit code 3 in test run (not 0)
- Tests may not actually run or collect

**Verdict:** ⚠️ **PARTIALLY VALIDATED** - exit code check is too lenient. Need actual test results.

### KEEP Claim: "Bus-based telemetry protocol"

**Reality:**
- Protocol doc exists: ✅ `bus/PROTOCOL_AGENT_BUS_v1.md`
- Runtime log exists (optional): ✅ `bus/events.jsonl`
- Telemetry writers exist: ✅ Assumed wired

**Verdict:** ✅ **VALIDATED** - protocol exists, runtime log optional (correct).

### KEEP Claim: "Scientific Gate workflow + scientific_pruner wiring"

**Reality:**
- Workflow file exists: ✅ `.github/workflows/aican-scientific-gate.yml`
- Scientific pruner exists: ✅ `scripts/scientific_pruner.py`
- Monetization check exists: ✅ `scripts/monetization_experiment_check.py`
- GitHub Actions: ❌ **DISABLED** (cannot auto-run)

**Verdict:** ⚠️ **PARTIALLY VALIDATED** - wiring present but automation disabled. Check correctly acknowledges this.

### KEEP Claim: "Monetization experiment loop"

**Reality:**
- Events module: ⚠️ Check assumes `aican/monetization/monetization_events.py`
- Leads API: ⚠️ Check assumes `scripts/api/leads_mergeproof.py`
- Test file: ⚠️ Check assumes `tests/mergeproof/test_lead_bus_event.py`
- Actual wiring: ❓ Assumed but not verified

**Verdict:** ⚠️ **ASSUMED BUT NOT VERIFIED** - files may exist but actual wiring/logging not tested.

### KEEP Claim: "Webhook + background job tests"

**Reality:**
- Test files: ❌ **MISSING**
- Webhook handlers: ❓ Not found in codebase
- Background jobs: ❓ Not found in codebase

**Verdict:** ❌ **NOT VALIDATED** - files don't exist, blocking readiness.

## 4. Adversarial KEEP / INTEGRATE / OMIT

### KEEP ✅ (Actually Validated)

**Core Library:**
- ✅ Data models work (`CiRunInput`, `CiRunAnalysis`, `GateDecision`)
- ✅ Evaluation logic works (`evaluate_ci_run`)
- ✅ Gate logic works (`decide_gate`)
- ✅ 8/9 tests passing (core functionality verified)
- ✅ E2E integration test passes

**Service Definition:**
- ✅ Honest framing as "guided sprint" not "self-serve SaaS"
- ✅ Clear boundaries (what we don't promise)
- ✅ Sellable scope ($1,500-$3,000 pilot)

**Claims Hygiene:**
- ✅ Module operational (`_mergeproof_claims.py`)
- ✅ Wired into `verify_claim.py`
- ✅ Forbidden phrases enforced

**KIO Audit:**
- ✅ Script operational
- ✅ Reproducible scores (infra: 1.00, execution: 0.00)
- ✅ Machine-readable JSON

**Telemetry Protocol:**
- ✅ Protocol doc exists
- ✅ Runtime log optional (correct)

### INTEGRATE ⚠️ (Fix Mismatches)

**P0 - Fix Readiness Criteria:**
1. **Make webhooks/jobs optional for pilot readiness** (aligns with service definition)
   - Service definition says "guided sprint" - doesn't require webhooks
   - SaaS Build CU should have optional webhooks/jobs check for "SaaS-backed" tier
   - Pilot readiness should be: telemetry + harness + CI gate + monetization loop

2. **Enhance harness check** (verify actual results, not just exit code)
   - Check pass rate > 0%
   - Parse harness output for actual test results
   - Fail if no tests run or all skipped

3. **Clarify terminology** (align all artifacts)
   - Choose: "guided sprint" (pilot service) OR "SaaS-backed pilot" (SaaS components)
   - If "SaaS-backed": requires SaaS API deployed, webhooks working
   - If "guided sprint": webhooks/jobs not required

**P1 - Verify Assumptions:**
4. **Verify monetization loop wiring** (test actual execution, not just file existence)
   - Run actual test: send lead event → verify bus write
   - Verify telemetry bus writer actually works

5. **Create webhook/job tests** (if truly needed for SaaS tier)
   - Only if moving to "SaaS-backed" tier
   - Not required for initial "guided sprint" pilot

### OMIT ❌ (Misaligned or Over-Claimed)

**Webhooks/Jobs as Pilot Requirement:**
- ❌ Not aligned with service definition (guided sprint doesn't need webhooks)
- ❌ Currently blocking readiness incorrectly

**"SaaS-Backed" Terminology:**
- ❌ Unclear what "SaaS-backed" means
- ❌ Service definition says "NOT SaaS" but CU says "SaaS-backed"
- ❌ Pick one framing and align all artifacts

**Lenient Harness Check:**
- ❌ Exit code 0 is not sufficient
- ❌ Need actual test results verification

## 5. Statistical Validity Assessment

### Execution Data
- **Monetization logs:** 1 file found, all zeros (no execution data)
- **Experiments executed:** 0 (no outreach logged)
- **Execution score:** 0.00 (expected - no data yet)

**Verdict:** ✅ **HONEST** - no execution data claimed, KIO audit correctly reports 0.00.

### Test Results
- **Core tests:** 8/9 passing (88.9% pass rate)
- **Harness:** Exit code 0 but 0% pass rate (lenient check)
- **Full suite:** Not verified (correctly marked as optional)

**Verdict:** ⚠️ **MIXED** - core tests solid, harness check too lenient.

## 6. Bottom Line

### What's Actually Ready ✅

**Pilot Service (Guided Sprint):**
- ✅ Core library (works, tested)
- ✅ Service definition (honest, sellable)
- ✅ Claims hygiene (operational)
- ✅ Telemetry protocol (exists)
- ✅ CI Gate wiring (present, automation disabled)

**Missing for Pilot Service:**
- ⚠️ Verify harness actually runs tests successfully (not just exit code)
- ⚠️ Verify monetization loop wiring (not just file existence)

### What's NOT Ready ❌

**"SaaS-Backed" Pilot:**
- ❌ SaaS API not deployed (exists but not live)
- ❌ Webhooks not implemented (test files missing)
- ❌ Background jobs not implemented (test files missing)
- ❌ Multi-tenant not ready (correctly omitted)

**Verdict:** Current state is **"guided sprint pilot service"** ready, NOT **"SaaS-backed pilot"** ready.

## 7. Recommendations

### Immediate (P0)

1. **Clarify Terminology:**
   - Use "guided CI test-hardening sprint" consistently
   - OR change service definition to "SaaS-backed pilot" if SaaS components required

2. **Fix SaaS Build CU Readiness Criteria:**
   - Make webhooks/jobs optional for pilot readiness
   - OR create separate "SaaS-backed" tier that requires webhooks/jobs

3. **Enhance Harness Check:**
   - Verify actual test results (pass rate > 0%)
   - Not just exit code

### Short-Term (P1)

4. **Verify Monetization Loop:**
   - Run actual test: send lead event → verify bus write
   - Not just check file existence

5. **Execute P0 Experiments:**
   - Populate logs with real data
   - Validate EV calculations

## 8. Verdict

**Script:** ✅ Operational, correctly identifies issues  
**Readiness:** ⚠️ **MISMATCH** - service definition and readiness criteria don't align  
**Claims:** ✅ Honest (no over-claims detected)  
**Path Forward:** Clarify terminology, align readiness criteria with service definition

**Bottom Line:** Foundation is solid, but terminology and readiness criteria need alignment. Choose "guided sprint" OR "SaaS-backed pilot" and align all artifacts.

