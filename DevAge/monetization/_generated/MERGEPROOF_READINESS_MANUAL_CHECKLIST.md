# MergeProof Readiness Manual Checklist

**Date:** 2025-11-21  
**For:** CU2 (Dev/Claims Hygiene)  
**Purpose:** Adversarial manual checks to verify MergeProof readiness

---

## Prerequisites

```bash
# Navigate to repo root
cd /path/to/A-iCan/AiCan_2.0

# Ensure you're on main branch
git checkout main
git pull origin main
```

---

## 1. Repo & Scientific Gate Sanity

### Commands

```bash
# Check current branch and status
git status
git checkout main
git pull origin main

# Verify workflow exists
ls .github/workflows/aican-scientific-gate.yml

# Inspect workflow for pruner invocation
sed -n '1,200p' .github/workflows/aican-scientific-gate.yml

# Verify pruner script exists
sed -n '1,200p' scripts/scientific_pruner.py
```

### Checks

- ✅ **Gate workflow exists**
- ✅ **Workflow invokes `scripts/scientific_pruner.py`** (look for `scientific_pruner` in workflow)
- ✅ **No TODOs or commented-out invocations** where pruner is "planned but dead"
- ✅ **Pruner script exists and is runnable**

### Failure Modes

- ❌ **Workflow missing** → FAIL (infrastructure broken)
- ❌ **Pruner not invoked** → FAIL (gate is theater, not enforcement)
- ⚠️ **Pruner commented out** → WARN → escalate to FAIL

---

## 2. MergeProof Experiment Config

### Commands

```bash
# Inspect experiment config
sed -n '1,260p' DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml

# Count experiments
grep -E "^\s*- id:" DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | wc -l

# Check for specific experiment IDs
grep -n "mp_ci_starter_399\|WARM_EMAIL_PROOF" DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml

# Verify config validator passes
python3 scripts/check_monetization_config.py
```

### Checks

- ✅ **10 experiments exist** (as CU2 claimed)
- ✅ **All experiments have `id` and `status` fields**
- ✅ **Statuses reflect reality:**
  - `idea` = not yet tested
  - `running` = currently executing
  - `candidate` = has validation data, under review
  - `production` = **ONLY if n≥30 and validated=true**
- ✅ **Config validator passes** (exits 0)

### Failure Modes

- ❌ **<10 experiments** → FAIL (CU2 claim was false)
- ❌ **Missing status fields** → FAIL (status lifecycle broken)
- ❌ **`production` status without validation** → FAIL (premature promotion)
- ⚠️ **Config validator fails** → FAIL (schema broken)

---

## 3. Monetization Logs and Validation Reports

### Commands

```bash
# Check monetization directory structure
ls -la DevAge/monetization/

# Check for monetization logs
ls DevAge/monetization/monetization_log_*.csv 2>/dev/null || echo "❌ No monetization logs found"

# Check validation reports directory
ls DevAge/monetization/validation_reports/ 2>/dev/null || echo "❌ No validation_reports directory"

# Inspect most recent log (check for data rows, not just headers)
if [ -f DevAge/monetization/monetization_log_*.csv ]; then
    LATEST_LOG=$(ls -t DevAge/monetization/monetization_log_*.csv | head -n 1)
    echo "Inspecting: $LATEST_LOG"
    head -n 5 "$LATEST_LOG"
    ROW_COUNT=$(wc -l < "$LATEST_LOG")
    echo "Total rows: $ROW_COUNT (should be >1 for data rows)"
fi

# Check for validation reports
ls DevAge/monetization/validation_reports/*.yaml 2>/dev/null || echo "❌ No validation reports found"
```

### Checks

- ✅ **At least one `monetization_log_*.csv` exists**
- ✅ **Log has data rows** (not just headers, row count > 1)
- ✅ **Validation reports directory exists**
- ⚠️ **At least one validation report exists** (soft check for initial setup)

### Failure Modes

- ❌ **No monetization logs** → FAIL (execution = 0, infrastructure only)
- ❌ **Logs are empty (header only)** → FAIL (no data collected)
- ⚠️ **No validation reports** → WARN (expected during initial setup, escalate if persists)

---

## 4. Internal Case Study Artifacts

### Commands

```bash
# Check case study directory
ls -la DevAge/mergeproof_evals/ 2>/dev/null || echo "❌ No mergeproof_evals directory"

# Check for baseline JSON
ls DevAge/mergeproof_evals/*baseline*.json 2>/dev/null || echo "❌ No baseline JSON found"

# Check for post-sprint JSON (multiple possible locations)
ls DevAge/mergeproof_evals/*post_sprint*.json 2>/dev/null || \
ls DevAge/mergeproof_evals/*post-sprint*.json 2>/dev/null || \
ls DevAge/monetization/_generated/*post_sprint*.json 2>/dev/null || \
echo "❌ No post-sprint JSON found"

# Validate JSON structure
if [ -f DevAge/mergeproof_evals/*baseline*.json ]; then
    BASELINE=$(ls DevAge/mergeproof_evals/*baseline*.json | head -n 1)
    echo "Validating baseline: $BASELINE"
    python3 -c "import json; json.load(open('$BASELINE'))" && echo "✅ Valid JSON" || echo "❌ Invalid JSON"
fi

# Check delta script exists
ls DevAge/mergeproof_evals/compute_delta.py 2>/dev/null || echo "⚠️  Delta script missing"
```

### Checks

- ✅ **Baseline JSON exists** (in `DevAge/mergeproof_evals/`)
- ✅ **Post-sprint JSON exists** (in `DevAge/mergeproof_evals/` or `DevAge/monetization/_generated/`)
- ✅ **Both JSONs are valid** (parse without errors)
- ✅ **Both JSONs contain required keys:** `total_tests`, `tests_failed`
- ✅ **Delta script exists** (`DevAge/mergeproof_evals/compute_delta.py`)

### Failure Modes

- ❌ **Missing baseline JSON** → FAIL (case study not reproducible)
- ❌ **Missing post-sprint JSON** → FAIL (case study not reproducible)
- ❌ **Invalid JSON** → FAIL (artifacts corrupted)
- ❌ **Missing required keys** → FAIL (incomplete artifacts)

---

## 5. Claims Hygiene

### Commands

```bash
# Run claims verifier
python3 scripts/verify_claim.py --strict

# Manual grep for banned phrases
echo "=== Checking for banned phrases ==="

echo "1. 'production-ready MergeProof':"
rg "production-ready MergeProof" . --type markdown --type html 2>/dev/null || echo "  ✅ Not found"

echo "2. 'fully automated':"
rg "fully automated" . --type markdown --type html 2>/dev/null | grep -v "We do NOT" | grep -v "_archived" | grep -v "adversarial" || echo "  ✅ Not found in public docs"

echo "3. 'ready-to-merge guarantee':"
rg "ready-to-merge guarantee" . --type markdown --type html 2>/dev/null | grep -v "We do NOT" || echo "  ✅ Not found"

echo "4. 'GDPR-compliant guarantee':"
rg "GDPR.*guarantee" . --type markdown --type html 2>/dev/null | grep -v "We do NOT" || echo "  ✅ Not found"

echo "5. 'CCPA-compliant guarantee':"
rg "CCPA.*guarantee" . --type markdown --type html 2>/dev/null | grep -v "We do NOT" || echo "  ✅ Not found"

# Check if verify_claim is wired into CI
echo "=== Checking CI wiring ==="
grep -n "verify_claim" .github/workflows/aican-scientific-gate.yml 2>/dev/null && echo "  ✅ Wired into CI" || echo "  ❌ NOT wired into CI"
```

### Checks

- ✅ **`verify_claim.py` exists and runs** (exits 0 in strict mode)
- ✅ **No banned phrases in public-facing docs:**
  - "production-ready MergeProof"
  - "fully automated" / "self-driving CI"
  - "ready-to-merge guarantee"
  - Hard compliance guarantees (GDPR, CCPA)
- ✅ **`verify_claim.py` is wired into CI** (appears in Scientific Gate workflow)

### Failure Modes

- ❌ **`verify_claim.py` fails** → FAIL (claims hygiene broken)
- ❌ **Banned phrases found in public docs** → FAIL (CU3's claims hygiene PR incomplete)
- ❌ **`verify_claim.py` not in CI** → FAIL (claims hygiene not enforced)

---

## 6. Bus Events

### Commands

```bash
# Check bus events file
ls bus/events.jsonl 2>/dev/null || echo "❌ bus/events.jsonl missing"

# Check file size (should be >0)
if [ -f bus/events.jsonl ]; then
    wc -l bus/events.jsonl
    FILE_SIZE=$(wc -c < bus/events.jsonl)
    echo "File size: $FILE_SIZE bytes (should be >0)"
fi

# Check for MergeProof-related events
echo "=== Searching for MergeProof events ==="
rg "MERGEPROOF" bus/events.jsonl 2>/dev/null || \
rg "mp_ci_starter_399" bus/events.jsonl 2>/dev/null || \
rg -i "mergeproof" bus/events.jsonl 2>/dev/null || \
echo "❌ No MergeProof-related events found"

# Show recent events
echo "=== Recent events (last 5 lines) ==="
tail -n 5 bus/events.jsonl 2>/dev/null || echo "  (file empty or missing)"
```

### Checks

- ✅ **`bus/events.jsonl` exists and is non-empty**
- ✅ **Contains MergeProof-related events** (`MERGEPROOF`, `mp_ci_starter_399`, or `mergeproof`)
- ⚠️ **Recent events present** (last 5 lines show activity)

### Failure Modes

- ❌ **`bus/events.jsonl` missing** → FAIL (bus wiring incomplete)
- ❌ **File is empty** → FAIL (bus wiring broken)
- ⚠️ **No MergeProof events** → WARN (expected during initial setup, escalate if persists)

---

## 7. Automated Readiness Check

### Command

```bash
# Run the automated readiness check script
python3 scripts/mergeproof_readiness_check.py
```

### Expected Output

```
================================================================================
MergeProof Readiness Check
================================================================================

[CHECK] Scientific Gate & Pruner...
[OK] Scientific Gate workflow wired to scientific_pruner.py

[CHECK] Experiments Config...
[OK] Found 10 MergeProof experiments

[CHECK] Monetization Logs...
[OK] Found X monetization logs, Y validation reports

[CHECK] Case Study Artifacts...
[OK] Case study baseline/post JSONs present and parseable

[CHECK] Claims Hygiene...
[OK] No banned marketing phrases detected

[CHECK] Claims Verification Script...
[OK] verify_claim.py exists and appears to be wired into CI

[CHECK] Bus Events...
[OK] MergeProof-related events present on bus

================================================================================
[READY] MergeProof passes readiness check for *pilot service* tier.
================================================================================

You can legitimately say:
  - MergeProof is a pilot audit service
  - Scientific CI gate is enforced
  - Experiments are defined and validated
  - Claims hygiene is enforced
```

### Failure Modes

- ❌ **Exit code 1** → FAIL (at least one critical check failed)
- ✅ **Exit code 0** → PASS (ready for pilot service)

---

## Summary Checklist

After running all checks above, verify:

- [ ] Scientific Gate workflow invokes `scientific_pruner.py`
- [ ] 10 experiments exist in `EXPERIMENTS_MERGEPROOF.yaml`
- [ ] All experiments have `status` fields
- [ ] At least one monetization log CSV exists with data rows
- [ ] At least one validation report exists
- [ ] Baseline and post-sprint JSONs exist and are valid
- [ ] `verify_claim.py` passes and is wired into CI
- [ ] No banned phrases in public docs
- [ ] Bus events file exists and has MergeProof events
- [ ] `mergeproof_readiness_check.py` exits 0

---

## Next Steps

1. **If all checks pass:**
   - MergeProof is ready for **pilot service** tier
   - Can claim: "MergeProof is a pilot audit service with Scientific CI gate, defined experiments, and enforced claims hygiene"

2. **If any checks fail:**
   - Fix failures before claiming readiness
   - Re-run checklist until all pass
   - Wire `mergeproof_readiness_check.py` into CI for continuous enforcement

3. **Wire into CI:**
   - Add `mergeproof_readiness_check.py` to Scientific Gate workflow
   - Make it a required check for PRs touching MergeProof files
   - CI becomes the enforcement mechanism, not manual verification

---

**Checklist Version:** 1.0  
**Last Updated:** 2025-11-21  
**Next Review:** After CU2 implements readiness script

