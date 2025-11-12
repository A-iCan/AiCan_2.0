#!/bin/bash
# Create and configure secrets in Google Secret Manager
# Run this after running setup-gcloud-deployment.sh

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== AiCan Secret Manager Setup ===${NC}\n"

# Get project info
PROJECT_ID=$(gcloud config get-value project)
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
CLOUD_RUN_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

echo "Project ID: $PROJECT_ID"
echo "Cloud Run Service Account: $CLOUD_RUN_SA"
echo ""

# Function to create secret
create_secret() {
    local secret_name=$1
    local secret_description=$2

    read -sp "Enter value for $secret_name ($secret_description): " secret_value
    echo

    if [ -z "$secret_value" ]; then
        echo -e "${YELLOW}Skipping $secret_name${NC}"
        return
    fi

    # Create or update secret
    echo -n "$secret_value" | gcloud secrets create "$secret_name" \
        --data-file=- \
        --replication-policy="automatic" 2>/dev/null || {
        echo -e "${YELLOW}Secret $secret_name already exists, updating...${NC}"
        echo -n "$secret_value" | gcloud secrets versions add "$secret_name" --data-file=-
    }

    # Grant Cloud Run access
    gcloud secrets add-iam-policy-binding "$secret_name" \
        --member="serviceAccount:${CLOUD_RUN_SA}" \
        --role="roles/secretmanager.secretAccessor" \
        --quiet 2>/dev/null || true

    echo -e "${GREEN}✓ Secret $secret_name created/updated${NC}"
}

# Create secrets
echo -e "${YELLOW}Creating secrets...${NC}\n"

create_secret "openai-api-key" "OpenAI API key (sk-...)"
create_secret "database-url" "Database connection URL (postgresql://...)"
create_secret "redis-url" "Redis connection URL (redis://...)"

# Optional secrets
echo -e "\n${YELLOW}Optional secrets:${NC}"
read -p "Create API key for authentication? (y/n): " CREATE_API_KEY

if [ "$CREATE_API_KEY" = "y" ]; then
    # Generate random API key
    API_KEY=$(openssl rand -hex 32)
    echo -n "$API_KEY" | gcloud secrets create "api-key" \
        --data-file=- \
        --replication-policy="automatic" 2>/dev/null || {
        echo -n "$API_KEY" | gcloud secrets versions add "api-key" --data-file=-
    }

    gcloud secrets add-iam-policy-binding "api-key" \
        --member="serviceAccount:${CLOUD_RUN_SA}" \
        --role="roles/secretmanager.secretAccessor" \
        --quiet 2>/dev/null || true

    echo -e "${GREEN}✓ API key created: $API_KEY${NC}"
    echo -e "${YELLOW}Save this key securely - you won't see it again!${NC}"
fi

# Update Cloud Run service
echo -e "\n${YELLOW}Updating Cloud Run service with secrets...${NC}"

gcloud run services update aican-api \
    --region=us-central1 \
    --update-secrets="OPENAI_API_KEY=openai-api-key:latest" \
    --quiet 2>/dev/null && echo "✓ OPENAI_API_KEY configured" || echo "Service not deployed yet, skip"

gcloud run services update aican-api \
    --region=us-central1 \
    --update-secrets="DATABASE_URL=database-url:latest" \
    --quiet 2>/dev/null && echo "✓ DATABASE_URL configured" || true

gcloud run services update aican-api \
    --region=us-central1 \
    --update-secrets="REDIS_URL=redis-url:latest" \
    --quiet 2>/dev/null && echo "✓ REDIS_URL configured" || true

echo -e "\n${GREEN}=== Secret Configuration Complete ===${NC}"
echo ""
echo "Created secrets:"
gcloud secrets list --format="table(name,createTime)"
echo ""
echo "To view a secret:"
echo "  gcloud secrets versions access latest --secret=SECRET_NAME"
echo ""
echo "To update Cloud Run with all secrets:"
echo "  gcloud run services update aican-api \\"
echo "    --region=us-central1 \\"
echo "    --update-secrets=\"OPENAI_API_KEY=openai-api-key:latest,DATABASE_URL=database-url:latest,REDIS_URL=redis-url:latest\""
echo ""
