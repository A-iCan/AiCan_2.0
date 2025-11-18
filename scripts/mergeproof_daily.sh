#!/usr/bin/env bash
# MergeProof Daily Monetization Sprint Runner
# Run this script every day to get your prioritized monetization actions

set -euo pipefail

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  MergeProof Daily Monetization Sprint                        ║"
echo "║  [A]iCan Scientific Method - Revenue Engine                  ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check dependencies
echo "🔍 Checking dependencies..."
if ! command -v python &> /dev/null; then
    echo "❌ Python not found. Please install Python 3.10+"
    exit 1
fi

# Ensure PyYAML is installed
echo "📦 Ensuring PyYAML is installed..."
pip install -q PyYAML 2>/dev/null || {
    echo "⚠️  PyYAML installation failed. Trying user install..."
    pip install --user -q PyYAML || {
        echo "❌ Could not install PyYAML. Please install manually: pip install PyYAML"
        exit 1
    }
}

echo ""
echo "🚀 Running MergeProof Monetization Sprint Engine..."
echo ""

# Run the monetization sprint engine
python scripts/monetization_sprint.py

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
echo "✅ Daily sprint complete. Now execute and log results!"
echo ""
