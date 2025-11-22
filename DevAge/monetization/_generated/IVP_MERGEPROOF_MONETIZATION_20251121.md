# Implementation Verification Protocol (IVP) - MergeProof Monetization

**Version:** 1.0  
**Date:** 2025-11-21  
**Author:** CG (Research & Monetization Lead)  
**Executor:** CU2 (Dev/Claims Hygiene)  

---

## Purpose

This protocol defines **testable acceptance criteria** for MergeProof monetization infrastructure. Each check can be run in a real shell against the actual repo. **If all IVPs pass, the suggestions are implemented correctly.**

**Philosophy:** Each suggestion → concrete command → pass/fail criterion → CI enforcement.

---

## Prerequisites

```bash
# Run this before starting
cd /path/to/A-iCan/AiCan_2.0
git checkout main
git pull origin main
```

---

## IVP-E1: Experiments Config as Single Source of Truth

### Intent

`EXPERIMENTS_MERGEPROOF.yaml` is the authoritative source for all MergeProof monetization experiments. All other systems (sprint planner, autopilot, validation reports) must reference this file.

### Expected State

- File exists at `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`
- Contains exactly **10 experiment entries** (per CU2 assertions)
- Each experiment has required fields:
  - `id` (string, unique)
  - `status` (enum: `idea | running | candidate | production | pruned`)
  - `channel` (string)
  - `description` (string)
  - `time_cost_hours` (float)
  - `baseline_ev_per_hour` (float)
  - `expected_leads` (int)
  - `prob_lead_to_call` (float, 0-1)
  - `prob_call_to_deal` (float, 0-1)
  - `avg_deal_revenue` (float)

### Verification Commands

```bash
# 1. Confirm file exists
test -f DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml && echo "✅ File exists" || echo "❌ File missing"

# 2. Count experiment entries (should be 10)
EXP_COUNT=$(grep -E '^\s*id:' DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | wc -l | tr -d ' ')
echo "Experiments found: $EXP_COUNT"
test "$EXP_COUNT" -eq 10 && echo "✅ Count matches expected (10)" || echo "⚠️  Count mismatch: expected 10, got $EXP_COUNT"

# 3. Run config validator
python scripts/check_monetization_config.py
EXIT_CODE=$?
test "$EXIT_CODE" -eq 0 && echo "✅ Config validator passes" || echo "❌ Config validator fails (exit $EXIT_CODE)"

# 4. Verify status fields exist and are valid
STATUS_COUNT=$(grep -E '^\s*status:' DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | wc -l | tr -d ' ')
echo "Status fields found: $STATUS_COUNT"
test "$STATUS_COUNT" -eq 10 && echo "✅ All experiments have status" || echo "❌ Missing status fields"

# 5. Verify no duplicate IDs
ID_DUPES=$(grep -E '^\s*id:' DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | sort | uniq -d)
test -z "$ID_DUPES" && echo "✅ No duplicate IDs" || echo "❌ Duplicate IDs found: $ID_DUPES"
```

### Pass Conditions

- ✅ File exists
- ✅ Exactly 10 experiment entries counted
- ✅ `check_monetization_config.py` exits 0
- ✅ All 10 experiments have `status` field
- ✅ No duplicate IDs

### Failure Modes

- **OMIT:** If config validator fails, omit any claims about "experiments SSOT" until it passes
- **INTEGRATE:** Fix schema/entries until validator passes and counts match

---

## IVP-E2: EV Calculation Validation

### Intent

`baseline_ev_per_hour` values must match the formula: `EV = (leads × prob_call × prob_deal × revenue) / hours`. Mismatches >5% indicate bugs.

### Verification Commands

```bash
# Run EV validation script
python3 << 'PYTHON_SCRIPT'
import yaml
import sys

with open('DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml') as f:
    data = yaml.safe_load(f)

exps = data.get('experiments', [])
mismatches = []

for e in exps:
    exp_id = e.get('id')
    leads = float(e.get('expected_leads', 0))
    prob_call = float(e.get('prob_lead_to_call', 0))
    prob_deal = float(e.get('prob_call_to_deal', 0))
    revenue = float(e.get('avg_deal_revenue', 0))
    hours = float(e.get('time_cost_hours', 1))
    claimed_ev = float(e.get('baseline_ev_per_hour', 0))
    
    calculated_ev = (leads * prob_call * prob_deal * revenue) / hours if hours > 0 else 0
    
    if claimed_ev > 0:
        diff_pct = abs(calculated_ev - claimed_ev) / claimed_ev * 100
        if diff_pct > 5.0:  # >5% threshold
            mismatches.append({
                'id': exp_id,
                'calculated': calculated_ev,
                'claimed': claimed_ev,
                'diff_pct': diff_pct
            })

if mismatches:
    print("❌ EV calculation mismatches found:")
    for m in mismatches:
        print(f"  {m['id']}: calculated={m['calculated']:.1f}, claimed={m['claimed']:.1f}, diff={m['diff_pct']:.1f}%")
    sys.exit(1)
else:
    print("✅ All EV calculations match formula (<5% difference)")
    sys.exit(0)
PYTHON_SCRIPT
EXIT_CODE=$?
```

### Pass Conditions

- ✅ All EV calculations match formula (≤5% difference)

### Failure Modes

- **INTEGRATE:** Fix mismatches or document why formula differs
- **OMIT:** Do not use EV values for sprint planning until validated

---

## IVP-G1: Scientific Gate + Pruner Wiring

### Intent

`aican-scientific-gate.yml` runs `scripts/scientific_pruner.py` as a required CI check on PRs to `main`. Branch protection enforces this.

### Verification Commands

```bash
# 1. Workflow file exists
test -f .github/workflows/aican-scientific-gate.yml && echo "✅ Workflow file exists" || echo "❌ Workflow file missing"

# 2. Pruner script exists
test -f scripts/scientific_pruner.py && echo "✅ Pruner script exists" || echo "❌ Pruner script missing"

# 3. Workflow invokes pruner
grep -q "scientific_pruner" .github/workflows/aican-scientific-gate.yml && echo "✅ Workflow invokes pruner" || echo "❌ Workflow does NOT invoke pruner"

# 4. Pruner step is in the job (not commented out)
grep -A 5 -B 5 "scientific_pruner" .github/workflows/aican-scientific-gate.yml | grep -v "^#" | grep -q "scientific_pruner" && echo "✅ Pruner step is active" || echo "⚠️  Pruner may be commented out"

# 5. Manual check: Branch protection (requires GitHub UI access)
echo "⚠️  MANUAL CHECK REQUIRED:"
echo "   Go to: GitHub → Settings → Branches → Branch protection rules → main"
echo "   Verify: 'Require status checks to pass before merging' is enabled"
echo "   Verify: '[A]iCan Scientific Gate' (or equivalent) is listed and checked"
```

### Pass Conditions

- ✅ Workflow file exists
- ✅ Pruner script exists
- ✅ Workflow invokes pruner (not commented out)
- ⚠️ Branch protection verified manually (or via GitHub API)

### Failure Modes

- **INTEGRATE:** Fix workflow to invoke pruner; enable branch protection
- **OMIT:** Any narrative that treats gate as "enforced" if branch protection is missing

---

## IVP-M1: Monetization Sprint Engine

### Intent

`scripts/monetization_sprint.py` must parse `EXPERIMENTS_MERGEPROOF.yaml` and produce a ranked sprint plan without crashing.

### Verification Commands

```bash
# 1. Script exists
test -f scripts/monetization_sprint.py && echo "✅ Sprint script exists" || echo "❌ Sprint script missing"

# 2. Run sprint planner
OUTPUT_FILE="DevAge/monetization/_generated/monetization_sprint_latest.json"
mkdir -p DevAge/monetization/_generated
python scripts/monetization_sprint.py \
  --config DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml \
  --out "$OUTPUT_FILE" 2>&1
EXIT_CODE=$?

# 3. Check exit code
test "$EXIT_CODE" -eq 0 && echo "✅ Sprint planner exits 0" || echo "❌ Sprint planner fails (exit $EXIT_CODE)"

# 4. Check output file exists and is non-empty
test -f "$OUTPUT_FILE" && echo "✅ Output file created" || echo "❌ Output file missing"
test -s "$OUTPUT_FILE" && echo "✅ Output file is non-empty" || echo "❌ Output file is empty"

# 5. Verify output is valid JSON (if JSON format expected)
python3 << 'PYTHON_SCRIPT'
import json
import sys

try:
    with open('DevAge/monetization/_generated/monetization_sprint_latest.json') as f:
        data = json.load(f)
    print("✅ Output is valid JSON")
    if 'experiments' in data or 'ranked_experiments' in data:
        print("✅ Output contains experiment data")
    else:
        print("⚠️  Output format may be unexpected")
except json.JSONDecodeError as e:
    print(f"❌ Output is not valid JSON: {e}")
    sys.exit(1)
except FileNotFoundError:
    print("❌ Output file not found")
    sys.exit(1)
PYTHON_SCRIPT
EXIT_CODE=$?
```

### Pass Conditions

- ✅ Script exists
- ✅ Exits with code 0
- ✅ Output file exists and is non-empty
- ✅ Output is valid (JSON/structured)

### Failure Modes

- **INTEGRATE:** Fix schema compatibility, import errors, or adapter logic
- **OMIT:** Any claim that "monetization autopilot is running" until this passes

---

## IVP-C1: Internal Case Study - Harness + Delta Script

### Intent

Internal MergeProof case study is reproducible via harness artifacts and delta script. Numbers in docs are script-derived, not manually typed.

### Verification Commands

```bash
# 1. Baseline artifact exists
test -f DevAge/mergeproof_evals/mergeproof_case_baseline.json && echo "✅ Baseline artifact exists" || echo "❌ Baseline artifact missing"

# 2. Post-sprint artifact exists
test -f DevAge/mergeproof_evals/mergeproof_case_post_sprint.json && echo "✅ Post-sprint artifact exists" || echo "❌ Post-sprint artifact missing"

# 3. Delta script exists
test -f DevAge/mergeproof_evals/compute_delta.py && echo "✅ Delta script exists" || echo "❌ Delta script missing"

# 4. Baseline is valid JSON
python3 << 'PYTHON_SCRIPT'
import json
import sys
try:
    with open('DevAge/mergeproof_evals/mergeproof_case_baseline.json') as f:
        json.load(f)
    print("✅ Baseline is valid JSON")
except (json.JSONDecodeError, FileNotFoundError) as e:
    print(f"❌ Baseline is invalid or missing: {e}")
    sys.exit(1)
PYTHON_SCRIPT
EXIT_CODE=$?

# 5. Post-sprint is valid JSON
python3 << 'PYTHON_SCRIPT'
import json
import sys
try:
    with open('DevAge/mergeproof_evals/mergeproof_case_post_sprint.json') as f:
        json.load(f)
    print("✅ Post-sprint is valid JSON")
except (json.JSONDecodeError, FileNotFoundError) as e:
    print(f"❌ Post-sprint is invalid or missing: {e}")
    sys.exit(1)
PYTHON_SCRIPT
EXIT_CODE=$?

# 6. Delta script runs (may need args)
python DevAge/mergeproof_evals/compute_delta.py --baseline DevAge/mergeproof_evals/mergeproof_case_baseline.json --post DevAge/mergeproof_evals/mergeproof_case_post_sprint.json 2>&1
EXIT_CODE=$?
test "$EXIT_CODE" -eq 0 && echo "✅ Delta script runs successfully" || echo "⚠️  Delta script may need format fixes (exit $EXIT_CODE)"
```

### Pass Conditions

- ✅ Baseline artifact exists and is valid JSON
- ✅ Post-sprint artifact exists and is valid JSON
- ✅ Delta script exists and runs (or exits with clear error)

### Failure Modes

- **INTEGRATE:** Regenerate artifacts, fix delta script format compatibility
- **OMIT:** Case study claims in external docs until artifacts exist and delta script runs

---

## IVP-L1: Logging & Bus Events

### Intent

Monetization execution produces machine-readable logs and Bus events. "No logs, no learning."

### Verification Commands

```bash
# 1. Monetization log directory exists
test -d DevAge/monetization/_generated && echo "✅ Log directory exists" || echo "❌ Log directory missing"

# 2. At least one monetization log CSV exists
LOG_FILES=$(ls DevAge/monetization/monetization_log_*.csv 2>/dev/null | wc -l | tr -d ' ')
echo "Monetization log files found: $LOG_FILES"
test "$LOG_FILES" -ge 1 && echo "✅ At least one log file exists" || echo "❌ No log files found"

# 3. Log file has data rows (not just header)
if [ "$LOG_FILES" -ge 1 ]; then
    LATEST_LOG=$(ls -t DevAge/monetization/monetization_log_*.csv | head -n 1)
    ROW_COUNT=$(wc -l < "$LATEST_LOG" | tr -d ' ')
    echo "Row count in latest log: $ROW_COUNT"
    test "$ROW_COUNT" -gt 1 && echo "✅ Log has data rows" || echo "❌ Log is empty (header only)"
    head -n 3 "$LATEST_LOG"
else
    echo "⚠️  Skipping log content check (no files)"
fi

# 4. Validation reports directory exists
test -d DevAge/monetization/validation_reports && echo "✅ Validation reports directory exists" || echo "❌ Validation reports directory missing"

# 5. At least one validation report exists
REPORT_FILES=$(ls DevAge/monetization/validation_reports/*.yaml 2>/dev/null | wc -l | tr -d ' ')
echo "Validation reports found: $REPORT_FILES"
test "$REPORT_FILES" -ge 1 && echo "✅ At least one validation report exists" || echo "❌ No validation reports found"

# 6. Bus events file exists
test -f bus/events.jsonl && echo "✅ Bus events file exists" || echo "❌ Bus events file missing"

# 7. Bus has recent LEAD_CREATED events (or similar monetization events)
if [ -f bus/events.jsonl ]; then
    MONETIZATION_EVENTS=$(grep -E "LEAD_CREATED|outbound_batch_sent|case_study_updated|monetization" bus/events.jsonl 2>/dev/null | wc -l | tr -d ' ')
    echo "Monetization events found in bus: $MONETIZATION_EVENTS"
    test "$MONETIZATION_EVENTS" -ge 1 && echo "✅ Bus has monetization events" || echo "⚠️  No monetization events in bus"
    tail -n 3 bus/events.jsonl | grep -E "LEAD_CREATED|monetization" || echo "  (no recent monetization events)"
else
    echo "⚠️  Skipping bus events check (file missing)"
fi
```

### Pass Conditions

- ✅ Log directory exists
- ✅ At least one monetization log CSV with data rows
- ✅ At least one validation report YAML
- ✅ Bus events file exists
- ⚠️ Bus has monetization events (may be 0 during initial setup)

### Failure Modes

- **INTEGRATE:** Wire logging in outbound scripts; emit Bus events on actions
- **OMIT:** Any claim of "learning monetization loop" until logs exist

---

## IVP-H1: Claims Hygiene - verify_claim.py Enforcement

### Intent

All external-facing MergeProof copy is consistent with "pilot service" posture. No hallucinated guarantees. `verify_claim.py` enforces this in CI.

### Verification Commands

```bash
# 1. Verify claim script exists
test -f scripts/verify_claim.py && echo "✅ Verify claim script exists" || echo "❌ Verify claim script missing"

# 2. Run verify_claim in strict mode
python scripts/verify_claim.py --strict 2>&1
EXIT_CODE=$?

# 3. Check exit code
test "$EXIT_CODE" -eq 0 && echo "✅ Claims verification passes" || echo "⚠️  Claims verification fails (exit $EXIT_CODE)"

# 4. Verify script is wired into CI workflow
grep -q "verify_claim" .github/workflows/aican-scientific-gate.yml && echo "✅ verify_claim is in CI workflow" || echo "❌ verify_claim NOT in CI workflow"

# 5. Check for banned phrases in public docs
BANNED_PHRASES=(
    "production-ready MergeProof"
    "fully automated.*CI"
    "ready-to-merge.*guarantee"
    "WCAG.*compliant"
    "GDPR.*guarantee"
)

FOUND_BANNED=0
for phrase in "${BANNED_PHRASES[@]}"; do
    if grep -r -i -E "$phrase" --include="*.md" --include="*.txt" docs/ DevAge/docs/ 2>/dev/null | grep -v "We do NOT" | grep -v "_archived" | grep -q .; then
        echo "⚠️  Found banned phrase in public docs: $phrase"
        FOUND_BANNED=1
    fi
done

test "$FOUND_BANNED" -eq 0 && echo "✅ No banned phrases in public docs" || echo "❌ Banned phrases found in public docs"
```

### Pass Conditions

- ✅ Script exists
- ✅ Exits 0 in strict mode (or only warns about expected setup state)
- ✅ Wired into CI workflow
- ✅ No banned phrases in public-facing docs

### Failure Modes

- **INTEGRATE:** Fix copy or script; treat failures as P0 until clean
- **OMIT:** Any marketing activity involving MergeProof until claims hygiene passes

---

## IVP-LOG: log_outcome.py Path Bug Fix

### Intent

`scripts/log_outcome.py` must correctly load experiment metadata from `EXPERIMENTS_MERGEPROOF.yaml`. Previous bug: looked for non-existent "mergeproof" wrapper.

### Verification Commands

```bash
# 1. Script exists
test -f scripts/log_outcome.py && echo "✅ log_outcome script exists" || echo "❌ log_outcome script missing"

# 2. Test load_experiment_metadata function
python3 << 'PYTHON_SCRIPT'
import sys
sys.path.insert(0, 'scripts')
from log_outcome import load_experiment_metadata

# Test with known experiment ID
result = load_experiment_metadata('WARM_EMAIL_PROOF')

if result and result.get('id') == 'WARM_EMAIL_PROOF':
    print("✅ load_experiment_metadata() works correctly")
    print(f"   Found: {result.get('id')} - {result.get('channel')}")
    sys.exit(0)
else:
    print("❌ load_experiment_metadata() returns empty or wrong data")
    print(f"   Result: {result}")
    sys.exit(1)
PYTHON_SCRIPT
EXIT_CODE=$?
test "$EXIT_CODE" -eq 0 && echo "✅ Path bug is fixed" || echo "❌ Path bug still exists"
```

### Pass Conditions

- ✅ Script exists
- ✅ `load_experiment_metadata()` returns correct data for known experiment ID

### Failure Modes

- **INTEGRATE:** Fix path in `load_experiment_metadata()` function (remove "mergeproof" wrapper lookup)
- **OMIT:** Do not claim logging works until this passes

---

## Complete IVP Execution Script

Save this as `scripts/run_ivp_verification.sh`:

```bash
#!/bin/bash
# IVP Verification Runner - MergeProof Monetization
# Run this from repo root: bash scripts/run_ivp_verification.sh

set -euo pipefail

echo "================================================================================"
echo "IVP Verification Protocol - MergeProof Monetization"
echo "Date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "================================================================================"
echo ""

FAILED=0
PASSED=0

check_ivp() {
    local name=$1
    echo "--------------------------------------------------------------------------------"
    echo "Running IVP: $name"
    echo "--------------------------------------------------------------------------------"
    
    if bash -c "$2"; then
        echo "✅ PASS: $name"
        ((PASSED++))
        return 0
    else
        echo "❌ FAIL: $name"
        ((FAILED++))
        return 1
    fi
}

# IVP-E1: Experiments Config
check_ivp "IVP-E1: Experiments Config" '
test -f DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml && \
grep -E "^\\s*id:" DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | wc -l | grep -q "10" && \
python scripts/check_monetization_config.py
'

# IVP-E2: EV Calculation Validation
check_ivp "IVP-E2: EV Calculations" '
python3 << "PYEOF"
import yaml, sys
with open("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml") as f:
    data = yaml.safe_load(f)
mismatches = []
for e in data.get("experiments", []):
    leads = float(e.get("expected_leads", 0))
    prob_call = float(e.get("prob_lead_to_call", 0))
    prob_deal = float(e.get("prob_call_to_deal", 0))
    revenue = float(e.get("avg_deal_revenue", 0))
    hours = float(e.get("time_cost_hours", 1))
    claimed_ev = float(e.get("baseline_ev_per_hour", 0))
    calculated_ev = (leads * prob_call * prob_deal * revenue) / hours if hours > 0 else 0
    if claimed_ev > 0 and abs(calculated_ev - claimed_ev) / claimed_ev > 0.05:
        mismatches.append(e.get("id"))
if mismatches:
    print(f"EV mismatches: {mismatches}")
    sys.exit(1)
PYEOF
'

# IVP-LOG: log_outcome.py Path Bug
check_ivp "IVP-LOG: log_outcome.py Path Fix" '
python3 << "PYEOF"
import sys
sys.path.insert(0, "scripts")
from log_outcome import load_experiment_metadata
result = load_experiment_metadata("WARM_EMAIL_PROOF")
if not result or result.get("id") != "WARM_EMAIL_PROOF":
    sys.exit(1)
PYEOF
'

# IVP-G1: Scientific Gate
check_ivp "IVP-G1: Scientific Gate + Pruner" '
test -f .github/workflows/aican-scientific-gate.yml && \
test -f scripts/scientific_pruner.py && \
grep -q "scientific_pruner" .github/workflows/aican-scientific-gate.yml
'

# IVP-M1: Monetization Sprint
check_ivp "IVP-M1: Monetization Sprint" '
mkdir -p DevAge/monetization/_generated && \
python scripts/monetization_sprint.py \
  --config DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml \
  --out DevAge/monetization/_generated/monetization_sprint_latest.json && \
test -s DevAge/monetization/_generated/monetization_sprint_latest.json
'

# IVP-C1: Case Study Artifacts
check_ivp "IVP-C1: Case Study Artifacts" '
test -f DevAge/mergeproof_evals/mergeproof_case_baseline.json && \
test -f DevAge/mergeproof_evals/mergeproof_case_post_sprint.json && \
test -f DevAge/mergeproof_evals/compute_delta.py
'

# IVP-L1: Logging (warnings OK for initial setup)
check_ivp "IVP-L1: Logging (soft)" '
test -d DevAge/monetization/_generated && \
test -f bus/events.jsonl
' || echo "⚠️  Logging may be empty (expected during initial setup)"

# IVP-H1: Claims Hygiene
check_ivp "IVP-H1: Claims Hygiene" '
test -f scripts/verify_claim.py && \
python scripts/verify_claim.py --strict && \
grep -q "verify_claim" .github/workflows/aican-scientific-gate.yml
'

# Summary
echo ""
echo "================================================================================"
echo "IVP Verification Summary"
echo "================================================================================"
echo "✅ Passed: $PASSED"
echo "❌ Failed: $FAILED"
echo ""

if [ "$FAILED" -eq 0 ]; then
    echo "🎉 ALL IVP CHECKS PASSED"
    echo ""
    echo "You can legitimately say:"
    echo "  - MergeProof is a pilot audit service with"
    echo "  - Scientific CI gate"
    echo "  - Defined experiments (10)"
    echo "  - Reproducible case study"
    echo "  - Claim hygiene enforced in CI"
    exit 0
else
    echo "⚠️  SOME IVP CHECKS FAILED"
    echo ""
    echo "Review failed checks above and fix before claiming implementation."
    exit 1
fi
```

---

## Usage

```bash
# Make executable
chmod +x scripts/run_ivp_verification.sh

# Run all IVPs
bash scripts/run_ivp_verification.sh

# Or run individual IVPs (see commands above)
```

---

## KEEP/INTEGRATE/OMIT Summary

Based on IVP results:

**KEEP (if IVPs pass):**
- Scientific Gate workflow + Pruner
- EXPERIMENTS_MERGEPROOF.yaml schema
- Monetization sprint engine structure
- Claims verification framework
- Bus event protocol

**INTEGRATE (until IVPs pass):**
- Fix bugs blocking IVP-LOG, IVP-E2, IVP-M1
- Wire CI enforcement for IVP-H1
- Generate missing artifacts for IVP-C1, IVP-L1

**OMIT (until IVPs pass):**
- Claims that "monetization loop is running"
- Claims that "experiments SSOT is established"
- Marketing involving MergeProof

---

**Protocol Version:** 1.0  
**Last Updated:** 2025-11-21  
**Next Review:** After IVP execution

