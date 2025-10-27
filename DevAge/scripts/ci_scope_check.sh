#!/usr/bin/env bash
# Prints "true" if the PR changed guardrail-relevant paths, else "false".
# Robust on PR events, shallow clones, forks.
set -euo pipefail

PATTERN='^(\.github/workflows/|DevAge/(bus|scripts)/|docs/SOP_V22_)'

# Try to derive BASE and HEAD SHAs from the event; fall back sanely.
BASE_SHA="$(jq -r '.pull_request.base.sha // empty' "$GITHUB_EVENT_PATH" 2>/dev/null || true)"
HEAD_SHA="$(jq -r '.pull_request.head.sha // empty' "$GITHUB_EVENT_PATH" 2>/dev/null || true)"
: "${HEAD_SHA:=${GITHUB_SHA}}"

# Ensure history exists for these SHAs (fetch full history is cheap vs re-runs)
git fetch --no-tags --prune --depth=0 origin >/dev/null 2>&1 || true

RANGE=""
if [ -n "${BASE_SHA:-}" ]; then
  # PR path
  RANGE="${BASE_SHA}...${HEAD_SHA}"
else
  # Fallback for non-PR/manual: compare last merge-base if possible, else single-commit show
  MB="$(git merge-base HEAD HEAD~1 2>/dev/null || true)"
  if [ -n "$MB" ]; then
    RANGE="${MB}...HEAD"
  else
    # Last resort: treat changed files as those in HEAD
    CHANGED="$(git show --name-only --pretty='' "$HEAD_SHA" | grep -E "$PATTERN" || true)"
    [ -n "$CHANGED" ] && echo "true" || echo "false"
    exit 0
  fi
fi

CHANGED="$(git diff --name-only "$RANGE" | grep -E "$PATTERN" || true)"
[ -n "$CHANGED" ] && echo "true" || echo "false"
