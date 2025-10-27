#!/usr/bin/env bash
# Prints "true" if this PR changed guardrail-relevant paths, else "false".
set -euo pipefail
PATTERN='^(\.github/workflows/|DevAge/(bus|scripts)/|docs/SOP_V22_)'
BASE_REF="${GITHUB_BASE_REF:-main}"
TARGET_SHA="${GITHUB_SHA:-HEAD}"
# Ensure base ref is present locally (best-effort)
git fetch --no-tags origin "${BASE_REF}" --depth=1 >/dev/null 2>&1 || true
# Try a few diff strategies to survive shallow clones or detached HEADs
CHANGED="$(git diff --name-only "origin/${BASE_REF}...${TARGET_SHA}" 2>/dev/null || \
           git diff --name-only "origin/${BASE_REF}...HEAD" 2>/dev/null || \
           git diff --name-only "${BASE_REF}...${TARGET_SHA}" 2>/dev/null || \
           git diff --name-only "${BASE_REF}...HEAD" 2>/dev/null || true)"
# filter for guardrail-relevant paths
CHANGED="$(echo "$CHANGED" | grep -E "$PATTERN" || true)"
[ -n "$CHANGED" ] && echo "true" || echo "false"