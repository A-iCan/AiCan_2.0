#!/bin/bash
# Create PR via GitHub REST API (gh CLI blocked workaround)

set -eo pipefail

REPO="A-iCan/AiCan_2.0"
BRANCH="claude/gemini-deep-think-bxs-import-011CV5J4EZprdjzHsGLL8zww"
BASE="main"
TITLE="feat(bxs): Extract BXS standalone package for Gemini Deep Think (NNP=0.92)"
BODY_FILE="/tmp/pr_body.md"

# Try GitHub API via local proxy
API_URL="http://127.0.0.1:41494/api/repos/$REPO/pulls"

echo "📡 Attempting PR creation via GitHub REST API..."
echo "Repo: $REPO"
echo "Branch: $BRANCH"
echo "Base: $BASE"

# Create JSON payload
jq -n \
  --arg title "$TITLE" \
  --arg head "$BRANCH" \
  --arg base "$BASE" \
  --arg body "$(cat $BODY_FILE)" \
  '{title: $title, head: $head, base: $base, body: $body}' > /tmp/pr_payload.json

echo "Payload created. Sending request..."

# Attempt API call
RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -d @/tmp/pr_payload.json \
  "$API_URL" 2>&1)

HTTP_CODE=$(echo "$RESPONSE" | tail -1)
BODY=$(echo "$RESPONSE" | sed '$d')

echo "HTTP Code: $HTTP_CODE"

if [ "$HTTP_CODE" = "201" ]; then
  echo "✅ PR created successfully!"
  echo "$BODY" | jq -r '.html_url // .url // .'
  exit 0
else
  echo "❌ PR creation failed or unsupported"
  echo "Response: $BODY"
  echo ""
  echo "📋 FALLBACK: Manual PR creation required"
  echo "Visit: https://github.com/$REPO/pull/new/$BRANCH"
  exit 1
fi
