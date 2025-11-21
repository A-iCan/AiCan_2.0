#!/bin/bash
# ============================================================================
# Team Bus Availability Guard (SOP v25.2 Anti-Hallucination)
# Purpose: Verify Team Bus Issue accessibility before preflight protocol
# Usage: source this script at start of any preflight session
# ============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
TEAM_BUS_REPO="A-iCan/AiCan_2.0"
TEAM_BUS_ISSUE=${TEAM_BUS_ISSUE:-2398}  # Can be overridden
LOCAL_CACHE_DIR="${HOME}/.cache/team_bus"
CACHE_FILE="${LOCAL_CACHE_DIR}/issue_${TEAM_BUS_ISSUE}_comments.json"
CONTEXT_MARKDOWN="${LOCAL_CACHE_DIR}/TEAM_BUS_CONTEXT_${TEAM_BUS_ISSUE}.md"

echo ""
echo "=========================================================================="
echo "🔍 TEAM BUS AVAILABILITY GUARD (Preflight Check)"
echo "=========================================================================="
echo ""

# Step 1: Verify GitHub CLI is installed
echo "✓ Checking GitHub CLI availability..."
if ! command -v gh &> /dev/null; then
    echo -e "${RED}✗ FAIL: GitHub CLI (gh) is not installed${NC}"
    echo "  Install with: brew install gh"
    exit 1
fi
echo -e "${GREEN}✓ GitHub CLI available${NC}"

# Step 2: Verify GitHub authentication
echo ""
echo "✓ Checking GitHub authentication..."
if ! gh auth status > /dev/null 2>&1; then
    echo -e "${RED}✗ FAIL: Not authenticated to GitHub${NC}"
    echo "  Fix with: gh auth login"
    exit 1
fi
echo -e "${GREEN}✓ GitHub authentication verified${NC}"

# Step 3: Test access to Team Bus Issue
echo ""
echo "✓ Testing access to Team Bus Issue #${TEAM_BUS_ISSUE}..."
if ! gh issue view "${TEAM_BUS_ISSUE}" -R "${TEAM_BUS_REPO}" --json number &> /dev/null; then
    echo -e "${RED}✗ FAIL: Cannot access Team Bus Issue #${TEAM_BUS_ISSUE}${NC}"
    echo "  Repository: ${TEAM_BUS_REPO}"
    exit 1
fi
echo -e "${GREEN}✓ Team Bus Issue #${TEAM_BUS_ISSUE} is accessible${NC}"

# Step 4: Fetch and cache issue body
echo ""
echo "✓ Fetching Team Bus context..."
mkdir -p "${LOCAL_CACHE_DIR}"
gh issue view "${TEAM_BUS_ISSUE}" -R "${TEAM_BUS_REPO}" --json body,number,title,comments > "${CACHE_FILE}" 2>&1
if [ ! -f "${CACHE_FILE}" ]; then
    echo -e "${RED}✗ FAIL: Could not cache Team Bus context${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Team Bus context cached to: ${CACHE_FILE}${NC}"

# Step 5: Count comments
COMMENT_COUNT=$(jq '.comments | length' "${CACHE_FILE}" 2>/dev/null || echo "0")
echo "  Comments available: ${COMMENT_COUNT}"

# Step 6: Export readable markdown version
echo ""
echo "✓ Generating markdown context file..."
{
    echo "# Team Bus Issue #${TEAM_BUS_ISSUE} - Context Export"
    echo "**Generated:** $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
    echo "**Total Comments:** ${COMMENT_COUNT}"
    echo ""
    echo "## Issue Body"
    echo ""
    jq -r '.body' "${CACHE_FILE}" 2>/dev/null || echo "ERROR: Could not read issue body"
    echo ""
    echo "---"
    echo ""
    echo "## Comments"
    echo ""
    jq -r '.comments[] | "### \(.author.login) - \(.createdAt)\n\n\(.body)\n\n---\n"' "${CACHE_FILE}" 2>/dev/null || echo "ERROR: Could not read comments"
} > "${CONTEXT_MARKDOWN}"

echo -e "${GREEN}✓ Markdown context available at: ${CONTEXT_MARKDOWN}${NC}"

# Step 7: Verify cache is recent (less than 5 minutes old)
echo ""
echo "✓ Checking cache freshness..."
CACHE_AGE=$(($(date +%s) - $(stat -f%m "${CACHE_FILE}" 2>/dev/null || echo 0)))
if [ "${CACHE_AGE}" -gt 300 ]; then
    echo -e "${YELLOW}⚠ Cache is older than 5 minutes (${CACHE_AGE}s)${NC}"
    echo "  Consider refreshing: rm ${CACHE_FILE}"
else
    echo -e "${GREEN}✓ Cache is fresh (${CACHE_AGE}s old)${NC}"
fi

# Step 8: Final summary
echo ""
echo "=========================================================================="
echo -e "${GREEN}✅ PREFLIGHT GUARD PASSED${NC}"
echo "=========================================================================="
echo ""
echo "✓ Team Bus Issue #${TEAM_BUS_ISSUE} is accessible"
echo "✓ GitHub CLI authenticated and working"
echo "✓ ${COMMENT_COUNT} comments cached"
echo "✓ Context available at: ${CONTEXT_MARKDOWN}"
echo ""
echo "You can now proceed with preflight protocol."
echo ""

# Export variables for use in calling script
export TEAM_BUS_CONTEXT_FILE="${CONTEXT_MARKDOWN}"
export TEAM_BUS_CACHE_JSON="${CACHE_FILE}"
export TEAM_BUS_COMMENT_COUNT="${COMMENT_COUNT}"
export TEAM_BUS_AVAILABLE=true

exit 0
