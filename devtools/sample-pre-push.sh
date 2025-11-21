#!/usr/bin/env bash
#
# Pre-Push Hook: Mandatory Offline Gate
#
# Purpose: Enforce offline scientific gate before pushing to protected branches
# Authority: SOP v25.2 § CI-DOWN Safety Protocol
#
# Installation:
#   cp devtools/sample-pre-push.sh .git/hooks/pre-push
#   chmod +x .git/hooks/pre-push

set -e

echo "[pre-push] 🔍 Running offline readiness gate..."

# Check if pushing to protected branch
protected_branches=("main" "master" "production" "staging")
current_branch=$(git symbolic-ref --short HEAD 2>/dev/null || echo "")

if [[ -z "$current_branch" ]]; then
    echo "[pre-push] ⚠️  Not on a branch, skipping gate check"
    exit 0
fi

# Check if this is a protected branch
is_protected=false
for branch in "${protected_branches[@]}"; do
    if [[ "$current_branch" == "$branch" ]]; then
        is_protected=true
        break
    fi
done

if [[ "$is_protected" == "false" ]]; then
    echo "[pre-push] ℹ️  Not a protected branch, skipping gate check"
    exit 0
fi

echo "[pre-push] 🛡️  Protected branch detected: $current_branch"
echo "[pre-push] 🔬 Running mandatory offline gate..."

# Run offline readiness gate
if [[ -f "scripts/check-readiness.sh" ]]; then
    bash scripts/check-readiness.sh
    status=$?
else
    echo "[pre-push] ⚠️  scripts/check-readiness.sh not found, running offline_scientific_gate.py..."
    if [[ -f "scripts/offline_scientific_gate.py" ]]; then
        python3 scripts/offline_scientific_gate.py
        status=$?
    else
        echo "[pre-push] ❌ No offline gate script found!"
        exit 1
    fi
fi

if [[ "$status" -ne 0 ]]; then
    echo "[pre-push] ❌ Offline gate failed (status=$status). Aborting push."
    echo "[pre-push] Fix issues or create CI-DOWN exception: bus/STATUS_CI_DOWN_<date>_<desc>.md"
    exit $status
fi

echo "[pre-push] ✅ Offline gate passed. Proceeding with push."
exit 0
