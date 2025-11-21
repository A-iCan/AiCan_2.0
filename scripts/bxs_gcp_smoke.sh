#!/bin/bash
##
## BXS GCP Smoke Test
##
## This script performs a basic health check against the BXS API
## deployed on Google Cloud Platform (Cloud Run).
##
## Usage:
##   ./scripts/bxs_gcp_smoke.sh
##
## Exit codes:
##   0 - Health check passed
##   1 - Health check failed (API unreachable or unhealthy)
##   2 - Configuration error (deployment URL not set)
##

set -e

# Load BXS deployment URL from documentation
DEPLOYMENT_DOC="docs/BXS_DEPLOYMENT.md"

if [[ ! -f "$DEPLOYMENT_DOC" ]]; then
    echo "❌ ERROR: $DEPLOYMENT_DOC not found"
    echo "   Please create this file with BXS_GCLOUD_URL variable"
    exit 2
fi

# Extract BXS_GCLOUD_URL from deployment doc
BXS_URL=$(grep "BXS_GCLOUD_URL" "$DEPLOYMENT_DOC" | cut -d'=' -f2 | tr -d ' ')

if [[ -z "$BXS_URL" ]]; then
    echo "❌ ERROR: BXS_GCLOUD_URL not set in $DEPLOYMENT_DOC"
    exit 2
fi

echo "🧪 BXS GCP Smoke Test"
echo "="
echo "Target URL: $BXS_URL"
echo ""

# Perform health check with curl
echo "[1/2] Testing health endpoint..."
HTTP_CODE=$(curl -fsS -w "%{http_code}" -o /tmp/bxs_health.json "$BXS_URL/health" || echo "000")

if [[ "$HTTP_CODE" != "200" ]]; then
    echo "❌ FAILED: HTTP $HTTP_CODE"
    echo "   Expected: 200 OK"
    exit 1
fi

echo "✓ HTTP 200 OK"

# Verify JSON response contains expected fields
echo ""
echo "[2/2] Verifying health response..."
if ! command -v jq &> /dev/null; then
    echo "⚠ Warning: jq not installed, skipping JSON validation"
    echo "✓ Health check passed (basic)"
    exit 0
fi

STATUS=$(jq -r '.status' /tmp/bxs_health.json 2>/dev/null || echo "unknown")
UPTIME=$(jq -r '.uptime' /tmp/bxs_health.json 2>/dev/null || echo "0")
VERSION=$(jq -r '.version' /tmp/bxs_health.json 2>/dev/null || echo "unknown")

if [[ "$STATUS" != "healthy" ]]; then
    echo "❌ FAILED: status=$STATUS (expected 'healthy')"
    exit 1
fi

echo "✓ Status: $STATUS"
echo "✓ Uptime: ${UPTIME}s"
echo "✓ Version: $VERSION"
echo ""
echo "="
echo "✅ BXS GCP Smoke Test: PASSED"
echo "="
exit 0
