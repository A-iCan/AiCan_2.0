#!/bin/bash
# Deploy Gumroad Webhook to Vercel Production
# Fixes blocker: Code exists locally but not deployed

set -e

echo "🚀 Deploy Gumroad Webhook to Vercel"
echo "===================================="
echo ""

# Check if we're in the right directory
if [ ! -f "app/api/gumroad-webhook/route.ts" ]; then
  echo "❌ Error: Not in projects/AiCan_Read directory"
  echo "   Run from: cd /Users/nguythe/DevAge/projects/AiCan_Read"
  exit 1
fi

echo "✅ Webhook code found: app/api/gumroad-webhook/route.ts"
echo ""

# Check if Vercel CLI is installed
if ! command -v vercel &> /dev/null; then
  echo "⚠️  Vercel CLI not found globally"
  echo "   Using npx vercel instead"
  VERCEL_CMD="npx vercel"
else
  VERCEL_CMD="vercel"
fi

echo "📦 Using: $VERCEL_CMD"
echo ""

# Show what will be deployed
echo "📋 What will be deployed:"
echo "  - Gumroad webhook handler (/api/gumroad-webhook)"
echo "  - Customer token generation"
echo "  - Welcome email automation"
echo "  - Revenue event logging"
echo ""

read -p "🚀 Deploy to Vercel production? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
  echo "❌ Aborted"
  exit 0
fi

echo ""
echo "🚀 Deploying to Vercel..."
echo ""

# Deploy to production
$VERCEL_CMD deploy --prod --yes || {
  echo ""
  echo "❌ Deployment failed"
  echo ""
  echo "Troubleshooting:"
  echo "1. Check Vercel authentication: vercel login"
  echo "2. Check project link: vercel link"
  echo "3. Check build errors: vercel build"
  exit 1
}

echo ""
echo "✅ Deployment complete!"
echo ""

# Get deployment URL
DEPLOY_URL=$(vercel ls 2>/dev/null | grep production | head -1 | awk '{print $2}' || echo "https://ai-can-read.vercel.app")

echo "🌐 Testing webhook endpoint..."
echo "   URL: $DEPLOY_URL/api/gumroad-webhook"
echo ""

# Test the endpoint
WEBHOOK_RESPONSE=$(curl -s "$DEPLOY_URL/api/gumroad-webhook" || echo "ERROR")

if [[ "$WEBHOOK_RESPONSE" == *"ready"* ]] || [[ "$WEBHOOK_RESPONSE" == *"status"* ]]; then
  echo "✅ Webhook deployed and responding!"
  echo ""
else
  echo "⚠️  Webhook deployed but test failed"
  echo "   Response: $WEBHOOK_RESPONSE"
  echo ""
  echo "   Check deployment status: vercel ls"
  echo ""
fi

echo "📝 Next steps:"
echo ""
echo "1. Configure Gumroad webhook URL:"
echo "   $DEPLOY_URL/api/gumroad-webhook"
echo ""
echo "2. Set webhook secret in Vercel environment variables:"
echo "   GUMROAD_WEBHOOK_SECRET=your-secret-here"
echo ""
echo "3. Test webhook manually:"
echo "   curl $DEPLOY_URL/api/gumroad-webhook"
echo ""
echo "🎉 Done!"

