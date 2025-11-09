#!/bin/bash
# Verify Vercel Local Setup
# SOP v25.1 - Team Bus #525

set -euo pipefail

ENV_FILE="${HOME}/DevAge/.env"

echo "🔍 Vercel Local Verification"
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

echo "✅ Environment variables loaded"
echo ""

# Verify token
echo "1. Verifying Vercel token..."
if npx vercel whoami --token "$VERCEL_TOKEN" > /dev/null 2>&1; then
    echo "   ✅ Token is valid"
    npx vercel whoami --token "$VERCEL_TOKEN"
else
    echo "   ❌ Token verification failed"
    exit 1
fi

echo ""

# List projects
echo "2. Listing projects..."
if npx vercel projects ls --token "$VERCEL_TOKEN" > /dev/null 2>&1; then
    echo "   ✅ Can list projects"
    npx vercel projects ls --token "$VERCEL_TOKEN" | head -5
else
    echo "   ❌ Failed to list projects"
    exit 1
fi

echo ""
echo "✅ All local checks passed!"
echo ""
echo "Next steps:"
echo "1. Deploy: cd ~/DevAge/blackjack-multiplayer-ais/binh-xap-sam && npx vercel --prod --force --yes"
echo "2. Set GitHub Secrets: ./scripts/setup-vercel-secrets.sh"
