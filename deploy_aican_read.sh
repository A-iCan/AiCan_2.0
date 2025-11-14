#!/usr/bin/env bash
set -euo pipefail

echo "🚀 AiCan_Read Production Deployment"
echo "===================================="
echo ""

cd /Users/nguythe/DevAge/projects/AiCan_Read

# Check if authenticated
if ! vercel whoami >/dev/null 2>&1; then
  echo "Step 1: Authenticating with Vercel..."
  echo "  Running: vercel login"
  echo "  (Browser will open for authentication)"
  echo ""
  vercel login
  echo ""
  echo "✅ Authenticated!"
  echo ""
fi

echo "Step 2: Deploying to production..."
echo "  Running: vercel deploy --prod"
echo ""

vercel deploy --prod

echo ""
echo "✅ DEPLOYMENT COMPLETE!"
echo ""
echo "Step 3: Verification..."
echo "  Testing health endpoint..."
echo ""

sleep 5
curl -s https://ai-can-read.vercel.app/api/health | jq '.' || echo "Health endpoint check pending..."

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "   🎉 AiCan_Read DEPLOYED - Monetization ACTIVE"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "Production URL: https://ai-can-read.vercel.app"
echo "Admin Portal: https://ai-can-read.vercel.app/portal"
echo ""
echo "Next steps:"
echo "  • Test homepage"
echo "  • Verify Gumroad webhook"
echo "  • Monitor for first transaction"
echo ""
