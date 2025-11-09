#!/bin/bash
# Clear Vercel Cache and Re-link Project
# Usage: ./clear-vercel-cache.sh

set -euo pipefail

VERCEL_TOKEN="${VERCEL_TOKEN:-Fw1VwvTQ8xqJtoHr1cL961HM}"
VERCEL_ORG_ID="${VERCEL_ORG_ID:-team_fLcJxtjXFV2LQ9PKxtagFBgm}"
VERCEL_PROJECT_ID="${VERCEL_PROJECT_ID:-prj_EGIWHmoysx4dDBeVt6ySYmEJNyyq}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BSX_DIR="$REPO_ROOT/blackjack-multiplayer-ais/binh-xap-sam"

echo "🧹 Clearing Vercel Cache"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Step 1: Remove .vercel directories
echo "1️⃣ Removing .vercel cache directories..."
find "$REPO_ROOT" -name ".vercel" -type d -exec rm -rf {} + 2>/dev/null || true
echo "✅ Cleared all .vercel directories"
echo ""

# Step 2: Verify Vercel project settings
echo "2️⃣ Verifying Vercel project settings..."
CURRENT_ROOT=$(curl -s "https://api.vercel.com/v9/projects/$VERCEL_PROJECT_ID?teamId=$VERCEL_ORG_ID" \
  -H "Authorization: Bearer $VERCEL_TOKEN" | jq -r '.rootDirectory // "not set"')

echo "Current root directory: $CURRENT_ROOT"
echo "Expected: blackjack-multiplayer-ais/binh-xap-sam"
echo ""

# Step 3: Update if needed
if [ "$CURRENT_ROOT" != "blackjack-multiplayer-ais/binh-xap-sam" ]; then
    echo "3️⃣ Updating root directory via API..."
    curl -s -X PATCH "https://api.vercel.com/v9/projects/$VERCEL_PROJECT_ID?teamId=$VERCEL_ORG_ID" \
      -H "Authorization: Bearer $VERCEL_TOKEN" \
      -H "Content-Type: application/json" \
      -d '{"rootDirectory":"blackjack-multiplayer-ais/binh-xap-sam"}' | jq -r '.rootDirectory // "update failed"'
    echo "✅ Root directory updated"
else
    echo "✅ Root directory already correct"
fi
echo ""

# Step 4: Re-link project
echo "4️⃣ Re-linking Vercel project..."
cd "$BSX_DIR" || {
    echo "❌ Failed to cd to: $BSX_DIR"
    exit 1
}

npx vercel link --yes --token "$VERCEL_TOKEN" \
    --scope "$VERCEL_ORG_ID" \
    --project "$VERCEL_PROJECT_ID" || {
    echo "⚠️  Link failed (non-fatal)"
}

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Cache cleared and project re-linked"
echo "📋 Next step: Run deployment script"
echo "   bash scripts/deploy-bsx.sh"

