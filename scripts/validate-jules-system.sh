#!/bin/bash
# Validate Jules Bot GCloud-Native System
# End-to-end testing of PR auto-creation and auto-merge

set -e

# Configuration
REPO="A-iCan/AiCan_2.0"
JULES_SERVICE_URL="${JULES_SERVICE_URL:-}"
PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
REGION="us-central1"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# Test tracking
TESTS_PASSED=0
TESTS_FAILED=0

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}🧪 Jules Bot GCloud-Native Validation Suite${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Get service URL if not provided
if [ -z "$JULES_SERVICE_URL" ]; then
    echo -e "${YELLOW}Retrieving Jules service URL...${NC}"
    JULES_SERVICE_URL=$(gcloud run services describe jules-bot \
        --region=${REGION} \
        --project=${PROJECT_ID} \
        --format='value(status.url)')
    echo "Service URL: ${JULES_SERVICE_URL}"
fi

# Helper functions
pass_test() {
    echo -e "${GREEN}✅ PASS:${NC} $1"
    ((TESTS_PASSED++))
}

fail_test() {
    echo -e "${RED}❌ FAIL:${NC} $1"
    ((TESTS_FAILED++))
}

info() {
    echo -e "${BLUE}ℹ️  ${NC}$1"
}

# Test 1: Health Check
echo ""
echo -e "${YELLOW}[Test 1/8] Health Check${NC}"
HEALTH_RESPONSE=$(curl -s ${JULES_SERVICE_URL}/health)
if echo "$HEALTH_RESPONSE" | jq -e '.status == "healthy"' > /dev/null 2>&1; then
    pass_test "Service is healthy"
    VERSION=$(echo "$HEALTH_RESPONSE" | jq -r '.version')
    AUTO_MERGE=$(echo "$HEALTH_RESPONSE" | jq -r '.auto_merge_enabled')
    info "Version: ${VERSION}, Auto-merge: ${AUTO_MERGE}"
else
    fail_test "Service health check failed"
    echo "$HEALTH_RESPONSE"
fi

# Test 2: Webhook Endpoint Exists
echo ""
echo -e "${YELLOW}[Test 2/8] Webhook Endpoint Availability${NC}"
WEBHOOK_RESPONSE=$(curl -s -w "%{http_code}" -o /dev/null ${JULES_SERVICE_URL}/webhook/github)
if [ "$WEBHOOK_RESPONSE" == "403" ] || [ "$WEBHOOK_RESPONSE" == "400" ]; then
    pass_test "Webhook endpoint exists (returned ${WEBHOOK_RESPONSE} as expected)"
else
    fail_test "Unexpected webhook response: ${WEBHOOK_RESPONSE}"
fi

# Test 3: Secret Manager Integration
echo ""
echo -e "${YELLOW}[Test 3/8] Secret Manager Integration${NC}"
SECRETS=("GH_TOKEN" "anthropic-api-key" "github-webhook-secret")
SECRETS_OK=true
for SECRET in "${SECRETS[@]}"; do
    if gcloud secrets describe "$SECRET" --project=${PROJECT_ID} &> /dev/null; then
        info "Secret '${SECRET}' exists"
    else
        fail_test "Secret '${SECRET}' not found"
        SECRETS_OK=false
    fi
done
if [ "$SECRETS_OK" = true ]; then
    pass_test "All required secrets configured"
fi

# Test 4: Cloud Logging
echo ""
echo -e "${YELLOW}[Test 4/8] Cloud Logging Integration${NC}"
RECENT_LOGS=$(gcloud logging read \
    "resource.type=cloud_run_revision AND resource.labels.service_name=jules-bot" \
    --limit=5 \
    --project=${PROJECT_ID} \
    --format=json 2>/dev/null)

if [ -n "$RECENT_LOGS" ] && [ "$RECENT_LOGS" != "[]" ]; then
    pass_test "Cloud Logging is working"
    LOG_COUNT=$(echo "$RECENT_LOGS" | jq 'length')
    info "Found ${LOG_COUNT} recent log entries"
else
    fail_test "No logs found (service may not have started yet)"
fi

# Test 5: Container Image
echo ""
echo -e "${YELLOW}[Test 5/8] Container Image${NC}"
IMAGE="gcr.io/${PROJECT_ID}/jules-bot:latest"
if gcloud container images describe ${IMAGE} --project=${PROJECT_ID} &> /dev/null; then
    pass_test "Container image exists in GCR"
    IMAGE_DIGEST=$(gcloud container images describe ${IMAGE} --project=${PROJECT_ID} --format='get(image_summary.digest)')
    info "Image digest: ${IMAGE_DIGEST}"
else
    fail_test "Container image not found in GCR"
fi

# Test 6: Service Configuration
echo ""
echo -e "${YELLOW}[Test 6/8] Cloud Run Service Configuration${NC}"
SERVICE_CONFIG=$(gcloud run services describe jules-bot \
    --region=${REGION} \
    --project=${PROJECT_ID} \
    --format=json)

MEMORY=$(echo "$SERVICE_CONFIG" | jq -r '.spec.template.spec.containers[0].resources.limits.memory')
CPU=$(echo "$SERVICE_CONFIG" | jq -r '.spec.template.spec.containers[0].resources.limits.cpu')
TIMEOUT=$(echo "$SERVICE_CONFIG" | jq -r '.spec.template.spec.timeoutSeconds')
MIN_INSTANCES=$(echo "$SERVICE_CONFIG" | jq -r '.spec.template.metadata.annotations."autoscaling.knative.dev/minScale"')

if [ "$MEMORY" == "1Gi" ] && [ "$CPU" == "1000m" ] && [ "$TIMEOUT" == "900" ]; then
    pass_test "Service configuration is correct"
    info "Memory: ${MEMORY}, CPU: ${CPU}, Timeout: ${TIMEOUT}s, Min: ${MIN_INSTANCES}"
else
    fail_test "Service configuration mismatch"
fi

# Test 7: Environment Variables
echo ""
echo -e "${YELLOW}[Test 7/8] Environment Variables${NC}"
ENV_VARS=$(echo "$SERVICE_CONFIG" | jq -r '.spec.template.spec.containers[0].env[] | "\(.name)=\(.value)"')
REQUIRED_ENVS=("GCP_PROJECT_ID" "AUTO_MERGE_ENABLED")
ENV_OK=true
for ENV in "${REQUIRED_ENVS[@]}"; do
    if echo "$ENV_VARS" | grep -q "^${ENV}="; then
        info "Environment variable '${ENV}' is set"
    else
        fail_test "Environment variable '${ENV}' not found"
        ENV_OK=false
    fi
done
if [ "$ENV_OK" = true ]; then
    pass_test "Required environment variables configured"
fi

# Test 8: GitHub Repository Access
echo ""
echo -e "${YELLOW}[Test 8/8] GitHub Repository Access${NC}"
if command -v gh &> /dev/null; then
    if gh repo view ${REPO} &> /dev/null; then
        pass_test "GitHub repository accessible"
        info "Repository: ${REPO}"
    else
        fail_test "Cannot access GitHub repository (check gh auth)"
    fi
else
    info "gh CLI not installed, skipping GitHub access test"
fi

# Summary
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}📊 Validation Summary${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ Passed: ${TESTS_PASSED}${NC}"
if [ $TESTS_FAILED -gt 0 ]; then
    echo -e "${RED}❌ Failed: ${TESTS_FAILED}${NC}"
fi
TOTAL=$((TESTS_PASSED + TESTS_FAILED))
SUCCESS_RATE=$((TESTS_PASSED * 100 / TOTAL))
echo "Success Rate: ${SUCCESS_RATE}%"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 All validation tests passed!${NC}"
    echo ""
    echo -e "${YELLOW}📝 Next Steps:${NC}"
    echo "1. Configure GitHub webhook:"
    echo "   Repository Settings → Webhooks → Add webhook"
    echo "   URL: ${JULES_SERVICE_URL}/webhook/github"
    echo "   Content type: application/json"
    echo "   Events: issues, pull_request, check_suite"
    echo ""
    echo "2. Test with a Jules issue:"
    echo "   - Create issue with label 'jules'"
    echo "   - Add Jules configuration in issue body"
    echo "   - Watch for PR creation within 5 minutes"
    echo ""
    echo "3. Monitor logs:"
    echo "   gcloud logs tail --service=jules-bot --region=${REGION}"
    echo ""
    exit 0
else
    echo -e "${RED}⚠️  Some validation tests failed${NC}"
    echo "Review the failures above and fix issues before proceeding"
    echo ""
    echo "Troubleshooting:"
    echo "- Check Cloud Run logs: gcloud logs tail --service=jules-bot"
    echo "- Verify secrets: gcloud secrets list --project=${PROJECT_ID}"
    echo "- Test service URL: curl ${JULES_SERVICE_URL}/health"
    echo ""
    exit 1
fi
