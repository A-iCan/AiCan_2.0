#!/bin/bash
#
# Test Jules API Key Validity
# Based on Official Google Jules API Documentation
# https://developers.google.com/jules/api

set -euo pipefail

echo "╔════════════════════════════════════════════════════════╗"
echo "║       Jules API Key Test (Official Method)            ║"
echo "╚════════════════════════════════════════════════════════╝"
echo

# Check for API key
if [ -z "${JULES_API_KEY:-}" ]; then
    echo "❌ JULES_API_KEY not set"
    echo
    echo "To set:"
    echo "1. Visit: https://jules.google.com/"
    echo "2. Go to: Settings → API keys"
    echo "3. Create: New API key"
    echo "4. Run: export JULES_API_KEY='your-key'"
    echo
    exit 1
fi

echo "✅ JULES_API_KEY is set"
echo "   Key: ${JULES_API_KEY:0:20}..."
echo

# Test 1: List sources (verify key authentication)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 1: List Sources (Verify Authentication)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" \
    'https://jules.googleapis.com/v1alpha/sources' \
    -H "X-Goog-Api-Key: $JULES_API_KEY")

HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

echo "HTTP Status: $HTTP_STATUS"
echo

if [ "$HTTP_STATUS" = "200" ]; then
    echo "✅ Authentication successful!"
    echo
    echo "Your sources:"
    echo "$BODY" | jq -r '.sources[]?.source // "No sources found"' 2>/dev/null || echo "$BODY"
    echo
    
    # Check if A-iCan/AiCan_2.0 is in sources
    if echo "$BODY" | grep -q "A-iCan/AiCan_2.0"; then
        echo "✅ A-iCan/AiCan_2.0 repository is accessible"
        REPO_ACCESSIBLE=true
    else
        echo "⚠️  A-iCan/AiCan_2.0 NOT in sources list"
        echo "   Action: Install Jules GitHub App for A-iCan organization"
        echo "   URL: https://jules.google.com/ → Add Repository"
        REPO_ACCESSIBLE=false
    fi
else
    echo "❌ Authentication failed!"
    echo "   HTTP Status: $HTTP_STATUS"
    echo "   Response: $BODY"
    echo
    echo "Possible issues:"
    echo "- Invalid API key (create new one from jules.google.com Settings)"
    echo "- Expired API key (regenerate)"
    echo "- Wrong service (ensure using Jules API key, not Gemini/Vertex)"
    exit 1
fi

echo

# Test 2: Create test session (verify AUTO_CREATE_PR capability)
if [ "${REPO_ACCESSIBLE:-false}" = "true" ]; then
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Test 2: Create Test Session (Verify AUTO_CREATE_PR)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo

    SESSION_RESPONSE=$(curl -s -w "\nHTTP_STATUS:%{http_code}" \
        'https://jules.googleapis.com/v1alpha/sessions' \
        -X POST \
        -H 'Content-Type: application/json' \
        -H "X-Goog-Api-Key: $JULES_API_KEY" \
        -d '{
          "prompt": "Add a comment to README.md: // Test Jules API integration",
          "sourceContext": {
            "source": "sources/github/A-iCan/AiCan_2.0",
            "githubRepoContext": {"startingBranch": "main"}
          },
          "automationMode": "AUTO_CREATE_PR",
          "title": "Test Jules API key validity"
        }')
    
    SESSION_STATUS=$(echo "$SESSION_RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
    SESSION_BODY=$(echo "$SESSION_RESPONSE" | sed '/HTTP_STATUS/d')
    
    echo "HTTP Status: $SESSION_STATUS"
    echo
    
    if [ "$SESSION_STATUS" = "200" ]; then
        SESSION_ID=$(echo "$SESSION_BODY" | jq -r '.name // "unknown"' | sed 's/sessions\///')
        echo "✅ Session created successfully!"
        echo "   Session ID: $SESSION_ID"
        echo
        echo "Monitor session:"
        echo "   https://jules.google.com/session/$SESSION_ID"
        echo
        echo "Expected behavior:"
        echo "- Jules processes task (~5-15 minutes)"
        echo "- Creates PR automatically (AUTO_CREATE_PR mode)"
        echo "- PR appears in: https://github.com/A-iCan/AiCan_2.0/pulls"
        echo
        echo "Verify in 15-30 minutes:"
        echo "   gh pr list -R A-iCan/AiCan_2.0 --search \"Test Jules API\""
    else
        echo "❌ Session creation failed!"
        echo "   HTTP Status: $SESSION_STATUS"
        echo "   Response: $SESSION_BODY"
    fi
else
    echo "⚠️  Skipping session test (repository not accessible)"
fi

echo
echo "╔════════════════════════════════════════════════════════╗"
echo "║              Test Complete                             ║"
echo "╚════════════════════════════════════════════════════════╝"
echo

if [ "$HTTP_STATUS" = "200" ] && [ "${REPO_ACCESSIBLE:-false}" = "true" ] && [ "${SESSION_STATUS:-}" = "200" ]; then
    echo "✅ ALL TESTS PASSED"
    echo
    echo "Your JULES_API_KEY is valid and working!"
    echo
    echo "Next steps:"
    echo "1. Update GitHub secret: gh secret set JULES_API_KEY --body \"\$JULES_API_KEY\""
    echo "2. Re-trigger workflow: gh workflow run experiment_dispatch.yml"
    echo "3. Monitor PRs in 30 minutes"
    exit 0
else
    echo "⚠️  SOME TESTS FAILED"
    echo
    echo "Review errors above and fix before proceeding."
    exit 1
fi

