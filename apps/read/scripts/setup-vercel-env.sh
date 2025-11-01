#!/bin/bash
# H11: Vercel Environment Variables Setup
# CG Directive: cg-unblock-youtube-20251029-01

set -e

echo "⚙️ H11: Vercel Environment Variables Setup"
echo "=========================================="
echo ""

cd "$(dirname "$0")/.."

# Check if vercel CLI is installed
if ! command -v vercel &> /dev/null; then
  echo "❌ Vercel CLI not installed"
  echo ""
  echo "Install:"
  echo "  npm i -g vercel"
  echo ""
  exit 1
fi

echo "✅ Vercel CLI found"
echo ""

# Check if logged in
if ! vercel whoami &> /dev/null; then
  echo "🔐 Not logged in to Vercel. Running login..."
  vercel login
fi

VERCEL_USER=$(vercel whoami 2>/dev/null || echo "unknown")
echo "✅ Logged in as: $VERCEL_USER"
echo ""

# Required environment variables
echo "📋 Required Environment Variables:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

REQUIRED_VARS=(
  "RENDER_SERVICE_URL"
  "YT_CLIENT_ID"
  "YT_CLIENT_SECRET"
  "YT_REFRESH_TOKEN"
  "EXTRACTOR_ENDPOINT"
)

echo "This script will help you configure:"
for var in "${REQUIRED_VARS[@]}"; do
  echo "  • $var"
done
echo ""

read -p "Continue? (y/N): " CONTINUE
if [[ ! "$CONTINUE" =~ ^[Yy]$ ]]; then
  echo "Cancelled."
  exit 0
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 1. RENDER_SERVICE_URL
echo "1️⃣ RENDER_SERVICE_URL"
echo "   Purpose: Cloud Run render service endpoint"
echo "   Format: https://aican-render-XXXXX.run.app/render"
echo ""
read -p "   Enter RENDER_SERVICE_URL: " RENDER_URL

if [ -n "$RENDER_URL" ]; then
  echo "$RENDER_URL" | vercel env add RENDER_SERVICE_URL production
  echo "$RENDER_URL" | vercel env add RENDER_SERVICE_URL preview
  echo "   ✅ RENDER_SERVICE_URL set"
else
  echo "   ⏭️ Skipped"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 2. YouTube OAuth
echo "2️⃣ YouTube OAuth Credentials"
echo "   Get these from: https://console.cloud.google.com/apis/credentials"
echo "   See: /Users/nguythe/DevAge/YOUTUBE_MONETIZATION_DEPLOY.md for setup"
echo ""

read -p "   Enter YT_CLIENT_ID: " YT_CLIENT_ID
if [ -n "$YT_CLIENT_ID" ]; then
  echo "$YT_CLIENT_ID" | vercel env add YT_CLIENT_ID production
  echo "$YT_CLIENT_ID" | vercel env add YT_CLIENT_ID preview
  echo "   ✅ YT_CLIENT_ID set"
fi

echo ""
read -p "   Enter YT_CLIENT_SECRET: " YT_CLIENT_SECRET
if [ -n "$YT_CLIENT_SECRET" ]; then
  echo "$YT_CLIENT_SECRET" | vercel env add YT_CLIENT_SECRET production
  echo "$YT_CLIENT_SECRET" | vercel env add YT_CLIENT_SECRET preview
  echo "   ✅ YT_CLIENT_SECRET set"
fi

echo ""
read -p "   Enter YT_REFRESH_TOKEN: " YT_REFRESH_TOKEN
if [ -n "$YT_REFRESH_TOKEN" ]; then
  echo "$YT_REFRESH_TOKEN" | vercel env add YT_REFRESH_TOKEN production
  echo "$YT_REFRESH_TOKEN" | vercel env add YT_REFRESH_TOKEN preview
  echo "   ✅ YT_REFRESH_TOKEN set"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 3. EXTRACTOR_ENDPOINT (optional)
echo "3️⃣ EXTRACTOR_ENDPOINT (Optional)"
echo "   Purpose: Service that extracts Gemini Storybook assets"
echo "   Can be left empty if render service handles extraction"
echo ""

read -p "   Enter EXTRACTOR_ENDPOINT (or press Enter to skip): " EXTRACTOR
if [ -n "$EXTRACTOR" ]; then
  echo "$EXTRACTOR" | vercel env add EXTRACTOR_ENDPOINT production
  echo "$EXTRACTOR" | vercel env add EXTRACTOR_ENDPOINT preview
  echo "   ✅ EXTRACTOR_ENDPOINT set"
else
  echo "   ⏭️ Skipped (optional)"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "✅ Environment variables configured!"
echo ""
echo "📝 Next steps:"
echo "  1. Verify configuration:"
echo "     vercel env ls"
echo ""
echo "  2. Deploy to production:"
echo "     vercel deploy --prod"
echo ""
echo "  3. Test the pipeline:"
echo "     npx tsx scripts/smoke-test-pipeline.ts"
echo ""

# Save config summary
cat > /tmp/vercel_env_summary.json <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "configured": {
    "RENDER_SERVICE_URL": $([ -n "$RENDER_URL" ] && echo "true" || echo "false"),
    "YT_CLIENT_ID": $([ -n "$YT_CLIENT_ID" ] && echo "true" || echo "false"),
    "YT_CLIENT_SECRET": $([ -n "$YT_CLIENT_SECRET" ] && echo "true" || echo "false"),
    "YT_REFRESH_TOKEN": $([ -n "$YT_REFRESH_TOKEN" ] && echo "true" || echo "false"),
    "EXTRACTOR_ENDPOINT": $([ -n "$EXTRACTOR" ] && echo "true" || echo "false")
  },
  "ready_to_deploy": $([ -n "$RENDER_URL" ] && [ -n "$YT_CLIENT_ID" ] && echo "true" || echo "false")
}
EOF

echo "📄 Config summary saved to: /tmp/vercel_env_summary.json"
cat /tmp/vercel_env_summary.json | jq .

