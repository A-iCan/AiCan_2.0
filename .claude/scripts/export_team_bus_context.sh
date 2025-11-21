#!/bin/bash
# ============================================================================
# Export Team Bus Context to Markdown
# Simple, direct script to get Issue #2398 context
# Usage: bash .claude/scripts/export_team_bus_context.sh
# ============================================================================

set -euo pipefail

REPO="A-iCan/AiCan_2.0"
ISSUE=2398
CACHE_DIR="${HOME}/.cache/team_bus"
OUTPUT_FILE="${CACHE_DIR}/TEAM_BUS_CONTEXT_${ISSUE}.md"

echo "🔍 Exporting Team Bus Issue #${ISSUE} context..."
echo ""

# Create cache directory
mkdir -p "${CACHE_DIR}"

# Check if gh CLI is available
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI not found. Install with: brew install gh"
    exit 1
fi

# Fetch issue and comments
echo "📥 Fetching issue #${ISSUE}..."
gh issue view "${ISSUE}" -R "${REPO}" --json body,number,title,comments,createdAt,updatedAt > "${CACHE_DIR}/issue_${ISSUE}.json" 2>/dev/null

if [ ! -f "${CACHE_DIR}/issue_${ISSUE}.json" ]; then
    echo "❌ Failed to fetch issue"
    exit 1
fi

# Count comments
COMMENT_COUNT=$(jq '.comments | length' "${CACHE_DIR}/issue_${ISSUE}.json" 2>/dev/null || echo "0")

echo "✅ Downloaded ${COMMENT_COUNT} comments"
echo ""

# Generate markdown
{
    echo "# Team Bus Issue #${ISSUE} - Exported Context"
    echo ""
    echo "**Exported:** $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    echo "**Total Comments:** ${COMMENT_COUNT}"
    echo "**Repository:** ${REPO}"
    echo ""
    echo "---"
    echo ""
    echo "## Issue Description"
    echo ""
    jq -r '.body' "${CACHE_DIR}/issue_${ISSUE}.json" 2>/dev/null || echo "ERROR reading issue body"
    echo ""
    echo "---"
    echo ""
    echo "## Comments (${COMMENT_COUNT} total)"
    echo ""

    # Add each comment
    jq -r '.comments[] |
        "### \(.author.login) - \(.createdAt | split("T")[0]) \(.createdAt | split("T")[1] | split(".")[0])Z\n\n" +
        "\(.body)\n\n" +
        "---\n"' "${CACHE_DIR}/issue_${ISSUE}.json" 2>/dev/null || echo "ERROR reading comments"

    echo ""
    echo "## End of Context"
    echo ""
    echo "**Note:** This is a local export. For latest updates, visit:"
    echo "https://github.com/${REPO}/issues/${ISSUE}"

} > "${OUTPUT_FILE}"

# Display summary
echo ""
echo "✅ Context exported to:"
echo "   ${OUTPUT_FILE}"
echo ""
echo "📊 Summary:"
echo "   Issue #${ISSUE}"
echo "   ${COMMENT_COUNT} comments"
echo ""
echo "💡 Quick access:"
echo "   cat ${OUTPUT_FILE}"
echo "   grep -i 'keyword' ${OUTPUT_FILE}"
echo ""
echo "🔗 Direct URL:"
echo "   https://github.com/${REPO}/issues/${ISSUE}"
echo ""

exit 0
