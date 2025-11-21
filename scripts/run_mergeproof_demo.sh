#!/usr/bin/env bash
# Run MergeProof Demo Pipeline
#
# Purpose: Full pipeline for running a MergeProof pilot engagement
# Usage:
#   bash scripts/run_mergeproof_demo.sh \
#     --url https://example.com \
#     --repo-name customer_repo \
#     --project-id P001_MERGEPROOF \
#     --experiment-id WARM_EMAIL_PROOF \
#     --time-hours 3.5

set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Defaults
URL=""
REPO_NAME=""
PROJECT_ID="P001_MERGEPROOF"
EXPERIMENT_ID=""
TIME_HOURS=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --url)
            URL="$2"
            shift 2
            ;;
        --repo-name)
            REPO_NAME="$2"
            shift 2
            ;;
        --project-id)
            PROJECT_ID="$2"
            shift 2
            ;;
        --experiment-id)
            EXPERIMENT_ID="$2"
            shift 2
            ;;
        --time-hours)
            TIME_HOURS="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 --url URL --repo-name REPO_NAME [--project-id PROJECT_ID] [--experiment-id EXPERIMENT_ID] [--time-hours HOURS]"
            echo ""
            echo "Example:"
            echo "  $0 --url https://example.com --repo-name customer_repo --experiment-id WARM_EMAIL_PROOF --time-hours 3.5"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate required args
if [[ -z "$URL" ]] || [[ -z "$REPO_NAME" ]]; then
    echo "❌ ERROR: --url and --repo-name are required"
    echo "Use --help for usage"
    exit 1
fi

EVAL_DIR="$BASE_DIR/DevAge/mergeproof_evals/$REPO_NAME"
BASELINE_JSON="$EVAL_DIR/baseline.json"
AFTER_JSON="$EVAL_DIR/after.json"

echo "=== MERGEPROOF DEMO PIPELINE ==="
echo "URL: $URL"
echo "Repo Name: $REPO_NAME"
echo "Project ID: $PROJECT_ID"
echo "Experiment ID: $EXPERIMENT_ID"
echo ""

# Step 1: Baseline audit
echo ">>> Step 1: Running baseline audit..."
python3 scripts/audit_wrapper.py \
    --url "$URL" \
    --repo-name "$REPO_NAME" \
    --phase baseline \
    --out-dir "$EVAL_DIR"

if [[ ! -f "$BASELINE_JSON" ]]; then
    echo "❌ ERROR: Baseline JSON not created: $BASELINE_JSON"
    exit 1
fi
echo "✅ Baseline audit complete: $BASELINE_JSON"
echo ""

# Step 2: Manual fixes (placeholder)
echo ">>> Step 2: Apply fixes manually"
echo "   [PLACEHOLDER] GG applies fixes in code/deployment here"
echo "   After fixes are applied, continue with --after phase"
echo ""
read -p "Press Enter to continue after fixes are applied, or Ctrl+C to abort..."

# Step 3: After audit
echo ">>> Step 3: Running after audit..."
python3 scripts/audit_wrapper.py \
    --url "$URL" \
    --repo-name "$REPO_NAME" \
    --phase after \
    --out-dir "$EVAL_DIR"

if [[ ! -f "$AFTER_JSON" ]]; then
    echo "❌ ERROR: After JSON not created: $AFTER_JSON"
    exit 1
fi
echo "✅ After audit complete: $AFTER_JSON"
echo ""

# Step 4: Validate claims
echo ">>> Step 4: Validating claims..."
python3 scripts/validate_mergeproof_claims.py \
    --repo-name "$REPO_NAME" \
    --baseline-json "$BASELINE_JSON" \
    --after-json "$AFTER_JSON" || {
    echo "⚠️  Some claims failed validation (see output above)"
}
echo ""

# Step 5: Append to science notebook (if experiment-id provided)
if [[ -n "$EXPERIMENT_ID" ]] && [[ -n "$TIME_HOURS" ]]; then
    echo ">>> Step 5: Appending to science notebook..."
    python3 scripts/append_science_notebook.py \
        --project-id "$PROJECT_ID" \
        --experiment-id "$EXPERIMENT_ID" \
        --repo-name "$REPO_NAME" \
        --url "$URL" \
        --baseline-json "$BASELINE_JSON" \
        --after-json "$AFTER_JSON" \
        --time-hours "$TIME_HOURS"
    echo "✅ Science notebook entry appended"
else
    echo "⚠️  Skipping science notebook (--experiment-id and --time-hours required)"
fi

echo ""
echo "✅ MERGEPROOF DEMO PIPELINE COMPLETE"
echo "Results:"
echo "  - Baseline: $BASELINE_JSON"
echo "  - After: $AFTER_JSON"
echo "  - Claims summary: $EVAL_DIR/claims_summary.json"

