#!/bin/bash
# Sync Gumroad Products and Configure Webhooks
# Uses existing Gumroad account + API

set -e

echo "💰 Gumroad Integration - Product Sync & Webhook Setup"
echo "========================================================"
echo ""

# Check for Gumroad token
if [ -z "$GUMROAD_API_TOKEN" ]; then
  if [ -f "$HOME/.gumroad_token" ]; then
    export GUMROAD_API_TOKEN=$(cat "$HOME/.gumroad_token")
    echo "✅ Loaded Gumroad token from ~/.gumroad_token"
  else
    echo "⚠️ GUMROAD_API_TOKEN not found"
    echo ""
    echo "Set it with:"
    echo "  export GUMROAD_API_TOKEN=your_token"
    echo "  OR"
    echo "  echo 'your_token' > ~/.gumroad_token"
    echo ""
    read -p "Enter Gumroad API token now: " TOKEN
    export GUMROAD_API_TOKEN="$TOKEN"
  fi
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1: List Existing Products"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

PRODUCTS=$(curl -s "https://api.gumroad.com/v2/products" \
  -d "access_token=$GUMROAD_API_TOKEN")

echo "$PRODUCTS" | jq -r '.products[] | "• \(.name) - $\(.price_cents/100) - \(.id)"' 2>/dev/null || echo "No products found or API error"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2: Configure Webhook"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

read -p "Enter webhook URL (e.g., https://your-app.vercel.app/api/gumroad-webhook): " WEBHOOK_URL

if [ -n "$WEBHOOK_URL" ]; then
  echo "Setting webhook URL: $WEBHOOK_URL"
  
  # Note: Gumroad webhook setup is via dashboard
  # https://app.gumroad.com/settings/advanced
  
  echo ""
  echo "⚠️ Manual Step Required:"
  echo "   1. Visit: https://app.gumroad.com/settings/advanced"
  echo "   2. Set 'Ping URL': $WEBHOOK_URL"
  echo "   3. Save settings"
  echo ""
else
  echo "⏭️ Skipped webhook configuration"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3: Test API Connection"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

USER_INFO=$(curl -s "https://api.gumroad.com/v2/user" \
  -d "access_token=$GUMROAD_API_TOKEN")

if echo "$USER_INFO" | jq -e '.success' &>/dev/null; then
  echo "✅ API connection successful"
  echo "$USER_INFO" | jq -r '"   User: \(.user.name)\n   Email: \(.user.email)"'
else
  echo "❌ API connection failed"
  echo "$USER_INFO" | jq .
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4: Recent Sales Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

SALES=$(curl -s "https://api.gumroad.com/v2/sales" \
  -d "access_token=$GUMROAD_API_TOKEN")

SALE_COUNT=$(echo "$SALES" | jq -r '.sales | length' 2>/dev/null || echo "0")

echo "Total sales: $SALE_COUNT"
if [ "$SALE_COUNT" -gt "0" ]; then
  echo ""
  echo "Recent sales:"
  echo "$SALES" | jq -r '.sales[0:3] | .[] | "• \(.created_at) - \(.product_name) - $\(.price) - \(.email)"'
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Gumroad Integration Check Complete"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Configuration:"
echo "  API Token: ${GUMROAD_API_TOKEN:0:10}..."
echo "  Products: Listed above"
echo "  Webhook: $WEBHOOK_URL"
echo ""
echo "Next steps:"
echo "  1. Deploy webhook endpoint:"
echo "     vercel deploy --prod"
echo ""
echo "  2. Configure webhook in Gumroad dashboard"
echo ""
echo "  3. Test with a free purchase or use Gumroad test mode"
echo ""
echo "💰 Ready for first sale!"

