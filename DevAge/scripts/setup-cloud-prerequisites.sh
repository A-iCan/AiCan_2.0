#!/bin/bash
# H6: Cloud Environment Setup Script
# Guides user through complete GCP setup for render service deployment

set -e

echo "🚀 H6: Cloud Environment Setup for AiCan Render Service"
echo "========================================================"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running with arguments
PROJECT_ID="${1:-}"
REGION="${2:-us-central1}"

# Function to check command exists
command_exists() {
  command -v "$1" >/dev/null 2>&1
}

# Function to prompt for input
prompt() {
  local var_name=$1
  local prompt_text=$2
  local default=$3
  
  if [ -n "$default" ]; then
    read -p "$prompt_text [$default]: " value
    value="${value:-$default}"
  else
    read -p "$prompt_text: " value
  fi
  
  eval "$var_name='$value'"
}

echo "📋 Step 1: Check gcloud CLI"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━"

if command_exists gcloud; then
  echo -e "${GREEN}✅ gcloud CLI installed${NC}"
  GCLOUD_VERSION=$(gcloud version --format="value(core)" 2>/dev/null || echo "unknown")
  echo "   Version: $GCLOUD_VERSION"
else
  echo -e "${RED}❌ gcloud CLI not installed${NC}"
  echo ""
  echo "Install gcloud:"
  echo "  macOS:  curl https://sdk.cloud.google.com | bash"
  echo "  Linux:  curl https://sdk.cloud.google.com | bash"
  echo "  Or visit: https://cloud.google.com/sdk/docs/install"
  echo ""
  read -p "Press Enter after installing gcloud..."
  
  if ! command_exists gcloud; then
    echo -e "${RED}❌ gcloud still not found. Exiting.${NC}"
    exit 1
  fi
fi

echo ""
echo "📋 Step 2: Authenticate with Google Cloud"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null | head -1)

if [ -n "$ACTIVE_ACCOUNT" ]; then
  echo -e "${GREEN}✅ Already authenticated as: $ACTIVE_ACCOUNT${NC}"
  read -p "Use this account? (Y/n): " USE_ACCOUNT
  
  if [[ ! "$USE_ACCOUNT" =~ ^[Yy]?$ ]]; then
    gcloud auth login
  fi
else
  echo -e "${YELLOW}⚠️  Not authenticated${NC}"
  echo "Running: gcloud auth login"
  gcloud auth login
fi

echo ""
echo "📋 Step 3: Set GCP Project"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━"

CURRENT_PROJECT=$(gcloud config get project 2>/dev/null || echo "")

if [ -z "$PROJECT_ID" ]; then
  if [ -n "$CURRENT_PROJECT" ]; then
    prompt PROJECT_ID "Enter GCP project ID" "$CURRENT_PROJECT"
  else
    echo "Available projects:"
    gcloud projects list --format="table(projectId,name)" 2>/dev/null | head -10
    echo ""
    prompt PROJECT_ID "Enter GCP project ID (or create new at console.cloud.google.com)"
  fi
fi

echo "Setting project: $PROJECT_ID"
gcloud config set project "$PROJECT_ID"

echo ""
echo "📋 Step 4: Enable Required APIs"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

REQUIRED_APIS=(
  "run.googleapis.com"
  "secretmanager.googleapis.com"
)

for api in "${REQUIRED_APIS[@]}"; do
  if gcloud services list --enabled 2>/dev/null | grep -q "$api"; then
    echo -e "   ${GREEN}✅ $api${NC}"
  else
    echo -e "   ${YELLOW}⚠️  Enabling $api...${NC}"
    gcloud services enable "$api" --project="$PROJECT_ID"
    echo -e "   ${GREEN}✅ $api enabled${NC}"
  fi
done

echo ""
echo "📋 Step 5: Check Billing"
echo "━━━━━━━━━━━━━━━━━━━━━━━━"

if gcloud beta billing projects describe "$PROJECT_ID" >/dev/null 2>&1; then
  BILLING_ACCOUNT=$(gcloud beta billing projects describe "$PROJECT_ID" --format="value(billingAccountName)" 2>/dev/null)
  if [ -n "$BILLING_ACCOUNT" ]; then
    echo -e "${GREEN}✅ Billing enabled${NC}"
    echo "   Account: $BILLING_ACCOUNT"
  else
    echo -e "${RED}❌ Billing not enabled${NC}"
    echo ""
    echo "Enable billing:"
    echo "  1. Visit: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT_ID"
    echo "  2. Link a billing account"
    echo ""
    read -p "Press Enter after enabling billing..."
  fi
else
  echo -e "${YELLOW}⚠️  Cannot verify billing (requires beta component)${NC}"
  echo "   Verify manually: https://console.cloud.google.com/billing"
fi

echo ""
echo "📋 Step 6: YouTube OAuth Credentials (Optional)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "YouTube upload requires OAuth 2.0 credentials."
echo ""
read -p "Configure YouTube upload? (y/N): " SETUP_YOUTUBE

if [[ "$SETUP_YOUTUBE" =~ ^[Yy]$ ]]; then
  echo ""
  echo "🔑 YouTube OAuth Setup:"
  echo "  1. Visit: https://console.cloud.google.com/apis/credentials?project=$PROJECT_ID"
  echo "  2. Create OAuth 2.0 Client ID (Desktop app)"
  echo "  3. Enable YouTube Data API v3"
  echo "  4. Get authorization code from:"
  echo "     https://accounts.google.com/o/oauth2/v2/auth?..."
  echo ""
  echo "Full instructions: /Users/nguythe/DevAge/YOUTUBE_MONETIZATION_DEPLOY.md"
  echo ""
  
  prompt YT_CLIENT_ID "YouTube Client ID"
  prompt YT_CLIENT_SECRET "YouTube Client Secret"
  prompt YT_REFRESH_TOKEN "YouTube Refresh Token"
  
  # Create secrets
  echo ""
  echo "Creating Cloud secrets..."
  
  gcloud secrets create youtube-client-id --data-file=- <<< "$YT_CLIENT_ID" 2>/dev/null || \
    gcloud secrets versions add youtube-client-id --data-file=- <<< "$YT_CLIENT_ID"
  echo -e "${GREEN}✅ youtube-client-id${NC}"
  
  gcloud secrets create youtube-client-secret --data-file=- <<< "$YT_CLIENT_SECRET" 2>/dev/null || \
    gcloud secrets versions add youtube-client-secret --data-file=- <<< "$YT_CLIENT_SECRET"
  echo -e "${GREEN}✅ youtube-client-secret${NC}"
  
  gcloud secrets create youtube-refresh-token --data-file=- <<< "$YT_REFRESH_TOKEN" 2>/dev/null || \
    gcloud secrets versions add youtube-refresh-token --data-file=- <<< "$YT_REFRESH_TOKEN"
  echo -e "${GREEN}✅ youtube-refresh-token${NC}"
  
  YOUTUBE_CONFIGURED=true
else
  echo -e "${YELLOW}⚠️  Skipping YouTube setup (can deploy with YT_OFF=true)${NC}"
  YOUTUBE_CONFIGURED=false
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ SETUP COMPLETE!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Summary:"
echo "  Project: $PROJECT_ID"
echo "  Region: $REGION"
echo "  YouTube: $( [ "$YOUTUBE_CONFIGURED" = true ] && echo "Configured ✅" || echo "Skipped ⚠️" )"
echo ""
echo "📝 Next steps:"
echo ""
echo "  1. Deploy render service:"
echo "     cd /Users/nguythe/DevAge/render-service"
echo "     ./deploy.sh $PROJECT_ID $REGION"
echo ""
echo "  2. Configure Vercel:"
echo "     cd /Users/nguythe/DevAge/projects/AiCan_Read"
echo "     vercel env add RENDER_SERVICE_URL"
echo "     # Paste: https://aican-render-XXXXX.run.app/render"
echo ""
echo "  3. Run smoke test:"
echo "     npx tsx scripts/smoke-test-pipeline.ts"
echo ""
echo "🎯 Ready to deploy!"
echo ""

# Save config for later use
cat > /tmp/cloud_config.sh <<EOF
#!/bin/bash
export GCP_PROJECT_ID="$PROJECT_ID"
export GCP_REGION="$REGION"
export YOUTUBE_CONFIGURED="$YOUTUBE_CONFIGURED"
EOF

echo "Config saved to: /tmp/cloud_config.sh"

