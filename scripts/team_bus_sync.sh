#!/bin/bash
set -euo pipefail
CACHE_DIR=".team_bus_cache"
mkdir -p "$CACHE_DIR"
OUT_FILE="$CACHE_DIR/issue_525_comments.md"
if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI required" >&2
  exit 1
fi
printf '📥 Syncing Team Bus Issue #525...\n'
gh issue view 525 --repo A-iCan/AiCan_2.0 --comments > "$OUT_FILE"
printf '✅ Synced comments to %s\n' "$OUT_FILE"
