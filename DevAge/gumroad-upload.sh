#!/bin/bash
# Gumroad Upload Script for AiCan Auto-Extract Extension
# Fastest path to monetization!

set -e

ZIP_FILE="/Users/nguythe/DevAge/aican-auto-extract-v1.0-GUMROAD.zip"
GUMROAD_TOKEN="$HOME/.gumroad_token"

echo "🚀 Gumroad Product Upload for AiCan Auto-Extract"
echo "=================================================="
echo ""

# Check if ZIP exists
if [ ! -f "$ZIP_FILE" ]; then
    echo "❌ Error: ZIP file not found: $ZIP_FILE"
    exit 1
fi

echo "✅ ZIP file found: $ZIP_FILE"
echo ""

# Check if Gumroad token exists
if [ ! -f "$GUMROAD_TOKEN" ]; then
    echo "❌ Error: Gumroad token not found: $GUMROAD_TOKEN"
    exit 1
fi

echo "✅ Gumroad token found"
echo ""

# Read token
TOKEN=$(cat "$GUMROAD_TOKEN")

echo "📦 Product Details:"
echo "  Name: AiCan Auto-Extract v1.0"
echo "  Price: \$29"
echo "  File: $ZIP_FILE"
echo ""
echo "🌐 Uploading via Gumroad API..."
echo ""

# Execute the upload via Gumroad API
UPLOAD_RESPONSE=$(curl -s -X POST https://api.gumroad.com/v2/products \
  -F "access_token=$TOKEN" \
  -F "name=AiCan Auto-Extract v1.0" \
  -F "description=Chrome extension for auto-extracting data from web pages" \
  -F "price=29" \
  -F "file=@$ZIP_FILE" \
  -F "require_email=false")

echo "📤 Upload Response:"
echo "$UPLOAD_RESPONSE" | jq . 2>/dev/null || echo "$UPLOAD_RESPONSE"
echo ""

# Parse response for product URL/ID
if echo "$UPLOAD_RESPONSE" | grep -q "success"; then
  echo "✅ UPLOAD SUCCESSFUL"
  PRODUCT_URL=$(echo "$UPLOAD_RESPONSE" | jq -r '.product.url' 2>/dev/null || echo "https://gumroad.com/products/aican-auto-extract")
  echo ""
  echo "🎉 Product URL: $PRODUCT_URL"
  echo "📊 Share your product:"
  echo "   - Social: https://twitter.com/intent/tweet?text=Check%20out%20AiCan%20Auto-Extract%21%20$PRODUCT_URL"
  echo "   - Direct: $PRODUCT_URL"
else
  echo "⚠️  Upload may have failed or returned unexpected response"
  echo "Check Gumroad dashboard: https://gumroad.com/dashboard/products"
fi

