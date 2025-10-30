#!/bin/bash
# Execute Monetization Workflow - CU2 Autonomous Support
# Revenue Optimizer Directive: LAUNCH_EXTENSION

set -e

echo "💰 AiCan Monetization Workflow Execution"
echo "========================================="
echo ""
echo "Revenue Optimizer Recommendation: LAUNCH_EXTENSION"
echo "Current Revenue: \$0/\$400 (0%)"
echo ""

# Check extension ZIP
ZIP_FILE="/Users/nguythe/DevAge/aican-auto-extract-v1.0-GUMROAD.zip"
if [ -f "$ZIP_FILE" ]; then
    echo "✅ Extension ZIP ready: $ZIP_FILE"
    ls -lh "$ZIP_FILE"
else
    echo "❌ Extension ZIP not found: $ZIP_FILE"
    exit 1
fi

echo ""
echo "🚀 MONETIZATION TRACK 1: Extension Upload to Gumroad"
echo "====================================================="
echo ""
echo "Option A: Manual Upload (Recommended)"
echo "  1. Go to: https://gumroad.com/products/new"
echo "  2. Upload: $ZIP_FILE"
echo "  3. Set price: \$29"
echo "  4. Set name: AiCan Auto-Extract v1.0"
echo "  5. Publish product"
echo ""

# Check for Gumroad token
GUMROAD_TOKEN="$HOME/.gumroad_token"
if [ -f "$GUMROAD_TOKEN" ]; then
    echo "Option B: API Upload (Available)"
    echo "  Run: ./gumroad-
    upload.sh"
    echo ""
fi

echo "🎬 MONETIZATION TRACK 2: YouTube Content Generation"
echo "===================================================="
echo ""

# Check render service
RENDER_SERVICE_URL="https://aican-render-b2kgttvo6q-uc.a.run.app"
echo "Testing render-service health..."
HEALTH=$(curl -s "$RENDER_SERVICE_URL/health" 2>&1 || echo "ERROR")

if [[ "$HEALTH" == *"ok"* ]]; then
    echo "✅ Render service healthy: $HEALTH"
    echo ""
    echo "To test content generation:"
    echo "  Run: ./submit-youtube-content.sh"
    echo ""
    echo "⚠️  Note: YouTube upload requires OAuth credentials"
    echo "  Status: Check Cloud Run secrets for YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN"
else
    echo "❌ Render service unhealthy: $HEALTH"
fi

echo ""
echo "📊 REVENUE PROJECTIONS"
echo "======================"
echo ""
echo "Extension Sales (Track B):"
echo "  Price: \$29 per license"
echo "  Target: 14 sales = \$406 (surpasses \$400 goal)"
echo ""
echo "YouTube Monetization (Track Y):"
echo "  Status: Infrastructure ready"
echo "  Blocker: OAuth credentials needed"
echo ""

echo "✅ Workflow Ready for Execution"
echo ""

