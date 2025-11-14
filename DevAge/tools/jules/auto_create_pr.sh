#!/bin/bash
# Auto-create PR script for Jules factory pipeline
# One-command PR creation with auto-merge enabled

set -euo pipefail

REPO="A-iCan/AiCan_2.0"
BRANCH="${1:-}"
TITLE="${2:-}"
BODY="${3:-}"

if [ -z "$BRANCH" ] || [ -z "$TITLE" ]; then
    echo "Usage: $0 <branch-name> <pr-title> [pr-body]"
    echo "Example: $0 feat/h01-front-comparator 'H01: Front comparator fix' 'Implements H01 hypothesis'"
    exit 1
fi

if [ -z "${GITHUB_TOKEN:-}" ] && [ -z "${GH_TOKEN:-}" ]; then
    echo "ERROR: GITHUB_TOKEN or GH_TOKEN must be set"
    exit 1
fi

TOKEN="${GITHUB_TOKEN:-$GH_TOKEN}"

# Create PR via API
PR_RESPONSE=$(curl -s -X POST \
    -H "Accept: application/vnd.github+json" \
    -H "Authorization: Bearer $TOKEN" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    "https://api.github.com/repos/$REPO/pulls" \
    -d "{
        \"title\": \"$TITLE\",
        \"head\": \"$BRANCH\",
        \"base\": \"main\",
        \"body\": \"${BODY:-Auto-created PR for Jules task}\"
    }")

PR_NUMBER=$(echo "$PR_RESPONSE" | jq -r '.number // empty')
PR_URL=$(echo "$PR_RESPONSE" | jq -r '.html_url // empty')

if [ -z "$PR_NUMBER" ] || [ "$PR_NUMBER" == "null" ]; then
    echo "ERROR: Failed to create PR"
    echo "$PR_RESPONSE" | jq -r '.message // .' 2>/dev/null || echo "$PR_RESPONSE"
    exit 1
fi

echo "✅ Created PR #$PR_NUMBER: $PR_URL"

# Add auto-merge label if available
curl -s -X POST \
    -H "Accept: application/vnd.github+json" \
    -H "Authorization: Bearer $TOKEN" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    "https://api.github.com/repos/$REPO/issues/$PR_NUMBER/labels" \
    -d '{"labels":["jules:auto"]}' > /dev/null 2>&1 || true

echo "✅ Added jules:auto label for auto-merge"
echo "PR ready: $PR_URL"

