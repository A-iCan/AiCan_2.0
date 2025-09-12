#!/bin/bash
set -euo pipefail

echo "🔍 S² Compliance Gate - Calculating Score"
echo "======================================="

SCORE=0
MAX_SCORE=100
PASSING_THRESHOLD=80

# Check 1: Contracts (20 points)
echo "📋 Checking contracts..."
if [ -f specs/s2-api.yaml ] && command -v spectral >/dev/null 2>&1; then
    if spectral lint specs/s2-api.yaml --format stylish 2>/dev/null; then
        echo "  ✅ OpenAPI spec valid (+10)"
        SCORE=$((SCORE + 10))
    else
        echo "  ❌ OpenAPI spec invalid (0)"
    fi
else
    echo "  ⚠️  OpenAPI spec missing or Spectral not available (0)"
fi

if [ -f schemas/blueprint.schema.json ] && command -v ajv >/dev/null 2>&1; then
    if compgen -G "blueprints/*.json" > /dev/null 2>&1; then
        if ajv validate -s schemas/blueprint.schema.json -d "blueprints/*.json" --strict=false >/dev/null 2>&1; then
            echo "  ✅ Blueprints valid (+10)"
            SCORE=$((SCORE + 10))
        else
            echo "  ❌ Blueprint validation failed (0)"
        fi
    else
        echo "  ⚠️  No blueprints found (0)"
    fi
else
    echo "  ⚠️  Blueprint schema missing or AJV not available (0)"
fi

# Check 2: Security (30 points)
echo "🔒 Checking security..."
if [ -f .artifacts/trivy-high-critical ]; then
    echo "  ❌ High/Critical vulnerabilities found (0)"
else
    echo "  ✅ No high/critical vulnerabilities (+15)"
    SCORE=$((SCORE + 15))
fi

if [ -f .artifacts/codeql-done ]; then
    echo "  ✅ CodeQL analysis completed (+15)"
    SCORE=$((SCORE + 15))
else
    echo "  ❌ CodeQL analysis missing (0)"
fi

# Check 3: SRE Health (20 points)  
echo "🏥 Checking SRE health..."
if [ -f scripts/ci/require_ready.sh ]; then
    echo "  ✅ Health check script exists (+10)"
    SCORE=$((SCORE + 10))
    
    # Test if we can validate a dummy endpoint (mock)
    if bash scripts/ci/require_ready.sh "http://httpbin.org/status/200" 2>/dev/null; then
        echo "  ✅ Health check script functional (+10)"
        SCORE=$((SCORE + 10))
    else
        echo "  ⚠️  Health check script needs improvement (0)"
    fi
else
    echo "  ❌ Health check script missing (0)"
fi

# Check 4: S² Coordination (15 points)
echo "🎯 Checking S² coordination..."
if [ -d .s2_coordination ]; then
    coordination_files=$(find .s2_coordination -name "status_*.json" 2>/dev/null | wc -l)
    if [ "$coordination_files" -ge 1 ]; then
        echo "  ✅ S² coordination active (+15)"
        SCORE=$((SCORE + 15))
    else
        echo "  ⚠️  S² coordination inactive (0)"
    fi
else
    echo "  ❌ S² coordination not initialized (0)"
fi

# Check 5: Documentation (15 points)
echo "📚 Checking documentation..."
if [ -f README.md ] || [ -f docs/README.md ]; then
    echo "  ✅ README exists (+8)"
    SCORE=$((SCORE + 8))
else
    echo "  ❌ README missing (0)"
fi

if [ -f CLAUDE.md ] || [ -f .claude.md ]; then
    echo "  ✅ Claude documentation exists (+7)"
    SCORE=$((SCORE + 7))
else
    echo "  ❌ Claude documentation missing (0)"
fi

# Calculate percentage
PERCENTAGE=$((SCORE * 100 / MAX_SCORE))

echo ""
echo "📊 S² Compliance Score: $SCORE/$MAX_SCORE ($PERCENTAGE%)"
echo ""

if [ "$PERCENTAGE" -ge "$PASSING_THRESHOLD" ]; then
    echo "✅ COMPLIANCE GATE PASSED (≥$PASSING_THRESHOLD%)"
    echo "🚀 Authorized for production deployment"
    exit 0
else
    echo "❌ COMPLIANCE GATE FAILED (<$PASSING_THRESHOLD%)"
    echo "🚫 Blocked from production deployment"
    echo ""
    echo "Required improvements:"
    echo "  - Add missing contracts and validation"
    echo "  - Fix security vulnerabilities" 
    echo "  - Implement SRE health checks"
    echo "  - Initialize S² coordination"
    echo "  - Add comprehensive documentation"
    exit 1
fi
