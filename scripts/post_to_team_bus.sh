#!/bin/bash
set -euo pipefail
MSG="${1:-}"
if [ -z "$MSG" ]; then
  echo "Usage: $0 \"message\"" >&2
  exit 1
fi
if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI is required" >&2
  exit 1
fi
REPO_OWNER="A-iCan"
REPO_NAME="AiCan_2.0"
ISSUE_NUMBER=525
printf '📤 Posting to Team Bus (Issue #%s)...\n' "$ISSUE_NUMBER"
URL=$(gh issue comment "$ISSUE_NUMBER" --repo "$REPO_OWNER/$REPO_NAME" --body "$MSG")
printf '%s\n✅ Message posted successfully\n' "$URL"
