#!/bin/bash
# Deploy Jules Bot to Google Cloud Run
# GCloud-Native CI/CD - No GitHub Actions Required

set -e  # Exit on error

# Configuration
PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
REGION="us-central1"
SERVICE_NAME="jules-bot"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying Jules Bot to Google Cloud Run${NC}"
echo "Project: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Service: ${SERVICE_NAME}"
echo ""

# Step 1: Verify prerequisites
echo -e "${YELLOW}[1/6] Verifying prerequisites...${NC}"

if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}❌ gcloud CLI not found. Please install: https://cloud.google.com/sdk/install${NC}"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ docker not found. Please install Docker${NC}"
    exit 1
fi

# Check gcloud authentication
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    echo -e "${RED}❌ Not authenticated with gcloud. Run: gcloud auth login${NC}"
    exit 1
fi

# Set project
gcloud config set project ${PROJECT_ID}
echo -e "${GREEN}✅ Prerequisites verified${NC}"
echo ""

# Step 2: Create webhook secret if not exists
echo -e "${YELLOW}[2/6] Checking webhook secret...${NC}"
if ! gcloud secrets describe github-webhook-secret --project=${PROJECT_ID} &> /dev/null; then
    echo "Creating webhook secret..."
    # Generate random secret
    WEBHOOK_SECRET=$(openssl rand -hex 32)
    echo -n "${WEBHOOK_SECRET}" | gcloud secrets create github-webhook-secret \
        --data-file=- \
        --project=${PROJECT_ID}
    echo -e "${GREEN}✅ Webhook secret created${NC}"
    echo -e "${YELLOW}⚠️  Save this secret for GitHub webhook configuration:${NC}"
    echo "${WEBHOOK_SECRET}"
else
    echo -e "${GREEN}✅ Webhook secret already exists${NC}"
fi
echo ""

# Step 3: Build Docker image
echo -e "${YELLOW}[3/6] Building Docker image...${NC}"
cd "$(dirname "$0")/.."  # Navigate to project root

docker build \
    --file jules-bot/Dockerfile \
    --tag ${IMAGE_NAME}:latest \
    --tag ${IMAGE_NAME}:$(date +%Y%m%d-%H%M%S) \
    --platform linux/amd64 \
    .

echo -e "${GREEN}✅ Docker image built${NC}"
echo ""

# Step 4: Push to Container Registry
echo -e "${YELLOW}[4/6] Pushing to Container Registry...${NC}"

# Configure Docker for GCR
gcloud auth configure-docker --quiet

docker push ${IMAGE_NAME}:latest

echo -e "${GREEN}✅ Image pushed to GCR${NC}"
echo ""

# Step 5: Deploy to Cloud Run
echo -e "${YELLOW}[5/6] Deploying to Cloud Run...${NC}"

gcloud run deploy ${SERVICE_NAME} \
    --image=${IMAGE_NAME}:latest \
    --region=${REGION} \
    --platform=managed \
    --allow-unauthenticated \
    --port=8080 \
    --memory=1Gi \
    --cpu=1 \
    --timeout=900 \
    --max-instances=3 \
    --min-instances=1 \
    --set-env-vars="GCP_PROJECT_ID=${PROJECT_ID},AUTO_MERGE_ENABLED=true,AUTO_MERGE_TIMEOUT=900,CI_POLL_INTERVAL=30" \
    --update-secrets=GH_TOKEN=GH_TOKEN:latest,anthropic-api-key=anthropic-api-key:latest,WEBHOOK_SECRET=github-webhook-secret:latest \
    --quiet

echo -e "${GREEN}✅ Deployed to Cloud Run${NC}"
echo ""

# Step 6: Get service URL
echo -e "${YELLOW}[6/6] Retrieving service information...${NC}"

SERVICE_URL=$(gcloud run services describe ${SERVICE_NAME} \
    --region=${REGION} \
    --format='value(status.url)')

echo -e "${GREEN}✅ Deployment complete!${NC}"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${GREEN}📋 Service Information${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Service URL: ${SERVICE_URL}"
echo "Health Check: ${SERVICE_URL}/health"
echo "Webhook URL: ${SERVICE_URL}/webhook/github"
echo ""
echo -e "${YELLOW}📝 Next Steps:${NC}"
echo "1. Configure GitHub webhook:"
echo "   - URL: ${SERVICE_URL}/webhook/github"
echo "   - Content type: application/json"
echo "   - Events: issues, pull_request, check_suite"
echo "   - Secret: (retrieve from Secret Manager: github-webhook-secret)"
echo ""
echo "2. Test webhook:"
echo "   curl -X POST ${SERVICE_URL}/webhook/github \\"
echo "     -H 'X-GitHub-Event: ping' \\"
echo "     -H 'X-Hub-Signature-256: sha256=<signature>' \\"
echo "     -d '{}'"
echo ""
echo "3. Verify health:"
echo "   curl ${SERVICE_URL}/health"
echo ""
echo "4. Monitor logs:"
echo "   gcloud logs tail --service=${SERVICE_NAME} --region=${REGION}"
echo ""
echo -e "${GREEN}🎉 Jules Bot is ready to automate PR creation and merging!${NC}"
