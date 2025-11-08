#!/bin/bash
# cd_bus_append.sh - Append message to Team Bus #216 (GitHub Issue)
#
# Part of SOP v24.0 C³ Protocol Implementation
# Atomically appends S²3G JSON envelope to GitHub Issue #216 (A-iCan/AiCan_2.0)
#
# Usage: cd_bus_append.sh <correlation_id> <json_message>
# Example: cd_bus_append.sh "claude-code-test-20251106T100000Z-01" '{"type":"COORDINATION"...}'

set -euo pipefail

# Configuration
REPO="A-iCan/AiCan_2.0"
BUS_ISSUE=216
SCRIPT_NAME="$(basename "$0")"

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[$(date -u +'%Y-%m-%dT%H:%M:%SZ')]${NC} $*"
}

error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

# Validate arguments
if [ $# -lt 2 ]; then
    error "Usage: $SCRIPT_NAME <correlation_id> <json_message>"
    error "Example: $SCRIPT_NAME 'claude-code-test-20251106T100000Z-01' '{...}'"
    exit 1
fi

CORRELATION_ID="$1"
MESSAGE_JSON="$2"

# Validate correlation ID format
if ! [[ "$CORRELATION_ID" =~ ^[a-z0-9]+-[a-z0-9]+-[0-9]{8}T[0-9]{6}Z-[0-9]{2}$ ]]; then
    warn "Correlation ID format may be invalid: $CORRELATION_ID"
    warn "Expected format: {agent}-{action}-YYYYMMDDTHHMMSSZ-{seq}"
fi

# Validate JSON
if ! echo "$MESSAGE_JSON" | jq . > /dev/null 2>&1; then
    error "Invalid JSON: $MESSAGE_JSON"
    exit 1
fi

# Check GitHub CLI is available
if ! command -v gh &> /dev/null; then
    error "GitHub CLI (gh) not found. Install from https://cli.github.com"
    exit 1
fi

# Check authentication
if ! gh auth status > /dev/null 2>&1; then
    error "Not authenticated with GitHub. Run: gh auth login"
    exit 1
fi

log "Posting to Team Bus #$BUS_ISSUE ($REPO)"
log "Correlation ID: $CORRELATION_ID"

# Post message to GitHub Issue
COMMENT_OUTPUT=$(gh issue comment "$BUS_ISSUE" -R "$REPO" --body "$MESSAGE_JSON" 2>&1)
COMMENT_RESULT=$?

if [ $COMMENT_RESULT -eq 0 ]; then
    log "✅ Message posted successfully"
    log "Team Bus: https://github.com/$REPO/issues/$BUS_ISSUE"
    exit 0
else
    error "Failed to post message to Team Bus"
    error "GitHub error: $COMMENT_OUTPUT"
    exit 1
fi
