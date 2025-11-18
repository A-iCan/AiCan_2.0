# MergeProof Validation: Quick Start Guide
**Purpose:** Get validation harness running and producing metrics  
**Time:** 15 minutes

---

## Prerequisites

```bash
# Install dependencies
pip install PyYAML

# Ensure scripts are executable
chmod +x scripts/mergeproof_eval.py scripts/verify_claim.py
```

---

## Step 1: Review Claims Specification

**File:** `DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.md`

**Claims Defined:**
- **Q1:** Precision ≥ 85% (85% of reported issues are valid)
- **Q2:** Recall ≥ 70% (70% of major issues found)
- **Q3:** Regression Rate ≤ 5% (5% max regression rate)
- **Q4:** Improvement Rate ≥ 80% (80% of audits show improvement)

---

## Step 2: Populate Evaluation Dataset

**File:** `data/mergeproof_eval_dataset.yaml`

**Current Status:** 1 example repository (needs n≥30 for statistical significance)

**To Add Repositories:**

```yaml
repositories:
  - id: "repo_002"
    name: "Your React App"
    url: "https://github.com/your-org/your-app"
    type: "react"
    storybook_url: "https://your-app.github.io/storybook"
    
    baseline_metrics:
      lighthouse_performance: 68
      lighthouse_accessibility: 82
      wcag_violations: 15
      privacy_headers_present: false
    
    gold_issues:
      - id: "issue_004"
        category: "performance"
        severity: "P1"
        description: "Large bundle size"
        file: "src/index.js"
        line: 1
        fix_suggestion: "Code splitting"
    
    expected_improvements:
      lighthouse_performance: 78  # +10 points
      lighthouse_accessibility: 88  # +6 points
      wcag_violations: 10  # -5 violations
```

**Process for Each Repository:**
1. Run manual expert audit to identify issues
2. Measure baseline metrics (Lighthouse, a11y, privacy)
3. Document gold-standard issues
4. Apply manual fixes
5. Measure expected improvements
6. Add to dataset

**Target:** n≥30 repositories (1-2 weeks of work)

---

## Step 3: Run Evaluation Harness

```bash
# Run evaluation
python scripts/mergeproof_eval.py \
  --dataset data/mergeproof_eval_dataset.yaml \
  --config DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml \
  --output-json DevAge/monetization/metrics/MERGEPROOF_EVAL_$(date +%Y%m%d).json \
  --output-md DevAge/coordination/MERGEPROOF_VALIDATION_ANALYSIS.md
```

**Outputs:**
- **JSON:** `DevAge/monetization/metrics/MERGEPROOF_EVAL_YYYYMMDD.json` (for CI)
- **Markdown:** `DevAge/coordination/MERGEPROOF_VALIDATION_ANALYSIS.md` (for humans)

---

## Step 4: Verify Claims

```bash
# Verify against latest metrics
python scripts/verify_claim.py --product MERGEPROOF

# Verify against specific metrics file
python scripts/verify_claim.py --product MERGEPROOF --metrics DevAge/monetization/metrics/MERGEPROOF_EVAL_YYYYMMDD.json

# Strict mode (exit with error if claims fail)
python scripts/verify_claim.py --product MERGEPROOF --strict
```

**Expected Output:**
```
🔍 Verifying claims for MERGEPROOF
============================================================

📊 Loading metrics from: DevAge/monetization/metrics/MERGEPROOF_EVAL_YYYYMMDD.json
   Run ID: 2025-11-18T...
   Dataset: mergeproof_eval_v1

✅ Verifying claims...

✅ PASSED (4 claims):
   Q1: Issue detection precision = 90.00% (≥ 85.00%) ✅
   Q2: Issue detection recall = 75.00% (≥ 70.00%) ✅
   Q3: Regression rate = 2.00% (≤ 5.00%) ✅
   Q4: Improvement rate = 85.00% (≥ 80.00%) ✅

📈 Summary: 4/4 claims passed

✅ All claims passed!
```

---

## Step 5: CI Integration (Automatic)

**File:** `.github/workflows/aican-scientific-gate.yml`

**Status:** ✅ Already integrated (Guardrail 3b)

**Behavior:**
- Runs automatically on PRs that touch MergeProof files
- Currently non-blocking (`|| true`) until dataset is populated
- Will become blocking once n≥30 and metrics are validated

**To Make Blocking:**
1. Populate dataset with n≥30 repositories
2. Remove `|| true` from CI workflow
3. Validation will fail CI if claims don't pass

---

## Step 6: Next Steps (Required for Full Validation)

### Phase 1: Dataset Population (P0) - 1-2 weeks

**Goal:** n≥30 repositories with known issues

**Actions:**
1. Add your own public repositories
2. Run manual expert audits
3. Document gold-standard issues
4. Measure baseline and expected improvements
5. Add to dataset

**Timeline:** 2-3 repositories per day = 10-15 days

---

### Phase 2: Issue Matching Implementation (P0) - 2-3 days

**Current:** Metrics are stubs (assumed values)

**Required:**
1. Implement issue matching logic in `compute_metrics()`
2. Match predicted issues to gold issues (by file/line/category)
3. Count TP, FP, FN
4. Compute real precision/recall

**File to Modify:** `scripts/mergeproof_eval.py`

---

### Phase 3: Real Metric Capture (P0) - 1 week

**Current:** Metrics are stubs (assumed improvements)

**Required:**
1. Integrate Lighthouse CI into evaluation harness
2. Run accessibility checks (axe-core) on baseline and PR branch
3. Capture actual before/after deltas
4. Compute real regression_rate and improvement_rate

**Files to Modify:**
- `scripts/mergeproof_eval.py` - Add metric capture logic
- `aican/agents/dsm_audit_coordinator.py` - Return actual metrics

---

### Phase 4: CI Enforcement (P1) - After dataset populated

**Current:** Validation runs but is non-blocking

**Actions:**
1. Remove `|| true` from CI workflow
2. Make validation fail CI if claims don't pass
3. Update claims thresholds if needed based on real data

---

## Verification Checklist

**Before claiming "rigorously validated":**

- [ ] Dataset has n≥30 repositories
- [ ] Issue matching implemented (real precision/recall)
- [ ] Real metric capture implemented (actual Lighthouse/a11y deltas)
- [ ] CI validation is blocking (not `|| true`)
- [ ] All claims pass on real data

**Current Status:** ⚠️ Framework ready, validation pending

---

## Troubleshooting

### "No metrics found"
**Solution:** Run `mergeproof_eval.py` first to generate metrics

### "Dataset not found"
**Solution:** Ensure `data/mergeproof_eval_dataset.yaml` exists and has repositories

### "MergeProof core logic not available"
**Solution:** Install dependencies or run in stub mode (metrics will be stubbed)

### "Claims fail"
**Solution:** 
- Check actual metrics in JSON file
- Review claims thresholds in `MERGEPROOF_CLAIMS_SPEC.md`
- Adjust thresholds if needed (and document why)

---

## Example Workflow

```bash
# 1. Add repository to dataset
vim data/mergeproof_eval_dataset.yaml

# 2. Run evaluation
python scripts/mergeproof_eval.py \
  --dataset data/mergeproof_eval_dataset.yaml \
  --config DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml \
  --output-json DevAge/monetization/metrics/MERGEPROOF_EVAL_$(date +%Y%m%d).json \
  --output-md DevAge/coordination/MERGEPROOF_VALIDATION_ANALYSIS.md

# 3. Verify claims
python scripts/verify_claim.py --product MERGEPROOF --strict

# 4. Review report
cat DevAge/coordination/MERGEPROOF_VALIDATION_ANALYSIS.md
```

---

## Status Summary

**Framework:** ✅ Complete and tested  
**Dataset:** ⚠️ 1 repository (needs n≥30)  
**Issue Matching:** ⚠️ Stubbed (needs implementation)  
**Metric Capture:** ⚠️ Stubbed (needs implementation)  
**CI Integration:** ✅ Integrated (non-blocking)  

**Can Claim "Rigorously Validated"?** ❌ Not yet (needs dataset population and implementation)

**Can Claim "Validation Framework Ready"?** ✅ Yes (framework complete, ready for dataset)

---

**Last Updated:** 2025-11-18

