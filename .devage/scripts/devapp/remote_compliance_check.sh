#!/bin/bash
# S² Remote Compliance Check
# Enforces enterprise architecture standards in remote VibeCodeApp environments

set -Eeuo pipefail

echo "✅ [S²] Running compliance check in remote environment..."
echo "📍 Working directory: $(pwd)"

COMPLIANCE_SCORE=0
TOTAL_CHECKS=5

# Check 1: Mandatory SRE endpoints exist
echo "🔍 [CHECK 1/5] Verifying SRE endpoints..."
if [[ -f "src/app/api/sre/live/route.ts" ]] || [[ -f "main.py" ]]; then
    echo "✅ SRE liveness endpoint found"
    ((COMPLIANCE_SCORE++))
else
    echo "❌ FATAL: Mandatory SRE endpoint /live is missing"
    echo "   Required: src/app/api/sre/live/route.ts OR main.py with /live endpoint"
fi

# Check 2: Readiness probe exists  
echo "🔍 [CHECK 2/5] Verifying readiness probe..."
if [[ -f "src/app/api/sre/ready/route.ts" ]] || grep -q "/ready" main.py 2>/dev/null; then
    echo "✅ SRE readiness endpoint found"
    ((COMPLIANCE_SCORE++))
else
    echo "⚠️  Warning: Readiness probe recommended for production"
fi

# Check 3: Golden Signals metrics
echo "🔍 [CHECK 3/5] Verifying Golden Signals..."
if [[ -f "src/app/api/sre/metrics/route.ts" ]] || grep -q "golden_signals" main.py 2>/dev/null; then
    echo "✅ Golden Signals metrics endpoint found"
    ((COMPLIANCE_SCORE++))
else
    echo "⚠️  Warning: Golden Signals metrics recommended"
fi

# Check 4: Cursor rules present
echo "🔍 [CHECK 4/5] Verifying development governance..."
if [[ -f ".cursorrules" ]]; then
    echo "✅ Cursor development rules found"
    ((COMPLIANCE_SCORE++))
else
    echo "⚠️  Warning: .cursorrules file missing - development standards not enforced"
fi

# Check 5: Package/dependency management
echo "🔍 [CHECK 5/5] Verifying dependency management..."
if [[ -f "package.json" ]] || [[ -f "requirements.txt" ]] || [[ -f "Cargo.toml" ]]; then
    echo "✅ Dependency management file found"
    ((COMPLIANCE_SCORE++))
else
    echo "❌ No dependency management file found (package.json, requirements.txt, etc.)"
fi

# Final assessment
echo ""
echo "📊 COMPLIANCE REPORT"
echo "==================="
echo "Score: $COMPLIANCE_SCORE/$TOTAL_CHECKS"
echo "Percentage: $(( COMPLIANCE_SCORE * 100 / TOTAL_CHECKS ))%"

if [[ $COMPLIANCE_SCORE -ge 3 ]]; then
    echo "✅ [S²] Compliance check PASSED. Ready for development."
    echo "🚀 You can now safely develop in Cursor with confidence."
    exit 0
else
    echo "❌ [S²] Compliance check FAILED."
    echo "⚠️  This environment does not meet S² enterprise standards."
    echo "📋 Required fixes:"
    echo "   - Add SRE endpoints: /live, /ready, /metrics"
    echo "   - Include .cursorrules for development governance" 
    echo "   - Ensure proper dependency management"
    exit 1
fi