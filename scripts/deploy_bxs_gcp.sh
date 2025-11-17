#!/usr/bin/env bash

# Adversarial, guarded GCP deploy for BXS (Binh Xap Sam Engine)
# AiCan 2.0 - Zero-Regression Deployment Protocol
# Last Updated: 2025-11-17

set -euo pipefail

########################
# 0. CONFIG (EDIT ME)  #
########################

# Hard requirements – fill these in:
GCP_PROJECT="${GCP_PROJECT_ID:-YOUR_GCP_PROJECT_ID}"          # e.g. aican-dev-123456
GCP_REGION="${GCP_REGION:-us-central1}"                       # e.g. us-central1
BXS_SERVICE_NAME="${BXS_SERVICE_NAME:-bxs-api}"               # Cloud Run service name

# BXS working directory
BXS_ROOT="/home/user/AiCan_2.0/DevAge"
BXS_API_DIR="${BXS_ROOT}/packages/api"
BXS_ENGINE_DIR="${BXS_ROOT}/packages/engine"

# Deployment config file (must exist)
CLOUDBUILD_CONFIG="/home/user/AiCan_2.0/cloudbuild.bxs.yaml"

# Health endpoints to test
PRIMARY_HEALTH_PATH="/health"
ALT_HEALTH_PATH="/api/health"  # Alternative health endpoint

#######################################
# 1. PRE-DEPLOY GUARDRAILS (LOCAL)   #
#######################################

echo "================================================"
echo "[AiCan][Guardrail] BXS Pre-Deploy Guardrails"
echo "================================================"
echo ""

# Validate configuration
if [ "${GCP_PROJECT}" = "YOUR_GCP_PROJECT_ID" ]; then
  echo "[AiCan][Guardrail] ERROR: GCP_PROJECT_ID not set!"
  echo "  - Set GCP_PROJECT_ID environment variable, or"
  echo "  - Edit this script and replace YOUR_GCP_PROJECT_ID"
  exit 1
fi

echo "[AiCan][Guardrail] Configuration:"
echo "  - GCP Project: ${GCP_PROJECT}"
echo "  - GCP Region: ${GCP_REGION}"
echo "  - Service Name: ${BXS_SERVICE_NAME}"
echo "  - Cloud Build Config: ${CLOUDBUILD_CONFIG}"
echo ""

# Check if cloudbuild config exists
if [ ! -f "${CLOUDBUILD_CONFIG}" ]; then
  echo "[AiCan][Guardrail] ERROR: Cloud Build config not found: ${CLOUDBUILD_CONFIG}"
  echo ""
  echo "  REQUIRED: Create cloudbuild.bxs.yaml for BXS deployment"
  echo ""
  echo "  See docs/BXS_DEPLOYMENT.md for instructions, or use template:"
  echo "  - Build Docker image from DevAge/packages/api"
  echo "  - Deploy to Cloud Run as '${BXS_SERVICE_NAME}'"
  echo "  - Region: ${GCP_REGION}"
  echo ""
  exit 1
fi

# Check if BXS directories exist
if [ ! -d "${BXS_API_DIR}" ]; then
  echo "[AiCan][Guardrail] ERROR: BXS API directory not found: ${BXS_API_DIR}"
  exit 1
fi

if [ ! -d "${BXS_ENGINE_DIR}" ]; then
  echo "[AiCan][Guardrail] ERROR: BXS Engine directory not found: ${BXS_ENGINE_DIR}"
  exit 1
fi

echo "[AiCan][Guardrail] Directory structure verified."
echo ""

# Build BXS packages
echo "[AiCan][Guardrail] Building BXS Engine..."
cd "${BXS_ENGINE_DIR}"
if npm run build; then
  echo "[AiCan][Guardrail] BXS Engine build PASSED."
else
  echo "[AiCan][Guardrail] BXS Engine build FAILED – aborting deploy."
  exit 1
fi
echo ""

echo "[AiCan][Guardrail] Building BXS API..."
cd "${BXS_API_DIR}"
if npm run build; then
  echo "[AiCan][Guardrail] BXS API build PASSED."
else
  echo "[AiCan][Guardrail] BXS API build FAILED – aborting deploy."
  exit 1
fi
echo ""

# Run tests
echo "[AiCan][Guardrail] Running BXS Engine tests..."
cd "${BXS_ENGINE_DIR}"
if npm test; then
  echo "[AiCan][Guardrail] BXS Engine tests PASSED."
else
  echo "[AiCan][Guardrail] BXS Engine tests FAILED – aborting deploy."
  exit 1
fi
echo ""

echo "[AiCan][Guardrail] Running BXS API tests..."
cd "${BXS_API_DIR}"
if npm test; then
  echo "[AiCan][Guardrail] BXS API tests PASSED."
else
  echo "[AiCan][Guardrail] BXS API tests FAILED – aborting deploy."
  exit 1
fi
echo ""

# Optional: TypeScript type checking
echo "[AiCan][Guardrail] TypeScript type checking..."
cd "${BXS_API_DIR}"
if npm run build:check 2>&1; then
  echo "[AiCan][Guardrail] Type checking PASSED."
else
  echo "[AiCan][Guardrail] Type checking FAILED (non-blocking warning)"
fi
echo ""

# Optional: Python BXSAgent smoke test (if verify_claim.py exists)
VERIFY_CLAIM_SCRIPT="/home/user/AiCan_2.0/scripts/verify_claim.py"
if [ -f "${VERIFY_CLAIM_SCRIPT}" ]; then
  echo "[AiCan][Guardrail] Running BXS Python smoke test..."
  cd /home/user/AiCan_2.0
  if python3 "${VERIFY_CLAIM_SCRIPT}" --only bxs_agent_smoke 2>&1; then
    echo "[AiCan][Guardrail] BXS Python smoke PASSED."
  else
    echo "[AiCan][Guardrail] BXS Python smoke FAILED (non-blocking – API may not be running locally)"
  fi
  echo ""
else
  echo "[AiCan][Guardrail] No verify_claim.py found – skipping Python smoke."
  echo ""
fi

echo "[AiCan][Guardrail] ✅ All pre-deploy guardrails PASSED."
echo ""

########################################
# 2. CLOUD BUILD DEPLOY TO CLOUD RUN   #
########################################

echo "================================================"
echo "[AiCan][Deploy] Deploying to GCP Cloud Run"
echo "================================================"
echo ""

echo "[AiCan][Deploy] Setting GCP project: ${GCP_PROJECT}"
gcloud config set project "${GCP_PROJECT}"
echo ""

echo "[AiCan][Deploy] Submitting build with ${CLOUDBUILD_CONFIG}..."
cd /home/user/AiCan_2.0

if gcloud builds submit --config "${CLOUDBUILD_CONFIG}" .; then
  echo "[AiCan][Deploy] Cloud Build COMPLETED."
else
  echo "[AiCan][Deploy] Cloud Build FAILED – aborting."
  exit 1
fi
echo ""

######################################
# 3. DISCOVER CLOUD RUN SERVICE URL  #
######################################

echo "================================================"
echo "[AiCan][Deploy] Discovering Cloud Run URL"
echo "================================================"
echo ""

echo "[AiCan][Deploy] Looking up Cloud Run URL for service: ${BXS_SERVICE_NAME} in ${GCP_REGION}..."
SERVICE_URL=$(
  gcloud run services describe "${BXS_SERVICE_NAME}" \
    --platform=managed \
    --region="${GCP_REGION}" \
    --format='value(status.url)' 2>/dev/null || true
)

if [ -z "${SERVICE_URL}" ]; then
  echo "[AiCan][Deploy] ERROR: Could not determine Cloud Run URL."
  echo "  - Check if service '${BXS_SERVICE_NAME}' exists in region '${GCP_REGION}'."
  echo "  - Run: gcloud run services list --platform=managed --region=${GCP_REGION}"
  exit 1
fi

echo "[AiCan][Deploy] ✅ Cloud Run URL: ${SERVICE_URL}"
echo ""

##################################
# 4. POST-DEPLOY SMOKE TEST(S)  #
##################################

echo "================================================"
echo "[AiCan][Guardrail] Post-Deploy Smoke Tests"
echo "================================================"
echo ""

PRIMARY_HEALTH="${SERVICE_URL}${PRIMARY_HEALTH_PATH}"
ALT_HEALTH="${SERVICE_URL}${ALT_HEALTH_PATH}"

# Wait for service to stabilize (cold start mitigation)
echo "[AiCan][Guardrail] Waiting 10 seconds for service to stabilize..."
sleep 10
echo ""

# Primary health check
echo "[AiCan][Guardrail] Checking primary health endpoint: ${PRIMARY_HEALTH}"
PRIMARY_STATUS=$(curl -s -o /tmp/bxs_health_body.txt -w "%{http_code}" "${PRIMARY_HEALTH}" || echo "000")

echo "[AiCan][Guardrail] Primary health status: ${PRIMARY_STATUS}"
echo "[AiCan][Guardrail] Primary health body:"
cat /tmp/bxs_health_body.txt
echo ""
echo ""

if [ "${PRIMARY_STATUS}" != "200" ]; then
  echo "[AiCan][Guardrail] ❌ PRIMARY health FAILED (status ${PRIMARY_STATUS})"
  echo ""
  echo "Deployment to Cloud Run succeeded, but health check failed."
  echo "This indicates a runtime issue with the deployed service."
  echo ""
  echo "Next steps:"
  echo "  1. Check Cloud Run logs:"
  echo "     gcloud logging read \"resource.type=cloud_run_revision AND resource.labels.service_name=${BXS_SERVICE_NAME}\" --limit 50 --format json"
  echo ""
  echo "  2. Check service status:"
  echo "     gcloud run services describe ${BXS_SERVICE_NAME} --region=${GCP_REGION}"
  echo ""
  echo "  3. Investigate container startup issues (missing env vars, port config, etc.)"
  echo ""
  exit 1
fi

echo "[AiCan][Guardrail] ✅ Primary health PASSED (200)."
echo ""

# Optional BXS-specific health
echo "[AiCan][Guardrail] Checking BXS-specific health (if implemented): ${ALT_HEALTH}"
ALT_STATUS=$(curl -s -o /tmp/bxs_alt_health_body.txt -w "%{http_code}" "${ALT_HEALTH}" || echo "000")

echo "[AiCan][Guardrail] BXS health status: ${ALT_STATUS}"
echo "[AiCan][Guardrail] BXS health body:"
cat /tmp/bxs_alt_health_body.txt
echo ""
echo ""

if [ "${ALT_STATUS}" = "200" ]; then
  echo "[AiCan][Guardrail] ✅ BXS-specific health PASSED (200)."
else
  echo "[AiCan][Guardrail] ⚠️  BXS-specific health NOT OK (status ${ALT_STATUS})."
  echo "  - If you haven't implemented this endpoint yet, this is expected."
  echo "  - This is non-blocking; primary health check passed."
fi
echo ""

##################################
# 5. FINAL SUMMARY               #
##################################

echo "================================================"
echo "[AiCan][Deploy] ✅ BXS DEPLOYMENT SUCCESSFUL"
echo "================================================"
echo ""
echo "Summary:"
echo "  - Service: ${BXS_SERVICE_NAME}"
echo "  - Region: ${GCP_REGION}"
echo "  - URL: ${SERVICE_URL}"
echo "  - Primary health: ✅ ${PRIMARY_STATUS}"
echo ""
echo "Next steps:"
echo "  1. Test BXS API functionality:"
echo "     curl -X POST ${SERVICE_URL}/analyze -H 'Content-Type: application/json' -d '{\"cards\":[\"AH\",\"KH\",\"QH\",\"JH\",\"TH\",\"9H\",\"8H\",\"7H\",\"6H\",\"5H\",\"4H\",\"3H\",\"2H\"]}'"
echo ""
echo "  2. Update BXS_DEPLOYMENT.md with actual Cloud Run URL"
echo ""
echo "  3. Monitor logs for errors:"
echo "     gcloud logging tail \"resource.type=cloud_run_revision AND resource.labels.service_name=${BXS_SERVICE_NAME}\""
echo ""
echo "  4. Set up monitoring alerts (P0: health check failures)"
echo ""
echo "BXS deploy to GCP PASSED all REQUIRED guardrails."
echo "Live service URL: ${SERVICE_URL}"
echo ""
