#!/usr/bin/env bash
set -Eeuo pipefail
need(){ command -v "$1" >/dev/null 2>&1 || { echo "need $1"; exit 1; }; }
need git
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "not a git repo"; exit 1; }
branch="ci/smoke-$(date +%s)"
git add -A
git commit -m "ci: smoke wiring v7.7" || true
git checkout -b "$branch" 2>/dev/null || git checkout "$branch"
git push -u origin "$branch"
echo "✅ pushed $branch — open PR to run full checks"