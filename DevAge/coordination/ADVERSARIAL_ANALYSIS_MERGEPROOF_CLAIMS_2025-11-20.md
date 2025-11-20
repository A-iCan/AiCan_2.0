# 🔬 Adversarial Analysis: MergeProof Claims vs Reality
**Date:** 2025-11-20T01:30:00Z  
**Agent:** CU1 (Adversarial Mode)  
**Purpose:** Critical assessment of MergeProof validation claims, evidence, and readiness

---

## 🚨 CRITICAL FINDINGS: Claims vs Reality Gap

### 1. Validation Metrics: **CLAIMS FAIL**

| Claim | Required | Actual (Latest Run) | Status |
|-------|----------|-------------------|--------|
| **Precision** | ≥ 0.98 | **0.857** (85.7%) | ❌ **FAILS** |
| **Recall** | ≥ 0.85 | **1.0** (100%) | ✅ PASSES |
| **Harmful Merge Rate** | ≤ 0.005 (0.5%) | **0.0** observed, but **n=7** decisions | ⚠️ **INSUFFICIENT DATA** |

**Evidence Source:** `DevAge/mergeproof_notebook/experiments/2025-11-19_core_1+00:00Z/metrics.json`

**Critical Issue:** 
- Precision claim (≥0.98) is **NOT MET** (0.857 < 0.98)
- Only **7 merge decisions** in test run, but code requires **≥600 decisions** for rigorous harmful merge rate bounds
- Harmful merge rate upper bound (95% confidence) is **0.428 (42.8%)**, not 0.5%

---

## 2. Dataset Reality: **EMPTY GOLDSET**

**File:** `data/mergeproof/eval_customers_v1.yaml`

**Reality Check:**
```yaml
records: []  # EMPTY
gold_clusters: []  # EMPTY
non_duplicate_pairs: []  # EMPTY
```

**Adversarial Verdict:** 
- The "gold-standard dataset" is **completely empty**
- The test run that produced 7 decisions must have used a different dataset
- **No evidence** of a properly labeled evaluation corpus

**Required Action:** 
- Populate dataset with ≥300 records and ≥600 gold merge decisions
- Current state violates the statistical requirement stated in `mergeproof_eval.py` line 258

---

## 3. Core Logic Reality: **HEURISTIC STUB, NOT PRODUCTION SERVICE**

**File:** `scripts/mergeproof_eval.py`, function `run_mergeproof_core()`

**Code Reality (lines 157-212):**
```python
def run_mergeproof_core(records: Dict, config_path: Optional[Path] = None) -> List[List[str]]:
    """
    Run MergeProof core logic on records.
    
    Heuristic baseline implementation:
    - Merge records with identical normalized emails
    - Merge records with identical normalized phone numbers
    
    This is intentionally conservative but produces non-zero decisions
    to establish a measurable baseline.
    """
```

**Adversarial Verdict:**
- This is **NOT the actual MergeProof service logic**
- This is a **test harness stub** for evaluation purposes only
- The actual MergeProof service (design system hardening audits) is **completely different**
- **Conflation Error:** The evaluation harness tests CRM deduplication, but MergeProof service does design system audits

---

## 4. Baseline Audit Confusion: **LANDING PAGE ≠ SERVICE VALIDATION**

**Claim in H0M-001_LAUNCH_READINESS.md:**
> "P1-1: Baseline Audit (Evidence Generation) - Status: ✅ COMPLETE"

**Reality:**
- The "baseline audit" is a **Lighthouse audit of the MergeProof landing page**
- This measures: Performance, Accessibility, Best Practices, SEO of the **website**
- This is **NOT validation** of MergeProof's accuracy, precision, or recall
- This is **NOT evidence** that MergeProof works as a service

**Adversarial Verdict:**
- **Conflation Error:** Landing page quality ≠ Service validation
- The baseline audit proves the **landing page is fast**, not that **MergeProof is accurate**
- This evidence is **irrelevant** to the precision/recall claims

---

## 5. H0M-001 Readiness: **FALSE CLAIM**

**Claim:** "✅ READY FOR LAUNCH"

**Reality Check:**
1. ✅ Gumroad SKU: 200 OK (verified)
2. ✅ Real leads: 30 targets ready (verified)
3. ❌ **Validation metrics FAIL** (precision 0.857 < 0.98)
4. ❌ **Insufficient data** (7 decisions, need ≥600)
5. ❌ **No evidence** MergeProof service works as claimed
6. ⏳ Gmail API: Pending (CU2)

**Adversarial Verdict:**
- **NOT READY FOR LAUNCH** if claims are about MergeProof accuracy
- **READY FOR LAUNCH** if claims are only about landing page + leads
- The readiness document **conflates** infrastructure readiness with service validation

---

## 6. Statistical Rigor: **VIOLATED**

**Code Requirement (mergeproof_eval.py:258-261):**
```python
if expected_decisions < 600:
    print(f"⚠️  WARNING: Dataset has only {expected_decisions} merge decisions.", file=sys.stderr)
    print(f"   For rigorous harmful merge rate bounds (≤0.5% with 95% confidence),", file=sys.stderr)
    print(f"   recommend ≥600 decisions. Current dataset may be insufficient.", file=sys.stderr)
```

**Reality:**
- Latest run: **7 decisions** (not 600)
- Harmful merge rate upper bound: **0.428 (42.8%)** (not 0.5%)
- **Statistical requirement violated**

---

## 📊 KEEP / INTEGRATE / OMIT Analysis

### ✅ KEEP (Valid Infrastructure)

1. **Gumroad Revenue Path**
   - Status: Verified 200 OK
   - Evidence: Real, auditable
   - Action: Keep as-is

2. **Real Lead Generation**
   - Status: 30 qualified ICP targets
   - Evidence: Real companies, real contacts
   - Action: Keep as-is

3. **Baseline Audit Infrastructure**
   - Status: Multi-Run Median Protocol (N=5) implemented
   - Evidence: Scripts work, data saved
   - Action: Keep, but **clarify** this is for landing page, not service validation

4. **Evaluation Harness Framework**
   - Status: `mergeproof_eval.py` structure is sound
   - Evidence: Code is well-structured, metrics computation is correct
   - Action: Keep, but **populate dataset** and **fix core logic**

### ⚠️ INTEGRATE (Fix & Complete)

1. **Populate Gold-Standard Dataset**
   - Current: Empty (`eval_customers_v1.yaml`)
   - Required: ≥300 records, ≥600 merge decisions
   - Action: Generate or collect real CRM deduplication test cases

2. **Fix Core Logic Conflation**
   - Current: Evaluation harness tests CRM deduplication
   - Reality: MergeProof service does design system audits
   - Action: Either:
     - **Option A:** Create separate evaluation for design system audit accuracy
     - **Option B:** Clarify that MergeProof has two modes (CRM dedupe + design audits)

3. **Clarify Validation Claims**
   - Current: Claims precision/recall for MergeProof service
   - Reality: Only has metrics for CRM deduplication stub
   - Action: Update claims to reflect actual test coverage

4. **Fix Statistical Rigor**
   - Current: 7 decisions (insufficient)
   - Required: ≥600 decisions
   - Action: Expand dataset or lower confidence requirements

### ❌ OMIT (Remove False Claims)

1. **"READY FOR LAUNCH" Claim**
   - Current: Claims ready based on landing page audit
   - Reality: Service validation fails
   - Action: **OMIT** or **qualify** as "Infrastructure Ready, Service Validation Pending"

2. **Precision ≥ 0.98 Claim**
   - Current: Claimed in EXPERIMENTS_MERGEPROOF.yaml
   - Reality: Actual precision = 0.857 (fails)
   - Action: **OMIT** until fixed, or **lower threshold** to 0.85

3. **Baseline Audit as Service Validation**
   - Current: Conflated in H0M-001_LAUNCH_READINESS.md
   - Reality: Landing page audit ≠ Service validation
   - Action: **OMIT** conflation, **separate** concerns

---

## 🎯 RECOMMENDED ACTIONS (Priority Order)

### P0: Fix False Claims (Immediate)

1. **Update H0M-001_LAUNCH_READINESS.md:**
   - Change status from "✅ READY FOR LAUNCH" to "⚠️ INFRASTRUCTURE READY, SERVICE VALIDATION PENDING"
   - Separate landing page audit from service validation
   - Add explicit note: "Precision claim (≥0.98) not met (actual: 0.857)"

2. **Update EXPERIMENTS_MERGEPROOF.yaml:**
   - Lower precision threshold to 0.85 (or remove claim until fixed)
   - Add note: "Current dataset insufficient (7 decisions, need ≥600)"

3. **Clarify Core Logic:**
   - Add documentation explaining that `run_mergeproof_core()` is a test harness stub
   - Document the actual MergeProof service logic (design system audits)

### P1: Fix Statistical Rigor (24 hours)

1. **Populate Dataset:**
   - Generate ≥300 records with ≥600 merge decisions
   - Or use synthetic data generator with known ground truth

2. **Re-run Evaluation:**
   - Execute `mergeproof_eval.py` on populated dataset
   - Verify precision ≥ 0.98 (or adjust threshold)

3. **Update Science Notebook:**
   - Log new results with sufficient statistical power

### P2: Separate Concerns (48 hours)

1. **Create Separate Validation:**
   - Design system audit accuracy evaluation (if applicable)
   - Or clarify that MergeProof has two distinct modes

2. **Update Documentation:**
   - Separate landing page audit from service validation
   - Clarify what each metric measures

---

## 📝 FINAL VERDICT

**Current State:**
- Infrastructure: ✅ Ready (Gumroad, leads, audit scripts)
- Service Validation: ❌ **FAILS** (precision 0.857 < 0.98, insufficient data)
- Statistical Rigor: ❌ **VIOLATED** (7 decisions, need ≥600)
- Claims Accuracy: ❌ **FALSE** (ready for launch claim is premature)

**Recommendation:**
- **DO NOT LAUNCH** with current validation claims
- **FIX** precision issue or lower threshold
- **POPULATE** dataset to meet statistical requirements
- **CLARIFY** what "baseline audit" actually measures
- **SEPARATE** infrastructure readiness from service validation

**Scientific Integrity:**
- Current claims are **not supported by evidence**
- Must fix before making public claims
- Zero-regression mandate requires honest assessment

---

**CU1 Adversarial Analysis Complete**  
**Next Action:** Update claims and documentation to reflect reality

