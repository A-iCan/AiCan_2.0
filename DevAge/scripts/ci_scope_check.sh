#!/usr/bin/env bash
# Prints "true" if this PR changed guardrail-relevant paths, else "false".
set -euo pipefail
PATTERN='^(\.github/workflows/|DevAge/(bus|scripts)/|docs/SOP_V22_)'
git fetch --no-tags origin "${GITHUB_BASE_REF}" --depth=1 >/dev/null 2>&1 || true
CHANGED="$(git diff --name-only FETCH_HEAD...HEAD | grep -E "$PATTERN" || true)"
[ -n "$CHANGED" ] && echo "true" || echo "false"
