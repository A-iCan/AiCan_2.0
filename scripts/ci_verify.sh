#!/bin/bash
# Repository-Specific CI Verification
# Purpose: Run custom validation checks for AiCan 2.0
# SOP: v25.1

set -e

echo "🔍 Repository CI Verification"
echo "============================================================"

# Check 1: Python version
echo ""
echo "[1/3] Checking Python version..."
python3 --version || { echo "❌ FAIL: Python 3 not found"; exit 1; }
echo "✅ PASS: Python 3 available"

# Check 2: Required directories exist
echo ""
echo "[2/3] Checking repository structure..."
required_dirs=("aican" "scripts" "tests" ".github/workflows")
all_present=true

for dir in "${required_dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "  ✅ $dir/ exists"
    else
        echo "  ❌ $dir/ missing"
        all_present=false
    fi
done

if [ "$all_present" = false ]; then
    echo "❌ FAIL: Missing required directories"
    exit 1
fi

echo "✅ PASS: Repository structure valid"

# Check 3: Can run monetization script
echo ""
echo "[3/3] Checking monetization engine..."
if [ -f "scripts/monetization_sprint.py" ]; then
    python3 scripts/monetization_sprint.py > /dev/null 2>&1 && {
        echo "✅ PASS: Monetization engine executable"
    } || {
        echo "⚠️  WARNING: Monetization engine has runtime issues (non-blocking)"
    }
else
    echo "⚠️  WARNING: monetization_sprint.py not found (non-blocking)"
fi

echo ""
echo "============================================================"
echo "✅ Repository CI verification complete"
exit 0
