# 🔬 Adversarial KEEP/INTEGRATE/OMIT Analysis - MergeProof Monetization Infrastructure

**Date:** 2025-11-21  
**Analyst:** CU2 (Dev/Claims Hygiene)  
**Mode:** Adversarial + Scientific + Statistical + Programmer  
**Scope:** MergeProof monetization loop, experiment config, validation, claims hygiene

---

## Executive Summary

**Overall Assessment:** ⚠️ **CRITICAL BUGS FOUND - INFRASTRUCTURE IS BROKEN**

**Findings:**
- ❌ **3 CRITICAL BUGS** that break core functionality
- ⚠️ **2 MATHEMATICAL ERRORS** in EV calculations
- ✅ **5 SOLID COMPONENTS** worth keeping
- ⚠️ **4 COMPONENTS** need integration/fixes

**Risk Level:** **P0 - INFRASTRUCTURE BROKEN**

---

## 🔴 CRITICAL BUGS (OMIT/REPAIR IMMEDIATELY)

### BUG #1: `log_outcome.py` Path Bug - **BREAKS ALL LOGGING**

**Location:** `scripts/log_outcome.py:37`

**Code:**
```python
experiments = data.get("mergeproof", {}).get("experiments", [])
```

**Problem:**
- YAML structure is `{"experiments": [...]}` NOT `{"mergeproof": {"experiments": [...]}}`
- Function **ALWAYS returns empty dict**
- This means `log_outcome.py` cannot find experiment metadata
- All logging attempts will fail to match experiment IDs

**Impact:**
- ❌ **ZERO execution data can be logged**
- ❌ **Monetization loop is completely broken**
- ❌ **No CSV logs can be generated**

**Fix:**
```python
experiments = data.get("experiments", [])  # Remove "mergeproof" wrapper
```

**Severity:** **P0 - CRITICAL**  
**Category:** **OMIT current code → INTEGRATE fix**

---

### BUG #2: Validation Report References Non-Existent Experiment

**Location:** `DevAge/monetization/validation_reports/VALIDATION_REPORT_mp_pilot_4k_example.yaml`

**Problem:**
- Report claims: `experiment_id: mp_pilot_4k_email_cto`
- Config has: `WARM_EMAIL_PROOF`, `LINKEDIN_DMS_WARM`, etc.
- **Experiment ID doesn't exist in config**

**Impact:**
- ❌ **Cannot link validation data to experiment config**
- ❌ **Autopilot cannot use this data**
- ❌ **Sprint planner cannot rank this experiment**

**Fix Options:**
1. **INTEGRATE:** Add `mp_pilot_4k_email_cto` as alias or new experiment
2. **OMIT:** Delete validation report as orphaned data
3. **INTEGRATE:** Map validation report to `WARM_EMAIL_PROOF` if it matches

**Severity:** **P1 - HIGH**  
**Category:** **OMIT orphaned report OR INTEGRATE mapping**

---

### BUG #3: Status Field Missing/Broken

**Location:** `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`

**Problem:**
- Verification claimed "1 running, 9 idea"
- Actual parsing shows **all experiments have `status: "NO_STATUS"`**
- Status field either:
  1. Not actually in YAML (despite claims)
  2. Wrong field name
  3. Parsing bug

**Impact:**
- ❌ **Sprint planner cannot filter by status**
- ❌ **Cannot distinguish "running" vs "idea" experiments**
- ❌ **Claims hygiene verification fails**

**Fix:**
- Verify actual YAML structure
- Add `status` field to all experiments
- Ensure consistent enum: `idea | running | candidate | production | pruned`

**Severity:** **P1 - HIGH**  
**Category:** **INTEGRATE status field validation**

---

## ⚠️ MATHEMATICAL ERRORS (INTEGRATE FIXES)

### ERROR #1: EV Calculation Mismatches

**Formula:** `EV = (leads × prob_call × prob_deal × revenue) / hours`

**Mismatches Found:**
1. **LINKEDIN_DMS_WARM:**
   - Calculated: 832.0 $/hr
   - Claimed: 720.0 $/hr
   - **Difference: +112 $/hr (15.6% overestimate)**

2. **LINKEDIN_DMS_COLD:**
   - Calculated: 262.5 $/hr
   - Claimed: 360.0 $/hr
   - **Difference: -97.5 $/hr (27% underestimate)**

3. **WARM_EMAIL_PROOF:**
   - Calculated: 660.0 $/hr
   - Claimed: 500.0 $/hr
   - **Difference: +160 $/hr (32% overestimate)**

**Possible Causes:**
1. Wrong formula (maybe using `baseline_ev_per_hour` from different calculation?)
2. Manual entry errors
3. Different probability model (maybe time-weighted?)

**Impact:**
- ⚠️ **Sprint planner ranks experiments incorrectly**
- ⚠️ **Business decisions based on wrong EV**
- ⚠️ **Autopilot allocates resources suboptimally**

**Fix:**
- **INTEGRATE:** Add validation script to check `baseline_ev_per_hour` matches formula
- **INTEGRATE:** Document formula clearly in config schema
- **INTEGRATE:** Auto-calculate EV if manual entry differs >5%

**Severity:** **P1 - HIGH**  
**Category:** **INTEGRATE validation + fix inconsistencies**

---

## ✅ KEEP (Solid Components)

### 1. Scientific Pruner Protected Directories ✅

**Location:** `scripts/scientific_pruner.py:108-127`

**Why Keep:**
- Correctly blocks auto-merge on monetization/billing paths
- Uses pattern matching (robust)
- Clear guardrail logic

**Code Quality:** **GOOD**

---

### 2. Claims Verification Framework ✅

**Location:** `scripts/verify_claim.py`

**Why Keep:**
- Proper separation of monetization vs service definition claims
- Warns about pricing/production mismatch (expected during setup)
- Checks for problematic phrases in docs

**Code Quality:** **GOOD**

---

### 3. Experiment Config Schema (Structure) ✅

**Location:** `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`

**Why Keep:**
- 10 experiments defined with consistent fields
- Includes Bayesian priors (alpha/beta) for Thompson Sampling
- Separates revenue experiments from validation guardrails
- 3 validation experiments correctly have `baseline_ev_per_hour: 0.0`

**Structure Quality:** **GOOD**  
**Data Quality:** **⚠️ BUGS** (see above)

---

### 4. Bus Event Logging Structure ✅

**Location:** `bus/events.jsonl`

**Why Keep:**
- JSONL format (append-only, correct)
- Recent `LEAD_CREATED` events have proper structure
- Includes experiment_id, timestamps, actor metadata

**Code Quality:** **GOOD**

---

### 5. Validation Report Format ✅

**Location:** `DevAge/monetization/validation_reports/VALIDATION_REPORT_mp_pilot_4k_example.yaml`

**Why Keep:**
- YAML structure is clear
- Includes execution metrics, derived metrics, status evaluation
- Has recommendation field

**Format Quality:** **GOOD**  
**Data Quality:** **❌ ORPHANED** (experiment ID doesn't exist)

---

## ⚠️ INTEGRATE (Fix/Enhance)

### 1. Monetization Sprint Script Import Error

**Location:** `scripts/monetization_sprint.py:26`

**Problem:**
```python
from scripts.monetization_paths import (...)  # ModuleNotFoundError
```

**Fix:**
- **INTEGRATE:** Fix import paths (use relative imports or fix PYTHONPATH)
- **INTEGRATE:** Add import validation in CI

**Severity:** **P1 - HIGH**

---

### 2. Delta Script Format Mismatch

**Location:** `DevAge/mergeproof_evals/compute_delta.py`

**Problem:**
- Baseline JSON has different structure than post-sprint JSON
- Script cannot compute deltas

**Fix:**
- **INTEGRATE:** Standardize JSON format between baseline/post-sprint
- **INTEGRATE:** Update delta script to handle both formats (backward compatible)

**Severity:** **P2 - MEDIUM**

---

### 3. Status Field Validation

**Location:** `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`

**Fix:**
- **INTEGRATE:** Add `status` field to ALL experiments
- **INTEGRATE:** Validate status enum in `check_monetization_config.py`
- **INTEGRATE:** Document status lifecycle in schema

**Severity:** **P1 - HIGH**

---

### 4. EV Calculation Validation

**Location:** Multiple (config + sprint script)

**Fix:**
- **INTEGRATE:** Add validation step to `check_monetization_config.py`:
  ```python
  calculated_ev = (leads * prob_call * prob_deal * revenue) / hours
  if abs(calculated_ev - claimed_ev) > 0.05 * claimed_ev:
      print(f"WARNING: EV mismatch for {id}: calculated={calculated_ev}, claimed={claimed_ev}")
  ```
- **INTEGRATE:** Auto-correct or fail config validation

**Severity:** **P1 - HIGH**

---

## 📊 OMIT (Remove/Quarantine)

### 1. Orphaned Validation Report

**Location:** `DevAge/monetization/validation_reports/VALIDATION_REPORT_mp_pilot_4k_example.yaml`

**Action:**
- **OMIT:** Move to `DevAge/monetization/validation_reports/_archived/` until experiment ID is added
- **OR:** Map to existing experiment and update `experiment_id` field

**Reason:** Cannot be used by autopilot without matching experiment ID

---

### 2. False Claims About Status Fields

**Location:** Verification reports claiming "1 running, 9 idea"

**Action:**
- **OMIT:** Remove false claims from verification reports
- **INTEGRATE:** Verify status fields actually exist before reporting

**Reason:** Misleading - status fields don't actually exist in YAML

---

## 🎯 PRIORITY MATRIX

| Component | Status | Priority | Action |
|-----------|--------|----------|--------|
| `log_outcome.py` path bug | ❌ BROKEN | **P0** | Fix immediately |
| Validation report orphan | ❌ ORPHANED | **P1** | Map or archive |
| Status field missing | ❌ BROKEN | **P1** | Add + validate |
| EV calculation mismatch | ⚠️ WRONG | **P1** | Fix + validate |
| Sprint script import | ⚠️ ERROR | **P1** | Fix import path |
| Delta script format | ⚠️ MISMATCH | **P2** | Standardize formats |
| Scientific Pruner | ✅ GOOD | Keep | No action |
| Claims Verification | ✅ GOOD | Keep | No action |
| Bus Logging | ✅ GOOD | Keep | No action |
| Config Schema | ✅ GOOD | Keep | Fix data bugs |

---

## 📋 ACTION ITEMS (Ordered by Priority)

### P0 - Critical (Fix Now)
1. **Fix `log_outcome.py` line 37:** Remove `"mergeproof"` wrapper
   ```python
   # BEFORE:
   experiments = data.get("mergeproof", {}).get("experiments", [])
   # AFTER:
   experiments = data.get("experiments", [])
   ```
2. **Test:** Run `log_outcome.py` with real experiment ID - verify it finds metadata

### P1 - High (Fix This Week)
3. **Add status fields** to all 10 experiments in YAML
4. **Validate EV calculations** - fix mismatches or document why they differ
5. **Fix sprint script import** error
6. **Map validation report** to existing experiment OR archive it

### P2 - Medium (Fix Next Sprint)
7. **Standardize delta script** JSON formats
8. **Add EV validation** to `check_monetization_config.py`

---

## 🔬 Scientific Assessment

**Hypothesis Testing Framework:** ⚠️ **BROKEN**

- Cannot test "running" vs "idea" experiments (status field broken)
- Cannot log outcomes (path bug breaks metadata lookup)
- Cannot validate EV claims (no validation script)

**Statistical Validity:** ⚠️ **SUSPECT**

- EV calculations have unexplained 15-32% mismatches
- No validation of probability estimates
- No confidence intervals on EV calculations

**Code Quality:** ⚠️ **MIXED**

- Good: Pruner, claims verification, bus logging
- Bad: Path bugs, import errors, missing fields

---

## 💰 Business Impact

**Revenue Risk:** **HIGH**

- Logging is broken → no execution data → autopilot cannot optimize
- EV mismatches → wrong experiment prioritization → wasted time
- Validation report orphaned → cannot learn from past experiments

**Legal/Compliance Risk:** **LOW**

- Claims verification works (good)
- No false public claims found (good)

**Technical Debt:** **HIGH**

- 3 critical bugs that break core functionality
- Mathematical inconsistencies suggest manual entry errors
- Missing validation suggests lack of automated checks

---

## 🎯 Recommendation

**IMMEDIATE (Next 2 Hours):**
1. Fix `log_outcome.py` path bug (P0)
2. Test logging with real experiment ID

**THIS WEEK:**
3. Add status fields to all experiments
4. Fix EV calculation mismatches
5. Fix sprint script import
6. Map or archive validation report

**NEXT SPRINT:**
7. Standardize delta script formats
8. Add comprehensive validation to config checker

**KEEP:**
- Scientific Pruner (good)
- Claims Verification (good)
- Bus Logging structure (good)
- Config schema structure (good, fix data)

---

**Analysis by:** CU2  
**Date:** 2025-11-21  
**Next Review:** After P0 fixes applied
