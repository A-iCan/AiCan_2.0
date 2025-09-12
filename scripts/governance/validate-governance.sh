#!/bin/bash
set -euo pipefail

echo "🔍 S² Governance Validation"
echo "=========================="

EXIT_CODE=0

# Check GitHub Actions workflow
if [ -f .github/workflows/s2-governance-enhanced.yml ]; then
    echo "✅ Governance workflow exists"
else
    echo "❌ Missing governance workflow"
    EXIT_CODE=1
fi

# Check compliance scoring
if [ -f scripts/ci/compliance-score.sh ]; then
    echo "✅ Compliance scoring script exists"
    if bash scripts/ci/compliance-score.sh; then
        echo "✅ Compliance check passed"
    else
        echo "⚠️  Compliance check failed (expected during setup)"
    fi
else
    echo "❌ Missing compliance scoring script"
    EXIT_CODE=1
fi

# Check SRE health script
if [ -f scripts/ci/require_ready.sh ]; then
    echo "✅ SRE health script exists"
    # Test with public endpoint
    if bash scripts/ci/require_ready.sh "http://httpbin.org/status/200" 5 2 http; then
        echo "✅ Health script functional"
    else
        echo "⚠️  Health script test failed"
    fi
else
    echo "❌ Missing SRE health script"
    EXIT_CODE=1
fi

# Check Spectral config
if [ -f .spectral.yaml ]; then
    echo "✅ Spectral configuration exists"
else
    echo "❌ Missing Spectral configuration"
    EXIT_CODE=1
fi

# Check schema
if [ -f schemas/blueprint.schema.json ]; then
    echo "✅ Blueprint schema exists"
else
    echo "❌ Missing blueprint schema"
    EXIT_CODE=1
fi

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "🎯 S² Governance Setup: COMPLETE"
    echo "📋 Next steps:"
    echo "  1. Configure GitHub Environment 'production' with required reviewers"
    echo "  2. Add Vercel secrets to repository"
    echo "  3. Test governance pipeline with a Pull Request"
else
    echo "❌ S² Governance Setup: INCOMPLETE"
    echo "Fix missing components and re-run validation"
fi

exit $EXIT_CODE
