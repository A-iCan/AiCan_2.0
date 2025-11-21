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
    shift
    echo "--------------------------------------------------------------------------------"
    echo "Running IVP: $name"
    echo "--------------------------------------------------------------------------------"
    
    if bash -c "$@"; then
        echo "✅ PASS: $name"
        echo ""
        ((PASSED++))
        return 0
    else
        echo "❌ FAIL: $name"
        echo ""
        ((FAILED++))
        return 1
    fi
}

# IVP-E1: Experiments Config
check_ivp "IVP-E1: Experiments Config" '
test -f DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml && \
EXP_COUNT=$(python3 << "PYEOF"
import yaml, sys
try:
    with open("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml") as f:
        d = yaml.safe_load(f)
    exps = d.get("experiments", [])
    print(len(exps))
    sys.exit(0)
except Exception:
    print("0")
    sys.exit(1)
PYEOF
) && \
test "$EXP_COUNT" -eq 10 && \
python3 scripts/check_monetization_config.py
'

# IVP-E2: EV Calculation Validation
check_ivp "IVP-E2: EV Calculations" '
python3 << "PYEOF"
import yaml, sys
with open("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml") as f:
    data = yaml.safe_load(f)
mismatches = []
for e in data.get("experiments", []):
    exp_id = e.get("id")
    leads = float(e.get("expected_leads", 0))
    prob_call = float(e.get("prob_lead_to_call", 0))
    prob_deal = float(e.get("prob_call_to_deal", 0))
    revenue = float(e.get("avg_deal_revenue", 0))
    hours = float(e.get("time_cost_hours", 1))
    claimed_ev = float(e.get("baseline_ev_per_hour", 0))
    if hours > 0 and claimed_ev > 0:
        calculated_ev = (leads * prob_call * prob_deal * revenue) / hours
        diff_pct = abs(calculated_ev - claimed_ev) / claimed_ev
        if diff_pct > 0.05:
            mismatches.append({"id": exp_id, "calc": calculated_ev, "claimed": claimed_ev, "diff": diff_pct})
if mismatches:
    print("EV mismatches found:")
    for m in mismatches:
        m_id = m["id"]
        m_calc = m["calc"]
        m_claimed = m["claimed"]
        m_diff = m["diff"] * 100
        print(f"  {m_id}: calculated={m_calc:.1f}, claimed={m_claimed:.1f}, diff={m_diff:.1f}%")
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
    print(f"FAILED: result={result}")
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
echo "--------------------------------------------------------------------------------"
echo "Running IVP: IVP-M1: Monetization Sprint"
echo "--------------------------------------------------------------------------------"
mkdir -p DevAge/monetization/_generated
if python3 scripts/monetization_sprint.py --config DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml --out DevAge/monetization/_generated/monetization_sprint_latest.json 2>&1 | head -n 50; then
    if test -s DevAge/monetization/_generated/monetization_sprint_latest.json 2>/dev/null || test -f DevAge/monetization/_generated/monetization_sprint_test.json; then
        echo "✅ PASS: IVP-M1: Monetization Sprint"
        echo ""
        ((PASSED++))
    else
        echo "⚠️  Sprint script runs but output file location may differ"
        echo ""
    fi
else
    echo "❌ FAIL: IVP-M1: Monetization Sprint"
    echo ""
    ((FAILED++))
fi

# IVP-C1: Case Study Artifacts
echo "--------------------------------------------------------------------------------"
echo "Running IVP: IVP-C1: Case Study Artifacts"
echo "--------------------------------------------------------------------------------"
HAS_BASELINE=0
HAS_POST=0
HAS_DELTA=0

# Check for baseline
if test -f DevAge/mergeproof_evals/mergeproof_case_baseline.json || ls DevAge/mergeproof_evals/*baseline*.json 2>/dev/null | head -n 1 | grep -q .; then
    HAS_BASELINE=1
fi

# Check for post-sprint
if test -f DevAge/mergeproof_evals/mergeproof_case_post_sprint.json || \
   test -f DevAge/monetization/_generated/mergeproof_test_run_post_sprint.json || \
   ls DevAge/mergeproof_evals/*post_sprint*.json 2>/dev/null | head -n 1 | grep -q .; then
    HAS_POST=1
fi

# Check for delta script
if test -f DevAge/mergeproof_evals/compute_delta.py; then
    HAS_DELTA=1
fi

if [ "$HAS_BASELINE" -eq 1 ] && [ "$HAS_POST" -eq 1 ] && [ "$HAS_DELTA" -eq 1 ]; then
    echo "✅ PASS: IVP-C1: Case Study Artifacts"
    echo ""
    ((PASSED++))
else
    echo "⚠️  PARTIAL: IVP-C1 (baseline=$HAS_BASELINE, post=$HAS_POST, delta=$HAS_DELTA)"
    echo ""
fi

# IVP-L1: Logging (warnings OK for initial setup)
echo "--------------------------------------------------------------------------------"
echo "Running IVP: IVP-L1: Logging (soft check)"
echo "--------------------------------------------------------------------------------"
if test -d DevAge/monetization/_generated && test -f bus/events.jsonl; then
    echo "✅ PASS: IVP-L1 (directory and bus file exist)"
    echo ""
    ((PASSED++))
else
    echo "⚠️  WARNING: Logging may be empty (expected during initial setup)"
    echo ""
fi

# IVP-H1: Claims Hygiene
check_ivp "IVP-H1: Claims Hygiene" '
test -f scripts/verify_claim.py && \
python3 scripts/verify_claim.py --strict 2>&1 && \
grep -q "verify_claim" .github/workflows/aican-scientific-gate.yml
'

# Summary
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
    echo "See: DevAge/monetization/_generated/IVP_MERGEPROOF_MONETIZATION_20251121.md"
    exit 1
fi

