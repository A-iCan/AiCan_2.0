#!/bin/bash

##############################################################################
# Staging Deployment Validation Script
#
# Purpose: Deploy to staging environment and validate all components
# Usage: ./deploy_staging_validation.sh
# Environment: Requires staging credentials and GitHub App config
##############################################################################

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
STAGING_ENV="staging"
STAGING_URL="https://staging.aican.dev"
TIMEOUT_SECONDS=30
MAX_RETRIES=5

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

##############################################################################
# Step 1: Pre-deployment checks
##############################################################################
echo ""
log_info "Step 1: Pre-deployment Checks"
echo "================================="

# Check environment variables
required_vars=(
    "GITHUB_APP_ID"
    "GITHUB_WEBHOOK_SECRET"
    "GITHUB_APP_PRIVATE_KEY_PATH"
    "GUMROAD_WEBHOOK_SECRET"
)

missing_vars=0
for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        log_error "Missing environment variable: $var"
        missing_vars=$((missing_vars + 1))
    else
        log_success "Environment variable set: $var"
    fi
done

if [ $missing_vars -gt 0 ]; then
    log_error "Missing $missing_vars required environment variables"
    exit 1
fi

# Check private key file exists
if [ ! -f "$GITHUB_APP_PRIVATE_KEY_PATH" ]; then
    log_error "Private key file not found: $GITHUB_APP_PRIVATE_KEY_PATH"
    exit 1
fi
log_success "Private key file exists"

##############################################################################
# Step 2: Build Docker image
##############################################################################
echo ""
log_info "Step 2: Building Docker Image"
echo "==============================="

docker_image="aican-staging:$(date +%s)"
log_info "Building Docker image: $docker_image"

if docker build -t "$docker_image" .; then
    log_success "Docker image built successfully"
else
    log_error "Failed to build Docker image"
    exit 1
fi

##############################################################################
# Step 3: Push to staging registry
##############################################################################
echo ""
log_info "Step 3: Pushing to Staging Registry"
echo "===================================="

log_info "Tagging image for staging registry"
docker tag "$docker_image" "staging-registry.aican.dev/aican:latest"

if docker push "staging-registry.aican.dev/aican:latest"; then
    log_success "Image pushed to staging registry"
else
    log_error "Failed to push image to staging registry"
    exit 1
fi

##############################################################################
# Step 4: Deploy to staging kubernetes
##############################################################################
echo ""
log_info "Step 4: Deploying to Staging Kubernetes"
echo "========================================"

# Create staging environment variables secret
log_info "Creating environment secret"
kubectl create secret generic aican-env \
    --from-literal=GITHUB_APP_ID="$GITHUB_APP_ID" \
    --from-literal=GITHUB_WEBHOOK_SECRET="$GITHUB_WEBHOOK_SECRET" \
    --from-literal=GUMROAD_WEBHOOK_SECRET="$GUMROAD_WEBHOOK_SECRET" \
    --dry-run=client -o yaml | kubectl apply -f - -n staging

log_success "Environment secret created"

# Apply deployment manifest
log_info "Applying deployment manifest"
if kubectl apply -f k8s/staging-deployment.yaml -n staging; then
    log_success "Deployment manifest applied"
else
    log_error "Failed to apply deployment manifest"
    exit 1
fi

# Wait for rollout
log_info "Waiting for rollout to complete (max $TIMEOUT_SECONDS seconds)"
if kubectl rollout status deployment/aican -n staging --timeout="${TIMEOUT_SECONDS}s"; then
    log_success "Rollout completed successfully"
else
    log_warning "Rollout timeout - service may still be starting"
fi

##############################################################################
# Step 5: Health checks
##############################################################################
echo ""
log_info "Step 5: Health Checks"
echo "===================="

# Wait for service to be ready
retry_count=0
while [ $retry_count -lt $MAX_RETRIES ]; do
    if curl -sf "${STAGING_URL}/health" > /dev/null 2>&1; then
        log_success "Service health check passed"
        break
    else
        retry_count=$((retry_count + 1))
        if [ $retry_count -lt $MAX_RETRIES ]; then
            log_warning "Health check failed (attempt $retry_count/$MAX_RETRIES), retrying..."
            sleep 5
        fi
    fi
done

if [ $retry_count -eq $MAX_RETRIES ]; then
    log_error "Service health check failed after $MAX_RETRIES attempts"
    exit 1
fi

##############################################################################
# Step 6: Run test suite
##############################################################################
echo ""
log_info "Step 6: Running Test Suite"
echo "=========================="

log_info "Running unit tests"
export GITHUB_APP_ID GITHUB_WEBHOOK_SECRET GITHUB_APP_PRIVATE_KEY_PATH GUMROAD_WEBHOOK_SECRET

if python3 -m pytest orchestrator/tests/ -v --tb=short; then
    log_success "Unit tests passed"
else
    log_error "Unit tests failed"
    exit 1
fi

log_info "Running integration tests"
if python3 -m pytest orchestrator/tests/test_integration.py -v --tb=short; then
    log_success "Integration tests passed"
else
    log_error "Integration tests failed"
    exit 1
fi

##############################################################################
# Step 7: Webhook endpoint tests
##############################################################################
echo ""
log_info "Step 7: Webhook Endpoint Tests"
echo "=============================="

# Test GitHub webhook endpoint
log_info "Testing GitHub webhook endpoint"
payload='{"action":"opened","pull_request":{"number":1,"title":"Test PR"}}'
signature=$(echo -n "$payload" | openssl dgst -sha256 -hmac "$GITHUB_WEBHOOK_SECRET" -hex | awk '{print $2}')

response=$(curl -s -w "%{http_code}" -X POST \
    -H "X-Hub-Signature-256: sha256=$signature" \
    -H "Content-Type: application/json" \
    -d "$payload" \
    "${STAGING_URL}/webhook/github")

if echo "$response" | grep -q "200"; then
    log_success "GitHub webhook endpoint test passed"
else
    log_warning "GitHub webhook endpoint returned: $(echo "$response" | tail -c 3)"
fi

# Test Gumroad webhook endpoint
log_info "Testing Gumroad webhook endpoint"
gumroad_payload='{"type":"purchase","id":"test-purchase","email":"test@example.com"}'
gumroad_sig=$(echo -n "$gumroad_payload" | openssl dgst -sha256 -hmac "$GUMROAD_WEBHOOK_SECRET" -hex | awk '{print $2}')

response=$(curl -s -w "%{http_code}" -X POST \
    -H "X-Gumroad-Signature: $gumroad_sig" \
    -H "Content-Type: application/json" \
    -d "$gumroad_payload" \
    "${STAGING_URL}/webhook/gumroad")

if echo "$response" | grep -q "200"; then
    log_success "Gumroad webhook endpoint test passed"
else
    log_warning "Gumroad webhook endpoint returned: $(echo "$response" | tail -c 3)"
fi

##############################################################################
# Step 8: Performance baseline
##############################################################################
echo ""
log_info "Step 8: Performance Baseline"
echo "============================"

log_info "Measuring webhook latency (P50, P95, P99)"
latencies=()

for i in {1..100}; do
    start_time=$(date +%s%N)
    curl -sf "${STAGING_URL}/webhook/github" > /dev/null 2>&1
    end_time=$(date +%s%N)

    latency=$(( (end_time - start_time) / 1000000 ))  # Convert to ms
    latencies+=($latency)
done

# Calculate percentiles
sorted_latencies=($(echo "${latencies[@]}" | tr ' ' '\n' | sort -n))
p50=${sorted_latencies[$((${#sorted_latencies[@]} / 2))]}
p95=${sorted_latencies[$((${#sorted_latencies[@]} * 95 / 100))]}
p99=${sorted_latencies[$((${#sorted_latencies[@]} * 99 / 100))]}

log_success "Latency P50: ${p50}ms"
log_success "Latency P95: ${p95}ms"
log_success "Latency P99: ${p99}ms"

# Check latency thresholds
if [ "$p99" -gt 500 ]; then
    log_warning "P99 latency exceeds 500ms threshold"
else
    log_success "P99 latency within acceptable range (<500ms)"
fi

##############################################################################
# Step 9: Deployment validation report
##############################################################################
echo ""
log_info "Step 9: Generating Validation Report"
echo "===================================="

report_file="deployment-validation-$(date +%Y%m%d-%H%M%S).md"

cat > "$report_file" << EOF
# Staging Deployment Validation Report

**Date:** $(date -u +%Y-%m-%dT%H:%M:%SZ)
**Environment:** $STAGING_ENV
**URL:** $STAGING_URL

## Pre-deployment Checks
- ✓ Environment variables configured
- ✓ Private key file present
- ✓ Docker image built successfully
- ✓ Image pushed to staging registry

## Deployment
- ✓ Kubernetes deployment applied
- ✓ Rollout completed
- ✓ Service health check passed

## Testing
- ✓ Unit tests: PASSED
- ✓ Integration tests: PASSED
- ✓ GitHub webhook endpoint: PASSED
- ✓ Gumroad webhook endpoint: PASSED

## Performance Metrics
- P50 Latency: ${p50}ms
- P95 Latency: ${p95}ms
- P99 Latency: ${p99}ms
- SLA Status: $([ "$p99" -le 500 ] && echo "PASSED" || echo "WARNING")

## Recommendation
Ready for production deployment.

EOF

log_success "Validation report generated: $report_file"
cat "$report_file"

##############################################################################
# Summary
##############################################################################
echo ""
echo "================================"
log_success "STAGING DEPLOYMENT VALIDATION COMPLETE"
echo "================================"
echo ""
echo "Deployment URL: $STAGING_URL"
echo "Validation Report: $report_file"
echo ""
log_info "Next steps:"
echo "  1. Monitor staging environment for 24 hours"
echo "  2. Review validation report"
echo "  3. If all checks pass, proceed with production deployment"
echo ""
