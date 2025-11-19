#!/bin/bash
# scripts/team_bus_sync.sh
# Purpose: Fetch GitHub Issue #525 (Team Bus) and cache locally for Cursor IDE access
# Usage: ./scripts/team_bus_sync.sh

set -euo pipefail

BUS_ISSUE=525
REPO="A-iCan/AiCan_2.0"
CACHE_DIR=".team_bus_cache"
CACHE_FILE="${CACHE_DIR}/issue_${BUS_ISSUE}.json"
COMMENTS_FILE="${CACHE_DIR}/issue_${BUS_ISSUE}_comments.md"
TIMESTAMP_FILE="${CACHE_DIR}/last_sync_timestamp.txt"

# Create cache directory if missing
mkdir -p "${CACHE_DIR}"

echo "🚌 Fetching Team Bus Issue #${BUS_ISSUE} from ${REPO}..."

# Fetch full issue with comments
gh issue view ${BUS_ISSUE} --repo ${REPO} --json number,title,body,comments,updatedAt > "${CACHE_FILE}"

# Extract comments in human-readable markdown format
echo "# Team Bus Issue #${BUS_ISSUE} - Cached Comments" > "${COMMENTS_FILE}"
echo "" >> "${COMMENTS_FILE}"
echo "**Last Synced:** $(date -u +"%Y-%m-%dT%H:%M:%SZ")" >> "${COMMENTS_FILE}"
echo "" >> "${COMMENTS_FILE}"

jq -r '.comments[] | "---\n**Author:** \(.author.login)\n**Date:** \(.createdAt)\n\n\(.body)\n"' \
  "${CACHE_FILE}" >> "${COMMENTS_FILE}"

# Save sync timestamp
date -u +"%Y-%m-%dT%H:%M:%SZ" > "${TIMESTAMP_FILE}"

echo "✅ Team Bus cached successfully:"
echo "   - JSON: ${CACHE_FILE}"
echo "   - Markdown: ${COMMENTS_FILE}"
echo "   - Timestamp: ${TIMESTAMP_FILE}"
echo ""
echo "📊 Stats:"
echo "   - Total comments: $(jq '.comments | length' ${CACHE_FILE})"
echo "   - Last updated: $(jq -r '.updatedAt' ${CACHE_FILE})"
