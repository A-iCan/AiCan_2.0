#!/bin/bash
# verify_gumroad_links.sh
# GUARD: Verify Gumroad product links are accessible before claiming "ready for sales"

set -e

STANDARD_URL="https://devage.gumroad.com/l/mergeproof"
RUSH_URL="https://devage.gumroad.com/l/mergeproof-rush"

echo "🔍 Verifying Gumroad product links..."

# Check Standard link
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$STANDARD_URL" || echo "000")
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "302" ] || [ "$HTTP_CODE" = "301" ]; then
    echo "✅ Standard link ($STANDARD_URL): HTTP $HTTP_CODE"
else
    echo "❌ Standard link ($STANDARD_URL): HTTP $HTTP_CODE (FAILED)"
    echo "   ACTION REQUIRED: Create Gumroad product or fix URL"
    exit 1
fi

# Check Rush link
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$RUSH_URL" || echo "000")
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "302" ] || [ "$HTTP_CODE" = "301" ]; then
    echo "✅ Rush link ($RUSH_URL): HTTP $HTTP_CODE"
else
    echo "❌ Rush link ($RUSH_URL): HTTP $HTTP_CODE (FAILED)"
    echo "   ACTION REQUIRED: Create Gumroad product or fix URL"
    exit 1
fi

echo "✅ All Gumroad links verified - Ready for sales"

