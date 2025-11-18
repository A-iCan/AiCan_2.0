#!/usr/bin/env bash
# MergeProof Daily Monetization Sprint Runner
# Run this script every day to get your prioritized monetization actions
# [A]iCan Scientific Method - Revenue Engine

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  MergeProof Daily Monetization Sprint                        ║"
echo "║  [A]iCan Scientific Method - Revenue Engine                  ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check dependencies
echo "🔍 Checking dependencies..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10+"
    exit 1
fi

# Ensure PyYAML is installed
if ! python3 -c "import yaml" 2>/dev/null; then
    echo "⚠️  PyYAML not installed. Installing..."
    pip install -q PyYAML 2>/dev/null || {
        echo "⚠️  PyYAML installation failed. Trying user install..."
        pip install --user -q PyYAML || {
            echo "❌ Could not install PyYAML. Please install manually: pip install PyYAML"
            exit 1
        }
    }
fi

echo "✅ Dependencies OK"
echo ""

echo "🚀 Running MergeProof Monetization Sprint Engine..."
echo ""

# Run the monetization sprint engine
python3 scripts/monetization_sprint.py

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "📋 NEXT ACTIONS:"
echo ""
echo "1. Review the ranked experiments above"
echo "2. Open DevAge/monetization/_generated/ to see:"
echo "   - monetization_plan_*.json (full plan with all data)"
echo "   - monetization_log_*.csv (CSV template for logging results)"
echo ""
echo "3. Execute the TOP 1-3 experiments by EV/hour TODAY:"
echo "   - Pick experiments that fit your available hours"
echo "   - Focus on warm channels (LinkedIn DMs, warm emails) first"
echo "   - Log REAL results in the CSV"
echo ""
echo "4. After executing, update EXPERIMENTS_MERGEPROOF.yaml with:"
echo "   - Actual leads contacted"
echo "   - Actual conversion rates (lead→call, call→deal)"
echo "   - Actual revenue realized"
echo ""
echo "5. Re-run this script tomorrow to get updated rankings"
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "💡 PRO TIP: The #1 ranked experiment (highest EV/hour) should"
echo "   be your FIRST action today. Maximum leverage for your time."
echo ""
echo "📊 View Top P0 Tasks (if jq installed):"
echo "   cat DevAge/monetization/_generated/monetization_plan_*.json | jq -r '.experiments_ranked[] | \"[\(.channel)] EV: $\(.ev_per_hour)/hr | Revenue: $\(.expected_revenue)\"'"
echo ""
echo "⚠️  SCIENTIFIC NOTE: Current probabilities are optimistic (2-3× industry average)."
echo "   Use conservative estimates for planning until n≥30 samples collected."
echo "   See: DevAge/monetization/SCIENTIFIC_VALIDATION_REPORT.md"
echo ""
echo "✅ Daily sprint complete. Now execute and log results!"
echo ""
