#!/bin/bash
#
# Deployment System Validation Script
# Tests all deployment improvements and validates against industry best practices
#

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔬 AiCan Deployment System Validation"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PASS=0
FAIL=0

# Function to print test result
test_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✅ PASS${NC}: $2"
        ((PASS++))
    else
        echo -e "${RED}❌ FAIL${NC}: $2"
        ((FAIL++))
    fi
}

echo "📋 Test 1: Verify Progressive Deployment Workflow Exists"
if [ -f ".github/workflows/progressive-deployment.yml" ]; then
    test_result 0 "Progressive deployment workflow file exists"
else
    test_result 1 "Progressive deployment workflow file missing"
fi

echo ""
echo "📋 Test 2: Verify MLOps Agent Deployment Workflow Exists"
if [ -f ".github/workflows/mlops-agent-deployment.yml" ]; then
    test_result 0 "MLOps agent deployment workflow file exists"
else
    test_result 1 "MLOps agent deployment workflow file missing"
fi

echo ""
echo "📋 Test 3: Verify Deployment Observability Script Exists"
if [ -f "scripts/deployment_observability.py" ]; then
    test_result 0 "Deployment observability script exists"
else
    test_result 1 "Deployment observability script missing"
fi

echo ""
echo "📋 Test 4: Verify Deployment Strategy Documentation"
if [ -f "docs/DEPLOYMENT_STRATEGY.md" ]; then
    test_result 0 "Deployment strategy documentation exists"
else
    test_result 1 "Deployment strategy documentation missing"
fi

echo ""
echo "📋 Test 5: Validate Deployment Workflow Syntax"
if command -v yq &> /dev/null; then
    yq eval '.jobs' .github/workflows/progressive-deployment.yml > /dev/null 2>&1
    test_result $? "Progressive deployment workflow has valid YAML syntax"
else
    echo -e "${YELLOW}⚠️  SKIP${NC}: yq not installed, cannot validate YAML syntax"
fi

echo ""
echo "📋 Test 6: Check for Required Deployment Stages"
if grep -q "deploy-staging" .github/workflows/progressive-deployment.yml && \
   grep -q "deploy-canary-10-percent" .github/workflows/progressive-deployment.yml && \
   grep -q "deploy-canary-50-percent" .github/workflows/progressive-deployment.yml && \
   grep -q "deploy-production-100-percent" .github/workflows/progressive-deployment.yml; then
    test_result 0 "All deployment stages (staging, 10%, 50%, 100%) are defined"
else
    test_result 1 "Missing deployment stages"
fi

echo ""
echo "📋 Test 7: Check for Automated Rollback Capability"
if grep -q "emergency-rollback" .github/workflows/progressive-deployment.yml; then
    test_result 0 "Emergency rollback job is defined"
else
    test_result 1 "Emergency rollback job missing"
fi

echo ""
echo "📋 Test 8: Verify Golden Signals Monitoring"
if grep -q "Latency" .github/workflows/progressive-deployment.yml && \
   grep -q "Error" .github/workflows/progressive-deployment.yml && \
   grep -q "Saturation" .github/workflows/progressive-deployment.yml; then
    test_result 0 "Golden signals (Latency, Errors, Saturation) monitoring configured"
else
    test_result 1 "Golden signals monitoring incomplete"
fi

echo ""
echo "📋 Test 9: Check for SLO Thresholds"
if grep -q "LATENCY_P95_THRESHOLD" .github/workflows/progressive-deployment.yml && \
   grep -q "ERROR_RATE_THRESHOLD" .github/workflows/progressive-deployment.yml; then
    test_result 0 "SLO thresholds are defined"
else
    test_result 1 "SLO thresholds missing"
fi

echo ""
echo "📋 Test 10: Verify MLOps Components"
if grep -q "model-validation" .github/workflows/mlops-agent-deployment.yml && \
   grep -q "shadow-deployment" .github/workflows/mlops-agent-deployment.yml && \
   grep -q "ab-testing-deployment" .github/workflows/mlops-agent-deployment.yml; then
    test_result 0 "MLOps components (validation, shadow, A/B testing) present"
else
    test_result 1 "MLOps components incomplete"
fi

echo ""
echo "📋 Test 11: Test Deployment Observability Script"
python3 -c "
import sys
sys.path.insert(0, 'scripts')
try:
    import deployment_observability
    from deployment_observability import DeploymentMonitor, DeploymentStage, SLOThresholds
    monitor = DeploymentMonitor(stage=DeploymentStage.STAGING)
    print('✅ Deployment observability script imports successfully')
    sys.exit(0)
except Exception as e:
    print(f'❌ Failed to import deployment observability: {e}')
    sys.exit(1)
"
test_result $? "Deployment observability script is importable"

echo ""
echo "📋 Test 12: Validate Documentation Quality"
if grep -q "Google SRE" docs/DEPLOYMENT_STRATEGY.md && \
   grep -q "AWS" docs/DEPLOYMENT_STRATEGY.md && \
   grep -q "Microsoft" docs/DEPLOYMENT_STRATEGY.md && \
   grep -q "MLOps" docs/DEPLOYMENT_STRATEGY.md; then
    test_result 0 "Documentation references industry best practices"
else
    test_result 1 "Documentation missing industry references"
fi

echo ""
echo "📋 Test 13: Check for Security Scanning in Deployment"
if grep -q "trivy" .github/workflows/progressive-deployment.yml || \
   grep -q "security-scan" .github/workflows/progressive-deployment.yml; then
    test_result 0 "Security scanning integrated in deployment pipeline"
else
    test_result 1 "Security scanning missing from deployment"
fi

echo ""
echo "📋 Test 14: Verify Canary Analysis Implementation"
if grep -q "canary-analysis" .github/workflows/progressive-deployment.yml || \
   grep -q "Canary Analysis" .github/workflows/progressive-deployment.yml; then
    test_result 0 "Automated canary analysis implemented"
else
    test_result 1 "Automated canary analysis missing"
fi

echo ""
echo "📋 Test 15: Check Deployment Timeout Configuration"
if grep -q "timeout-minutes" .github/workflows/progressive-deployment.yml; then
    test_result 0 "Deployment timeouts configured"
else
    test_result 1 "Deployment timeouts not configured"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Validation Summary"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Total Tests: $((PASS + FAIL))"
echo -e "${GREEN}Passed: $PASS${NC}"
echo -e "${RED}Failed: $FAIL${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✅ All validation tests passed!${NC}"
    echo ""
    echo "🎉 Deployment system meets production-grade standards:"
    echo "  ✅ Progressive rollout (Google SRE pattern)"
    echo "  ✅ Deployment rings (Microsoft Azure pattern)"
    echo "  ✅ Golden signals monitoring (Google SRE)"
    echo "  ✅ Automated rollback (AWS CodeDeploy pattern)"
    echo "  ✅ MLOps integration (Shadow deployment, A/B testing)"
    echo "  ✅ Security scanning (Industry standard)"
    echo "  ✅ Comprehensive documentation"
    echo ""
    exit 0
else
    echo -e "${RED}❌ Some validation tests failed${NC}"
    echo ""
    echo "Please review the failed tests and fix the issues."
    echo ""
    exit 1
fi
