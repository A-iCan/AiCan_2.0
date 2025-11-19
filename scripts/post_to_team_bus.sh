#!/bin/bash
# scripts/post_to_team_bus.sh
# Purpose: Post to Team Bus without gh CLI (uses GitHub API)
# Usage: ./scripts/post_to_team_bus.sh "Your message here"

set -euo pipefail

BUS_ISSUE=525
REPO="A-iCan/AiCan_2.0"
CACHE_DIR=".team_bus_cache"
PENDING_FILE="${CACHE_DIR}/pending_posts.jsonl"

MESSAGE="$1"

if [ -z "${MESSAGE}" ]; then
  echo "❌ Error: Message required"
  echo "Usage: $0 \"Your message\""
  exit 1
fi

# Create cache directory
mkdir -p "${CACHE_DIR}"

# Check for GitHub token
if [ -z "${GITHUB_TOKEN:-}" ]; then
  echo "⚠️  GITHUB_TOKEN not set, queuing message for later..."

  # Queue message to JSONL
  TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  echo "{\"ts\":\"${TIMESTAMP}\",\"message\":\"${MESSAGE}\"}" >> "${PENDING_FILE}"

  echo "📝 Message queued to ${PENDING_FILE}"
  echo "   Run this script again when GITHUB_TOKEN is available"
  exit 0
fi

# Post via GitHub API
echo "🚌 Posting to Team Bus Issue #${BUS_ISSUE}..."

RESPONSE=$(curl -s -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  "https://api.github.com/repos/${REPO}/issues/${BUS_ISSUE}/comments" \
  -d "{\"body\":\"${MESSAGE}\"}")

# Check for errors
if echo "${RESPONSE}" | grep -q '"id"'; then
  COMMENT_ID=$(echo "${RESPONSE}" | jq -r '.id')
  echo "✅ Posted successfully (comment ID: ${COMMENT_ID})"
  echo "   View: https://github.com/${REPO}/issues/${BUS_ISSUE}#issuecomment-${COMMENT_ID}"
else
  echo "❌ Error posting to Team Bus:"
  echo "${RESPONSE}" | jq -r '.message // .error // "Unknown error"'
  exit 1
fi

# Process any pending messages if they exist
if [ -f "${PENDING_FILE}" ]; then
  PENDING_COUNT=$(wc -l < "${PENDING_FILE}")
  if [ "${PENDING_COUNT}" -gt 0 ]; then
    echo ""
    echo "📬 Processing ${PENDING_COUNT} pending messages..."

    while IFS= read -r PENDING_LINE; do
      PENDING_MSG=$(echo "${PENDING_LINE}" | jq -r '.message')
      echo "   Posting: ${PENDING_MSG:0:60}..."

      curl -s -X POST \
        -H "Accept: application/vnd.github+json" \
        -H "Authorization: Bearer ${GITHUB_TOKEN}" \
        -H "X-GitHub-Api-Version: 2022-11-28" \
        "https://api.github.com/repos/${REPO}/issues/${BUS_ISSUE}/comments" \
        -d "{\"body\":\"${PENDING_MSG}\"}" > /dev/null

      echo "   ✅ Posted"
    done < "${PENDING_FILE}"

    # Clear pending file
    > "${PENDING_FILE}"
    echo "✅ All pending messages posted"
  fi
fi
