#!/bin/bash
# IAM Setup Script - Max Capability with Guardrails
# Creates service accounts and grants minimal permissions for Cloud Run deployment
#
# SOP v25.1 compliant
# Framework: NNP, F2S2, H0M

set -e

# Configuration (update these)
PROJECT_ID="${GCP_PROJECT_ID:-your-project-id}"
REGION="${GCP_REGION:-us-west1}"
SERVICE_NAME="${CLOUD_RUN_SERVICE_NAME:-bsx-coach}"
WIF_POOL_ID="${WIF_POOL_ID:-github-pool}"
WIF_PROVIDER_ID="${WIF_PROVIDER_ID:-github-provider}"

echo "================================================================================
🔐 IAM SETUP - MAX CAPABILITY WITH GUARDRAILS
================================================================================"

# Step 1: Create Service Accounts
echo ""
echo "Step 1: Creating service accounts..."

# CI Deployer
gcloud iam service-accounts create ci-deployer \
  --project=$PROJECT_ID \
  --display-name="CI Deployer (GitHub Actions/Cursor)" \
  --description="Deploys Cloud Run services via WIF" || echo "ci-deployer already exists"

# Runtime App
gcloud iam service-accounts create run-app \
  --project=$PROJECT_ID \
  --display-name="Cloud Run Runtime" \
  --description="Runtime identity for Cloud Run service" || echo "run-app already exists"

# Gateway Invoker
gcloud iam service-accounts create gateway-invoker \
  --project=$PROJECT_ID \
  --display-name="API Gateway Invoker" \
  --description="API Gateway service account for Cloud Run invocation" || echo "gateway-invoker already exists"

# Scheduler Bot
gcloud iam service-accounts create scheduler-bot \
  --project=$PROJECT_ID \
  --display-name="Cloud Scheduler Bot" \
  --description="Cloud Scheduler service account" || echo "scheduler-bot already exists"

echo "✅ Service accounts created"

# Step 2: Grant CI Deployer Permissions
echo ""
echo "Step 2: Granting CI deployer permissions..."

# Run Developer (deploy Cloud Run services)
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:ci-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.developer"

# Service Account User (impersonate runtime SA)
gcloud iam service-accounts add-iam-policy-binding run-app@${PROJECT_ID}.iam.gserviceaccount.com \
  --member="serviceAccount:ci-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser"

# Artifact Registry Writer (push images)
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:ci-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/artifactregistry.writer"

echo "✅ CI deployer permissions granted"

# Step 3: Grant Runtime App Permissions
echo ""
echo "Step 3: Granting runtime app permissions..."

# Secret Manager Accessor
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:run-app@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# Logging Writer
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:run-app@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/logging.logWriter"

# Monitoring Metric Writer
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:run-app@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/monitoring.metricWriter"

echo "✅ Runtime app permissions granted"

# Step 4: Grant Gateway Invoker Permissions
echo ""
echo "Step 4: Granting gateway invoker permissions..."

# Run Invoker (on Cloud Run service)
gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --member="serviceAccount:gateway-invoker@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

echo "✅ Gateway invoker permissions granted"

# Step 5: Grant Scheduler Bot Permissions
echo ""
echo "Step 5: Granting scheduler bot permissions..."

# Run Invoker (on Cloud Run service)
gcloud run services add-iam-policy-binding $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --member="serviceAccount:scheduler-bot@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.invoker"

echo "✅ Scheduler bot permissions granted"

# Step 6: Configure Workload Identity Federation (if pool exists)
echo ""
echo "Step 6: Configuring Workload Identity Federation..."

POOL_RESOURCE="projects/${PROJECT_ID}/locations/global/workloadIdentityPools/${WIF_POOL_ID}"
PROVIDER_RESOURCE="${POOL_RESOURCE}/providers/${WIF_PROVIDER_ID}"

# Check if pool exists
if gcloud iam workload-identity-pools describe $WIF_POOL_ID \
  --project=$PROJECT_ID \
  --location=global > /dev/null 2>&1; then
    
    # Allow GitHub OIDC principal to impersonate ci-deployer
    # With attribute condition: only A-iCan/AiCan_2.0 repo, main branch
    gcloud iam service-accounts add-iam-policy-binding \
      ci-deployer@${PROJECT_ID}.iam.gserviceaccount.com \
      --project=$PROJECT_ID \
      --role="roles/iam.workloadIdentityUser" \
      --member="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/A-iCan/AiCan_2.0"
    
    echo "✅ WIF configured for ci-deployer"
else
    echo "⚠️  WIF pool not found. Create it first (see docs/OIDC_SETUP.md)"
fi

# Step 7: Update Cloud Run Service to Use Runtime SA
echo ""
echo "Step 7: Updating Cloud Run service to use runtime SA..."

gcloud run services update $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --service-account=run-app@${PROJECT_ID}.iam.gserviceaccount.com || echo "⚠️  Service update skipped (may not exist yet)"

echo "✅ Cloud Run service configured"

# Summary
echo ""
echo "================================================================================
✅ IAM SETUP COMPLETE
================================================================================"

echo ""
echo "Service Accounts Created:"
echo "  ✅ ci-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
echo "  ✅ run-app@${PROJECT_ID}.iam.gserviceaccount.com"
echo "  ✅ gateway-invoker@${PROJECT_ID}.iam.gserviceaccount.com"
echo "  ✅ scheduler-bot@${PROJECT_ID}.iam.gserviceaccount.com"

echo ""
echo "Next Steps:"
echo "  1. Create WIF pool/provider (if not exists): see docs/OIDC_SETUP.md"
echo "  2. Create secrets in Secret Manager: see docs/SECRET_MANAGER_SETUP.md"
echo "  3. Mount secrets to Cloud Run: gcloud run services update $SERVICE_NAME --update-secrets=..."
echo "  4. Configure API Gateway backend-auth: --backend-auth-service-account=gateway-invoker@..."
echo ""
echo "================================================================================

