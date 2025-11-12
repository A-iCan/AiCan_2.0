#!/bin/bash
# Quick Setup Script for Google Cloud Run Deployment
# Run this script to configure your GCP project for AiCan deployment
#
# Prerequisites:
# - gcloud CLI installed and authenticated
# - Project created in GCP Console
# - Billing enabled on project

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== AiCan GCloud Deployment Setup ===${NC}\n"

# Step 1: Get Project ID
echo -e "${YELLOW}Step 1: Project Configuration${NC}"
read -p "Enter your GCP Project ID: " PROJECT_ID

if [ -z "$PROJECT_ID" ]; then
    echo -e "${RED}Error: Project ID is required${NC}"
    exit 1
fi

echo "Setting project to: $PROJECT_ID"
gcloud config set project "$PROJECT_ID"

# Get project number
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
echo "Project Number: $PROJECT_NUMBER"

# Step 2: Enable Required APIs
echo -e "\n${YELLOW}Step 2: Enabling Required APIs${NC}"
echo "This may take 2-3 minutes..."

gcloud services enable cloudbuild.googleapis.com
echo "✓ Cloud Build API enabled"

gcloud services enable run.googleapis.com
echo "✓ Cloud Run API enabled"

gcloud services enable containerregistry.googleapis.com
echo "✓ Container Registry API enabled"

gcloud services enable artifactregistry.googleapis.com
echo "✓ Artifact Registry API enabled"

gcloud services enable secretmanager.googleapis.com
echo "✓ Secret Manager API enabled"

# Step 3: Configure Cloud Build Permissions
echo -e "\n${YELLOW}Step 3: Configuring Cloud Build Service Account Permissions${NC}"

CLOUD_BUILD_SA="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"
echo "Cloud Build Service Account: $CLOUD_BUILD_SA"

echo "Granting Cloud Run Admin role..."
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${CLOUD_BUILD_SA}" \
    --role="roles/run.admin" \
    --quiet

echo "Granting Service Account User role..."
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${CLOUD_BUILD_SA}" \
    --role="roles/iam.serviceAccountUser" \
    --quiet

echo "Granting Storage Admin role..."
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${CLOUD_BUILD_SA}" \
    --role="roles/storage.admin" \
    --quiet

echo -e "${GREEN}✓ Permissions configured${NC}"

# Step 4: Create Secrets (Optional)
echo -e "\n${YELLOW}Step 4: Secret Configuration${NC}"
read -p "Do you want to create secrets now? (y/n): " CREATE_SECRETS

if [ "$CREATE_SECRETS" = "y" ]; then
    echo "Creating secrets in Secret Manager..."

    # OpenAI API Key
    read -sp "Enter OpenAI API Key (or press Enter to skip): " OPENAI_KEY
    echo
    if [ ! -z "$OPENAI_KEY" ]; then
        echo -n "$OPENAI_KEY" | gcloud secrets create openai-api-key \
            --data-file=- \
            --replication-policy="automatic" || echo "Secret already exists, skipping"
        echo "✓ OpenAI API Key stored"
    fi

    # Grant Cloud Run access to secrets
    CLOUD_RUN_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"
    gcloud secrets add-iam-policy-binding openai-api-key \
        --member="serviceAccount:${CLOUD_RUN_SA}" \
        --role="roles/secretmanager.secretAccessor" \
        --quiet 2>/dev/null || true

    echo -e "${GREEN}✓ Secrets configured${NC}"
else
    echo "Skipping secret creation. You can create them later with:"
    echo "  echo -n 'your-key' | gcloud secrets create openai-api-key --data-file=-"
fi

# Step 5: Test Build (Optional)
echo -e "\n${YELLOW}Step 5: Test Deployment${NC}"
read -p "Do you want to trigger a test deployment now? (y/n): " TEST_DEPLOY

if [ "$TEST_DEPLOY" = "y" ]; then
    echo "Triggering Cloud Build..."
    echo "This will take 5-10 minutes for the first build..."

    gcloud builds submit --config cloudbuild.yaml . || {
        echo -e "${RED}Build failed. Check logs above for details.${NC}"
        exit 1
    }

    echo -e "\n${GREEN}✓ Deployment successful!${NC}"

    # Get service URL
    SERVICE_URL=$(gcloud run services describe aican-api \
        --region=us-central1 \
        --format='value(status.url)')

    echo -e "\n${GREEN}=== Deployment Complete ===${NC}"
    echo "Service URL: $SERVICE_URL"
    echo "Health Check: $SERVICE_URL/health"
    echo "API Docs: $SERVICE_URL/docs"

    # Test health endpoint
    echo -e "\nTesting health endpoint..."
    curl -s "$SERVICE_URL/health" | python3 -m json.tool || echo "Health check endpoint not responding yet"

else
    echo "Skipping test deployment. You can deploy later with:"
    echo "  gcloud builds submit --config cloudbuild.yaml ."
fi

# Step 6: Setup Cloud Build Trigger (Optional)
echo -e "\n${YELLOW}Step 6: Cloud Build Trigger Setup${NC}"
read -p "Do you want to create a Cloud Build trigger for automatic deployments? (y/n): " CREATE_TRIGGER

if [ "$CREATE_TRIGGER" = "y" ]; then
    echo -e "\n${YELLOW}You need to connect your GitHub repository first.${NC}"
    echo "1. Go to: https://console.cloud.google.com/cloud-build/triggers"
    echo "2. Click 'Connect Repository'"
    echo "3. Select GitHub and authorize"
    echo "4. Select repository: A-iCan/AiCan_2.0"
    echo "5. Create trigger with these settings:"
    echo "   - Name: aican-production-deploy"
    echo "   - Event: Push to branch"
    echo "   - Branch: ^main\$"
    echo "   - Configuration: Cloud Build configuration file"
    echo "   - Location: /cloudbuild.yaml"
    echo ""
    read -p "Press Enter when you've completed the trigger setup..."
fi

# Summary
echo -e "\n${GREEN}=== Setup Complete ===${NC}"
echo ""
echo "Your GCP project is configured for AiCan deployment!"
echo ""
echo "Next steps:"
echo "1. Configure additional secrets if needed"
echo "2. Set up monitoring alerts"
echo "3. Configure custom domain (optional)"
echo "4. Set up Cloud Build trigger for CI/CD"
echo ""
echo "Useful commands:"
echo "  gcloud builds submit --config cloudbuild.yaml .    # Manual deployment"
echo "  gcloud run services list                           # List services"
echo "  gcloud run services logs read aican-api            # View logs"
echo ""
echo "Documentation: GCLOUD_DEPLOYMENT.md"
echo ""
