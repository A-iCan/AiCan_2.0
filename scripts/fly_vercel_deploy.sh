#!/usr/bin/env bash
set -euo pipefail

# Non-interactive Vercel deployment script
# Uses --yes and --prod flags for automation-friendly deployment
# Captures deployment URL for health checks and story posting

APP_DIR="${APP_DIR:-apps/aican-fly}"
DEPLOY_TIMEOUT="${DEPLOY_TIMEOUT:-300}"

echo "🚀 Starting non-interactive Vercel deployment..."
echo "📁 App directory: $APP_DIR"

cd "$APP_DIR" || { echo "❌ Cannot find app directory: $APP_DIR"; exit 1; }

# Check if vercel is installed
if ! command -v vercel >/dev/null 2>&1; then
  echo "❌ Vercel CLI not found. Installing globally..."
  npm install -g vercel || { echo "❌ Failed to install Vercel CLI"; exit 1; }
fi

# Run deployment with timeout
echo "⏱️  Deploying with ${DEPLOY_TIMEOUT}s timeout..."
DEPLOY_OUTPUT=$(timeout "$DEPLOY_TIMEOUT" npx vercel --prod --yes 2>&1) || {
  echo "❌ Deployment failed or timed out"
  echo "Output: $DEPLOY_OUTPUT"
  exit 1
}

# Extract deployment URL
DEPLOY_URL=$(echo "$DEPLOY_OUTPUT" | grep -Eo 'https?://[a-zA-Z0-9.-]+\.vercel\.app' | tail -1 || true)

if [ -z "$DEPLOY_URL" ]; then
  echo "⚠️  Could not extract deployment URL from output:"
  echo "$DEPLOY_OUTPUT"
  exit 1
fi

# Save deployment URL for other scripts
echo "$DEPLOY_URL" > .last_deploy_url.txt
echo "📝 Saved deployment URL to .last_deploy_url.txt"

# Health check the deployed URL
echo "🏥 Testing deployed endpoint..."
if curl -sf "$DEPLOY_URL/api/health" >/dev/null 2>&1; then
  echo "✅ Health check passed"
else
  echo "⚠️  Health check failed (but deployment succeeded)"
fi

echo "🎉 Deployment successful!"
echo "🌐 URL: $DEPLOY_URL"
echo "DEPLOY_URL=$DEPLOY_URL"

# Export for other scripts to use
export LAST_DEPLOY_URL="$DEPLOY_URL"
