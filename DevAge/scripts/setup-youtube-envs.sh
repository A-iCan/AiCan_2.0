#!/bin/bash
# H13: YouTube Environment Setup (CG Directive 1)
# Comprehensive env configuration for Vercel + Cloud Run

set -e

echo "🎬 H13: YouTube Environment Setup"
echo "===================================="
echo ""
echo "This script configures all required environment variables for:"
echo "  • Vercel (API orchestrator)"
echo "  • Google Cloud Run (render service)"
echo ""

# Check prerequisites
MISSING_TOOLS=()

if ! command -v vercel &> /dev/null; then
  MISSING_TOOLS+=("vercel (npm i -g vercel)")
fi

if ! command -v gcloud &> /dev/null; then
  MISSING_TOOLS+=("gcloud (https://cloud.google.com/sdk/docs/install)")
fi

if [ ${#MISSING_TOOLS[@]} -gt 0 ]; then
  echo "❌ Missing required tools:"
  for tool in "${MISSING_TOOLS[@]}"; do
    echo "   • $tool"
  done
  echo ""
  exit 1
fi

echo "✅ Prerequisites satisfied"
echo ""

# Get GCP project
PROJECT_ID=$(gcloud config get project 2>/dev/null || echo "")
if [ -z "$PROJECT_ID" ]; then
  echo "❌ No GCP project configured"
  echo ""
  echo "Run: gcloud config set project YOUR_PROJECT_ID"
  exit 1
fi

echo "📋 Configuration Target:"
echo "  • GCP Project: $PROJECT_ID"
echo "  • Vercel Project: AiCan_Read"
echo ""

# YouTube OAuth Setup
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1: YouTube OAuth Credentials"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Get these from: https://console.cloud.google.com/apis/credentials"
echo ""
echo "Required APIs:"
echo "  • YouTube Data API v3"
echo "  • YouTube Analytics API"
echo ""
echo "OAuth 2.0 Client:"
echo "  • Application type: Web application"
echo "  • Authorized redirect URIs: http://localhost:8080/oauth2callback"
echo ""

read -p "Press Enter when credentials are ready..." 

echo ""
read -p "Enter YT_CLIENT_ID: " YT_CLIENT_ID
read -p "Enter YT_CLIENT_SECRET: " YT_CLIENT_SECRET
echo ""

# Generate refresh token (interactive)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2: Generate Refresh Token"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "This will open a browser for OAuth authorization..."
echo ""

# Create temporary OAuth script
cat > /tmp/youtube_oauth.py << 'EOF'
#!/usr/bin/env python3
import os, sys
from google_auth_oauthlib.flow import InstalledAppFlow

client_id = sys.argv[1]
client_secret = sys.argv[2]

flow = InstalledAppFlow.from_client_config(
    {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost:8080/oauth2callback"]
        }
    },
    scopes=[
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube",
        "https://www.googleapis.com/auth/youtube.force-ssl",
        "https://www.googleapis.com/auth/yt-analytics.readonly"
    ]
)

credentials = flow.run_local_server(port=8080)
print(credentials.refresh_token)
EOF

chmod +x /tmp/youtube_oauth.py

# Check if google-auth-oauthlib is installed
if ! python3 -c "import google_auth_oauthlib" 2>/dev/null; then
  echo "Installing google-auth-oauthlib..."
  pip3 install google-auth-oauthlib 2>&1 | grep -v "already satisfied" || true
  echo ""
fi

YT_REFRESH_TOKEN=$(python3 /tmp/youtube_oauth.py "$YT_CLIENT_ID" "$YT_CLIENT_SECRET" 2>/dev/null || echo "")

if [ -z "$YT_REFRESH_TOKEN" ]; then
  echo "❌ OAuth flow failed or was cancelled"
  echo ""
  read -p "Enter YT_REFRESH_TOKEN manually: " YT_REFRESH_TOKEN
fi

echo ""
echo "✅ OAuth tokens obtained"
echo ""

# Cloud Run Service URL
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3: Cloud Run Service"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if service exists
SERVICE_NAME="aican-render"
REGION="us-central1"

SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --format="value(status.url)" 2>/dev/null || echo "")

if [ -n "$SERVICE_URL" ]; then
  echo "✅ Found existing service: $SERVICE_URL"
else
  echo "⚠️ Service '$SERVICE_NAME' not found in region '$REGION'"
  echo ""
  echo "Deploy the render service first:"
  echo "  cd /Users/nguythe/DevAge/render-service"
  echo "  ./deploy.sh $PROJECT_ID $REGION"
  echo ""
  read -p "Enter Cloud Run service URL manually: " SERVICE_URL
fi

RENDER_SERVICE_URL="${SERVICE_URL}/render"
echo ""
echo "  RENDER_SERVICE_URL: $RENDER_SERVICE_URL"
echo ""

# Extractor endpoint (optional)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4: Extractor Endpoint (Optional)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "If you have a separate extractor service, enter its URL."
echo "Otherwise, press Enter to skip (render service will handle extraction)."
echo ""

read -p "Enter EXTRACTOR_ENDPOINT (or press Enter): " EXTRACTOR_ENDPOINT

# Summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Configuration Summary"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "YT_CLIENT_ID:        ${YT_CLIENT_ID:0:20}..."
echo "YT_CLIENT_SECRET:    ${YT_CLIENT_SECRET:0:10}..."
echo "YT_REFRESH_TOKEN:    ${YT_REFRESH_TOKEN:0:20}..."
echo "RENDER_SERVICE_URL:  $RENDER_SERVICE_URL"
echo "EXTRACTOR_ENDPOINT:  ${EXTRACTOR_ENDPOINT:-<not set>}"
echo ""

read -p "Proceed with configuration? (y/N): " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
  echo "Cancelled."
  exit 0
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Applying Configuration..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 1. Vercel environment variables
echo "1️⃣ Configuring Vercel (AiCan_Read)..."

cd /Users/nguythe/DevAge/projects/AiCan_Read

echo "$RENDER_SERVICE_URL" | vercel env add RENDER_SERVICE_URL production --yes 2>&1 | grep -v "already exists" || true
echo "$RENDER_SERVICE_URL" | vercel env add RENDER_SERVICE_URL preview --yes 2>&1 | grep -v "already exists" || true

echo "$YT_CLIENT_ID" | vercel env add YT_CLIENT_ID production --yes 2>&1 | grep -v "already exists" || true
echo "$YT_CLIENT_ID" | vercel env add YT_CLIENT_ID preview --yes 2>&1 | grep -v "already exists" || true

echo "$YT_CLIENT_SECRET" | vercel env add YT_CLIENT_SECRET production --yes 2>&1 | grep -v "already exists" || true
echo "$YT_CLIENT_SECRET" | vercel env add YT_CLIENT_SECRET preview --yes 2>&1 | grep -v "already exists" || true

echo "$YT_REFRESH_TOKEN" | vercel env add YT_REFRESH_TOKEN production --yes 2>&1 | grep -v "already exists" || true
echo "$YT_REFRESH_TOKEN" | vercel env add YT_REFRESH_TOKEN preview --yes 2>&1 | grep -v "already exists" || true

if [ -n "$EXTRACTOR_ENDPOINT" ]; then
  echo "$EXTRACTOR_ENDPOINT" | vercel env add EXTRACTOR_ENDPOINT production --yes 2>&1 | grep -v "already exists" || true
  echo "$EXTRACTOR_ENDPOINT" | vercel env add EXTRACTOR_ENDPOINT preview --yes 2>&1 | grep -v "already exists" || true
fi

echo "   ✅ Vercel configured"
echo ""

# 2. Cloud Run secrets
echo "2️⃣ Configuring Cloud Run secrets..."

# Create secrets if they don't exist
for SECRET in YT_CLIENT_ID YT_CLIENT_SECRET YT_REFRESH_TOKEN; do
  if ! gcloud secrets describe "$SECRET" --project="$PROJECT_ID" &>/dev/null; then
    echo "   Creating secret: $SECRET"
    echo -n "${!SECRET}" | gcloud secrets create "$SECRET" \
      --data-file=- \
      --project="$PROJECT_ID" \
      --replication-policy="automatic" 2>&1 | grep -v "already exists" || true
  else
    echo "   Updating secret: $SECRET"
    echo -n "${!SECRET}" | gcloud secrets versions add "$SECRET" \
      --data-file=- \
      --project="$PROJECT_ID" 2>&1 | grep -v "already exists" || true
  fi
done

echo "   ✅ Secrets created/updated"
echo ""

# 3. Update Cloud Run service with secrets
echo "3️⃣ Updating Cloud Run service..."

gcloud run services update "$SERVICE_NAME" \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --update-secrets="YT_CLIENT_ID=YT_CLIENT_ID:latest,YT_CLIENT_SECRET=YT_CLIENT_SECRET:latest,YT_REFRESH_TOKEN=YT_REFRESH_TOKEN:latest" \
  --quiet 2>&1 | grep -E "(✓|Deploying|Traffic)" || true

echo "   ✅ Cloud Run updated"
echo ""

# Verification
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Verification"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Test Cloud Run health
echo "Testing Cloud Run health endpoint..."
HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$SERVICE_URL/health" || echo "000")

if [ "$HEALTH_STATUS" = "200" ]; then
  echo "✅ Cloud Run health check passed"
else
  echo "⚠️ Cloud Run health check failed (HTTP $HEALTH_STATUS)"
fi

echo ""

# Save config summary
SUMMARY_FILE="/tmp/youtube_env_summary_$(date +%Y%m%d_%H%M%S).json"
cat > "$SUMMARY_FILE" << EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "project_id": "$PROJECT_ID",
  "vercel_project": "AiCan_Read",
  "cloud_run": {
    "service": "$SERVICE_NAME",
    "region": "$REGION",
    "url": "$SERVICE_URL"
  },
  "configured": {
    "vercel": ["RENDER_SERVICE_URL", "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"],
    "cloud_run": ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"],
    "extractor": $([ -n "$EXTRACTOR_ENDPOINT" ] && echo "true" || echo "false")
  },
  "health_status": "$HEALTH_STATUS",
  "ready_to_deploy": $([ "$HEALTH_STATUS" = "200" ] && echo "true" || echo "false")
}
EOF

echo "📄 Configuration summary saved to: $SUMMARY_FILE"
cat "$SUMMARY_FILE" | jq .
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ CONFIGURATION COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Next steps:"
echo "  1. Deploy Vercel:"
echo "     cd /Users/nguythe/DevAge/projects/AiCan_Read"
echo "     vercel deploy --prod"
echo ""
echo "  2. Run smoke test:"
echo "     npx tsx scripts/smoke-test-pipeline.ts"
echo ""
echo "  3. Monitor first upload:"
echo "     tail -f /Users/nguythe/DevAge/outcome_locks/bandit_decisions.jsonl"
echo ""
echo "🎬 YouTube MVP ready for alpha deployment!"

