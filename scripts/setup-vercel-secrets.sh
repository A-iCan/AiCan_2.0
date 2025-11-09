#!/bin/bash
# Setup Vercel GitHub Secrets
# SOP v25.1 - Team Bus #525

set -euo pipefail

REPO="A-iCan/AiCan_2.0"
ENV_FILE="${HOME}/DevAge/.env"

echo "🔐 Vercel GitHub Secrets Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check if .env exists
if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: $ENV_FILE not found"
    echo "   Create it from .env.template first"
    exit 1
fi

# Load .env
set -a
source "$ENV_FILE"
set +a

# Verify required vars are set
if [ -z "${VERCEL_TOKEN:-}" ] || [ -z "${VERCEL_ORG_ID:-}" ] || [ -z "${VERCEL_PROJECT_ID:-}" ]; then
    echo "❌ Error: Missing required variables in .env"
    echo "   Required: VERCEL_TOKEN, VERCEL_ORG_ID, VERCEL_PROJECT_ID"
    exit 1
fi

echo "✅ Loaded environment variables from $ENV_FILE"
echo ""

# Set GitHub Secrets
echo "Setting GitHub Secrets for $REPO..."
echo ""

gh secret set VERCEL_TOKEN -R "$REPO" -b"$VERCEL_TOKEN" && echo "✅ VERCEL_TOKEN set"
gh secret set VERCEL_ORG_ID -R "$REPO" -b"$VERCEL_ORG_ID" && echo "✅ VERCEL_ORG_ID set"
gh secret set VERCEL_PROJECT_ID -R "$REPO" -b"$VERCEL_PROJECT_ID" && echo "✅ VERCEL_PROJECT_ID set"

echo ""
echo "✅ All secrets set successfully!"
echo ""
echo "Next steps:"
echo "1. Test deployment: gh workflow run bsx-vercel-deploy.yml -R $REPO"
echo "2. Verify: gh workflow run verify-vercel-deployment.yml -R $REPO"
