#!/usr/bin/env bash
# MergeProof End-to-End Workflow Script
#
# Purpose: Orchestrate complete MergeProof validation workflow:
#   1. Run Lighthouse baseline audit
#   2. Run Lighthouse after audit (if fixes applied)
#   3. Validate claims on baseline vs after
#   4. Append experiment entry to science notebook
#
# Usage:
#   ./scripts/run_mergeproof_workflow.sh \
#     --url https://example.com \
#     --repo-name example_repo \
#     --experiment-id TEST_EXPERIMENT \
#     --time-hours 2.0 \
#     [--baseline-json path/to/baseline.json] \
#     [--after-json path/to/after.json] \
#     [--skip-audit]
#
# Requirements:
#   - lighthouse CLI installed (for audit phase)
#   - Python 3 with required dependencies
#   - scripts/audit_wrapper.py
#   - scripts/validate_mergeproof_claims.py
#   - scripts/append_science_notebook.py

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Defaults
URL=""
REPO_NAME=""
EXPERIMENT_ID=""
TIME_HOURS=""
BASELINE_JSON=""
AFTER_JSON=""
SKIP_AUDIT=false
PROJECT_ID="P001_MERGEPROOF"
OUTPUT_DIR="DevAge/mergeproof_evals"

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
        --experiment-id)
            EXPERIMENT_ID="$2"
            shift 2
            ;;
        --time-hours)
            TIME_HOURS="$2"
            shift 2
            ;;
        --baseline-json)
            BASELINE_JSON="$2"
            shift 2
            ;;
        --after-json)
            AFTER_JSON="$2"
            shift 2
            ;;
        --skip-audit)
            SKIP_AUDIT=true
            shift
            ;;
        --project-id)
            PROJECT_ID="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --url URL                    URL to audit"
            echo "  --repo-name NAME             Repository/customer name"
            echo "  --experiment-id ID           Experiment ID from EXPERIMENTS_MERGEPROOF.yaml"
            echo "  --time-hours HOURS           Time spent in hours (float)"
            echo "  --baseline-json PATH         Path to existing baseline JSON (optional)"
            echo "  --after-json PATH            Path to existing after JSON (optional)"
            echo "  --skip-audit                 Skip Lighthouse audit (use existing JSONs)"
            echo "  --project-id ID              Project ID (default: P001_MERGEPROOF)"
            echo ""
            echo "Example:"
            echo "  $0 --url https://example.com --repo-name example --experiment-id TEST --time-hours 2.0"
            exit 0
            ;;
        *)
            echo -e "${RED}❌ Unknown option: $1${NC}" >&2
            exit 1
            ;;
    esac
done

# Validate required arguments
if [[ -z "$URL" ]]; then
    echo -e "${RED}❌ Error: --url is required${NC}" >&2
    exit 1
fi

if [[ -z "$REPO_NAME" ]]; then
    echo -e "${RED}❌ Error: --repo-name is required${NC}" >&2
    exit 1
fi

if [[ -z "$EXPERIMENT_ID" ]]; then
    echo -e "${RED}❌ Error: --experiment-id is required${NC}" >&2
    exit 1
fi

if [[ -z "$TIME_HOURS" ]]; then
    echo -e "${RED}❌ Error: --time-hours is required${NC}" >&2
    exit 1
fi

# Set output paths
REPO_DIR="$OUTPUT_DIR/$REPO_NAME"
BASELINE_PATH="$REPO_DIR/baseline.json"
AFTER_PATH="$REPO_DIR/after.json"
CLAIMS_REPORT_JSON="$REPO_DIR/claims_report.json"
CLAIMS_REPORT_MD="$REPO_DIR/claims_report.md"

echo "=== MergeProof Workflow ==="
echo "URL: $URL"
echo "Repo: $REPO_NAME"
echo "Experiment: $EXPERIMENT_ID"
echo "Time: ${TIME_HOURS}h"
echo ""

# Create output directory
mkdir -p "$REPO_DIR"

# Step 1: Run baseline audit (if not provided)
if [[ -z "$BASELINE_JSON" ]]; then
    if [[ "$SKIP_AUDIT" == "true" ]]; then
        echo -e "${YELLOW}⚠️  Skipping baseline audit (--skip-audit)${NC}"
        if [[ ! -f "$BASELINE_PATH" ]]; then
            echo -e "${RED}❌ Error: Baseline JSON not found: $BASELINE_PATH${NC}" >&2
            exit 1
        fi
        BASELINE_JSON="$BASELINE_PATH"
    else
        echo "📊 Step 1: Running baseline Lighthouse audit..."
        if ! python3 scripts/audit_wrapper.py \
            --url "$URL" \
            --repo-name "$REPO_NAME" \
            --phase baseline \
            --out "$BASELINE_PATH"; then
            echo -e "${RED}❌ Baseline audit failed${NC}" >&2
            exit 1
        fi
        BASELINE_JSON="$BASELINE_PATH"
        echo -e "${GREEN}✅ Baseline audit complete: $BASELINE_JSON${NC}"
    fi
else
    echo "📊 Step 1: Using existing baseline JSON: $BASELINE_JSON"
    if [[ ! -f "$BASELINE_JSON" ]]; then
        echo -e "${RED}❌ Error: Baseline JSON not found: $BASELINE_JSON${NC}" >&2
        exit 1
    fi
fi

# Step 2: Run after audit (if not provided)
if [[ -z "$AFTER_JSON" ]]; then
    if [[ "$SKIP_AUDIT" == "true" ]]; then
        echo -e "${YELLOW}⚠️  Skipping after audit (--skip-audit)${NC}"
        if [[ ! -f "$AFTER_PATH" ]]; then
            echo -e "${YELLOW}⚠️  After JSON not found: $AFTER_PATH${NC}"
            echo -e "${YELLOW}   Workflow will continue with baseline only${NC}"
            AFTER_JSON=""
        else
            AFTER_JSON="$AFTER_PATH"
        fi
    else
        echo ""
        echo "📊 Step 2: Running after Lighthouse audit..."
        echo -e "${YELLOW}   (Apply your fixes to $URL, then press Enter to continue...)${NC}"
        read -r
        if ! python3 scripts/audit_wrapper.py \
            --url "$URL" \
            --repo-name "$REPO_NAME" \
            --phase after \
            --out "$AFTER_PATH"; then
            echo -e "${RED}❌ After audit failed${NC}" >&2
            exit 1
        fi
        AFTER_JSON="$AFTER_PATH"
        echo -e "${GREEN}✅ After audit complete: $AFTER_JSON${NC}"
    fi
else
    echo "📊 Step 2: Using existing after JSON: $AFTER_JSON"
    if [[ ! -f "$AFTER_JSON" ]]; then
        echo -e "${RED}❌ Error: After JSON not found: $AFTER_JSON${NC}" >&2
        exit 1
    fi
fi

# Step 3: Validate claims (only if we have both baseline and after)
if [[ -n "$AFTER_JSON" ]]; then
    echo ""
    echo "🔍 Step 3: Validating MergeProof claims..."
    if ! python3 scripts/validate_mergeproof_claims.py \
        --baseline "$BASELINE_JSON" \
        --after "$AFTER_JSON" \
        --repo-name "$REPO_NAME" \
        --out-json "$CLAIMS_REPORT_JSON" \
        --out-md "$CLAIMS_REPORT_MD"; then
        echo -e "${YELLOW}⚠️  Some claims failed validation (non-fatal)${NC}"
    else
        echo -e "${GREEN}✅ Claims validation complete:${NC}"
        echo "   JSON: $CLAIMS_REPORT_JSON"
        echo "   Markdown: $CLAIMS_REPORT_MD"
    fi
else
    echo ""
    echo "⚠️  Step 3: Skipping claims validation (after JSON not available)"
    echo "   (Only baseline audit available - no comparison possible)"
    CLAIMS_REPORT_JSON=""
fi

# Step 4: Append to science notebook
echo ""
echo "📝 Step 4: Appending to science notebook..."
NOTEBOOK_ARGS=(
    --project-id "$PROJECT_ID"
    --experiment-id "$EXPERIMENT_ID"
    --repo "$REPO_NAME"
    --url "$URL"
    --baseline-json "$BASELINE_JSON"
    --after-json "${AFTER_JSON:-$BASELINE_JSON}"  # Use baseline if after not available
    --time-hours "$TIME_HOURS"
)

if [[ -n "$CLAIMS_REPORT_JSON" ]] && [[ -f "$CLAIMS_REPORT_JSON" ]]; then
    NOTEBOOK_ARGS+=(--claims-json "$CLAIMS_REPORT_JSON")
fi

if ! python3 scripts/append_science_notebook.py "${NOTEBOOK_ARGS[@]}"; then
    echo -e "${RED}❌ Failed to append to science notebook${NC}" >&2
    exit 1
fi

echo ""
echo -e "${GREEN}✅ MergeProof workflow complete!${NC}"
echo ""
echo "Summary:"
echo "  Baseline: $BASELINE_JSON"
if [[ -n "$AFTER_JSON" ]]; then
    echo "  After: $AFTER_JSON"
fi
if [[ -n "$CLAIMS_REPORT_JSON" ]]; then
    echo "  Claims Report: $CLAIMS_REPORT_JSON"
    echo "  Claims Report (MD): $CLAIMS_REPORT_MD"
fi
echo "  Science Notebook: Updated with experiment entry"

