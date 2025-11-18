#!/bin/bash
# Deployment Readiness Check
# Purpose: Verify system is ready for production deployment
# SOP: v25.1

set -e

echo "🚀 Deployment Readiness Check"
echo "============================================================"

readiness_score=0
max_score=4

# Check 1: Tests exist
echo ""
echo "[1/4] Checking test suite..."
if [ -d "tests" ] && [ "$(find tests -name '*.py' | wc -l)" -gt 0 ]; then
    echo "✅ PASS: Test suite present"
    ((readiness_score++))
else
    echo "❌ FAIL: No test files found"
fi

# Check 2: CI workflow configured
echo ""
echo "[2/4] Checking CI configuration..."
if [ -f ".github/workflows/aican-scientific-gate.yml" ]; then
    echo "✅ PASS: Scientific Gate CI configured"
    ((readiness_score++))
else
    echo "❌ FAIL: No CI workflow found"
fi

# Check 3: Package structure valid
echo ""
echo "[3/4] Checking package structure..."
if [ -f "pyproject.toml" ] && [ -d "aican" ]; then
    echo "✅ PASS: Package structure valid"
    ((readiness_score++))
else
    echo "❌ FAIL: Invalid package structure"
fi

# Check 4: No secrets in code
echo ""
echo "[4/4] Checking for secrets..."
# Simple check for common secret patterns
secret_found=false
if grep -r "sk-" --include="*.py" . 2>/dev/null | grep -v ".git" | grep -v "scripts/check-readiness.sh" > /dev/null; then
    echo "⚠️  WARNING: Possible API key found"
    secret_found=true
fi

if [ "$secret_found" = false ]; then
    echo "✅ PASS: No obvious secrets detected"
    ((readiness_score++))
else
    echo "❌ FAIL: Potential secrets found in code"
fi

# Summary
echo ""
echo "============================================================"
echo "📊 Readiness Score: $readiness_score/$max_score"

if [ $readiness_score -ge 3 ]; then
    echo "✅ System is ready for deployment"
    exit 0
else
    echo "❌ System is NOT ready for deployment"
    exit 1
fi
