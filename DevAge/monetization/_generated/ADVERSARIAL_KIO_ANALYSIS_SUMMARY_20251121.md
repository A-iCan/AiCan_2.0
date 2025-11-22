# 🔬 Adversarial KEEP/INTEGRATE/OMIT Analysis - Executive Summary

**Date:** 2025-11-21  
**Analyst:** CU2 (Dev/Claims Hygiene)  
**Mode:** Adversarial + Scientific + Statistical + Programmer

---

## 🎯 TL;DR

**3 CRITICAL BUGS FIXED:**
1. ✅ **FIXED:** `log_outcome.py` path bug (was looking for non-existent "mergeproof" wrapper)
2. ✅ **FIXED:** Added `status` fields to all 10 experiments
3. ⚠️ **REMAINING:** Validation report references non-existent experiment ID

**2 MATHEMATICAL ERRORS IDENTIFIED:**
- EV calculations don't match claimed values (15-32% differences)
- Need validation script to catch future errors

**5 SOLID COMPONENTS KEEP:**
- Scientific Pruner (protected directories)
- Claims Verification Framework
- Bus Event Logging Structure
- Experiment Config Schema Structure
- Validation Report Format

---

## 🔴 CRITICAL BUGS (Status)

### ✅ BUG #1: `log_outcome.py` Path Bug - **FIXED**

**Fix Applied:**
```python
# BEFORE (BROKEN):
experiments = data.get("mergeproof", {}).get("experiments", [])

# AFTER (FIXED):
experiments = data.get("experiments", [])
```

**Verification:**
- ✅ `load_experiment_metadata('WARM_EMAIL_PROOF')` now works
- ✅ Returns correct channel: "Warm email outreach"

**Impact:** Logging can now work (was completely broken)

---

### ✅ BUG #2: Status Field Missing - **FIXED**

**Fix Applied:**
- Added `status: "running"` to `WARM_EMAIL_PROOF`
- Added `status: "idea"` to all 9 other experiments

**Verification:**
- ✅ Status distribution: 1 running, 9 idea

**Impact:** Sprint planner can now filter by status

---

### ⚠️ BUG #3: Validation Report Orphan - **NEEDS ACTION**

**Problem:**
- Report references `mp_pilot_4k_email_cto` (doesn't exist in config)
- Config has: `WARM_EMAIL_PROOF`, `LINKEDIN_DMS_WARM`, etc.

**Options:**
1. **Map:** Update report `experiment_id` to `WARM_EMAIL_PROOF` if it matches
2. **Archive:** Move to `_archived/` until experiment added
3. **Create:** Add `mp_pilot_4k_email_cto` as new experiment

**Action Required:** CU1 to decide mapping

---

## ⚠️ MATHEMATICAL ERRORS (Identified, Needs Fix)

### ERROR #1: EV Calculation Mismatches

**Formula:** `EV = (leads × prob_call × prob_deal × revenue) / hours`

**Mismatches:**
- LINKEDIN_DMS_WARM: 832.0 vs 720.0 (+112, +15.6%)
- LINKEDIN_DMS_COLD: 262.5 vs 360.0 (-97.5, -27%)
- WARM_EMAIL_PROOF: 660.0 vs 500.0 (+160, +32%)

**Possible Causes:**
1. Manual entry errors
2. Different probability model
3. Time-weighted adjustments

**Action Required:**
- Add validation to `check_monetization_config.py`
- Document formula clearly
- Auto-correct or flag mismatches >5%

---

## ✅ KEEP (Solid Components)

### 1. Scientific Pruner ✅
- Protected directories logic: **GOOD**
- Auto-merge protection: **GOOD**

### 2. Claims Verification ✅
- Moneti
zation vs service claims: **GOOD**
- Pricing/production warnings: **GOOD**

### 3. Bus Event Logging ✅
- JSONL format: **GOOD**
- Event structure: **GOOD**

### 4. Experiment Config Schema ✅
- Structure: **GOOD**
- Bayesian priors: **GOOD**
- Validation guardrails: **GOOD**

### 5. Validation Report Format ✅
- YAML structure: **GOOD**
- Metrics structure: **GOOD**

---

## ⚠️ INTEGRATE (Needs Fix/Enhancement)

### 1. EV Validation Script ⚠️
**Action:** Add to `check_monetization_config.py`

### 2. Sprint Script Import Error ⚠️
**Action:** Fix import paths in `monetization_sprint.py`

### 3. Delta Script Format ⚠️
**Action:** Standardize baseline/post-sprint JSON formats

### 4. Validation Report Mapping ⚠️
**Action:** Map orphaned report to existing experiment

---

## 📊 PRIORITY MATRIX

| Component | Status | Priority | Action |
|-----------|--------|----------|--------|
| `log_outcome.py` path bug | ✅ FIXED | P0 | ✅ Done |
| Status field missing | ✅ FIXED | P0 | ✅ Done |
| Validation report orphan | ⚠️ OPEN | P1 | CU1 to map |
| EV calculation mismatch | ⚠️ IDENTIFIED | P1 | Add validation |
| Sprint script import | ⚠️ ERROR | P1 | Fix import path |
| Delta script format | ⚠️ MISMATCH | P2 | Standardize formats |
| Scientific Pruner | ✅ GOOD | Keep | No action |
| Claims Verification | ✅ GOOD | Keep | No action |

---

## 🎯 NEXT ACTIONS

### Immediate (P0 - Done ✅)
1. ✅ Fix `log_outcome.py` path bug
2. ✅ Add status fields to all experiments

### This Week (P1)
3. Map validation report to existing experiment
4. Add EV validation to config checker
5. Fix sprint script import error

### Next Sprint (P2)
6. Standardize delta script formats
7. Document EV calculation formula

---

**Analysis Complete:** 2025-11-21  
**Critical Bugs Fixed:** 2/3  
**Remaining Issues:** 1 orphaned report, EV mismatches

