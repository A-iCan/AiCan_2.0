#!/usr/bin/env bash
# Preflight Check Script (SOP v25.1)
# Validates environment before executing coordination loop

set -euo pipefail

PROJECT_ID="gen-lang-client-0749691400"
BUS_ISSUE=525
BUS_REPO="A-iCan/AiCan_2.0"

echo "=========================================="
echo "SOP v25.1 Preflight Check"
echo "=========================================="
echo ""

# Check 1: GitHub CLI
echo "[1/6] Checking GitHub CLI..."
if ! command -v gh &> /dev/null; then
    echo "❌ ERROR: gh CLI not found"
    echo "   Install: brew install gh"
    exit 1
fi
if ! gh auth status &> /dev/null; then
    echo "❌ ERROR: GitHub not authenticated"
    echo "   Run: gh auth login"
    exit 1
fi
echo "✅ GitHub CLI ready"

# Check 2: Pub/Sub topics
echo "[2/6] Checking Pub/Sub topics..."
if ! gcloud pubsub topics describe gg-p0-directives --project="$PROJECT_ID" &> /dev/null; then
    echo "❌ ERROR: Topic gg-p0-directives not found"
    echo "   Create: gcloud pubsub topics create gg-p0-directives --project=$PROJECT_ID"
    exit 1
fi
if ! gcloud pubsub topics describe gg-p0-status --project="$PROJECT_ID" &> /dev/null; then
    echo "❌ ERROR: Topic gg-p0-status not found"
    echo "   Create: gcloud pubsub topics create gg-p0-status --project=$PROJECT_ID"
    exit 1
fi
echo "✅ Pub/Sub topics exist"

# Check 3: Jules API key
echo "[3/6] Checking Jules API key..."
JULES_API_KEY=$(gcloud secrets versions access latest \
    --secret=JULES_API_KEY \
    --project="$PROJECT_ID" 2>/dev/null || echo "")
if [ -z "$JULES_API_KEY" ]; then
    echo "❌ ERROR: JULES_API_KEY not found in Secret Manager"
    echo "   Create secret: gcloud secrets create JULES_API_KEY --project=$PROJECT_ID"
    exit 1
fi
echo "✅ Jules API key retrieved (${#JULES_API_KEY} chars)"

# Check 4: Jules API smoke test (NO Authorization header)
echo "[4/6] Testing Jules API authentication..."
RESPONSE=$(curl -sS -w "\n%{http_code}" \
    -X POST "https://jules.googleapis.com/v1alpha/sessions" \
    -H "Content-Type: application/json" \
    -H "X-Goog-Api-Key: ${JULES_API_KEY}" \
    -d '{"session":{"display_name":"preflight-test"}}' \
    2>&1 || echo "ERROR\n000")

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
if [ "$HTTP_CODE" = "200" ]; then
    echo "✅ Jules API authentication working"
elif [ "$HTTP_CODE" = "401" ]; then
    echo "❌ ERROR: Jules API returned 401 (authentication failed)"
    echo "   Check: API key is valid and from jules.google.com/settings"
    echo "   Ensure: NO Authorization header is sent (only X-Goog-Api-Key)"
    exit 1
else
    echo "⚠️  WARNING: Jules API returned HTTP $HTTP_CODE"
    echo "   Response: $(echo "$RESPONSE" | head -n-1)"
fi

# Check 5: GitHub Issue access
echo "[5/6] Checking GitHub Issue #${BUS_ISSUE} access..."
if ! gh issue view "$BUS_ISSUE" -R "$BUS_REPO" &> /dev/null; then
    echo "❌ ERROR: Cannot access Issue #${BUS_ISSUE}"
    echo "   Check: Repository permissions and authentication"
    exit 1
fi
echo "✅ GitHub Issue #${BUS_ISSUE} accessible"

# Check 6: Python dependencies
echo "[6/6] Checking Python dependencies..."
if ! python3 -c "import requests; import google.cloud.pubsub_v1" 2>/dev/null; then
    echo "❌ ERROR: Missing Python dependencies"
    echo "   Install: pip install requests google-cloud-pubsub"
    exit 1
fi
echo "✅ Python dependencies installed"

echo ""
echo "=========================================="
echo "✅ Preflight check PASSED"
echo "=========================================="
echo ""
echo "Ready to execute coordination loop:"
echo "  python3 tools/bus/coordination_loop.py --agent \"Cursor User 1\" --agent-id cu1"
echo ""

