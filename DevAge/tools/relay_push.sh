#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: BRANCH=bridge-inbox $0 /path/to/signed_directive.json" >&2
  exit 1
fi

SIGNED=$1
BRANCH=${BRANCH:-bridge-inbox}
REPO=${REPO:-$(git rev-parse --show-toplevel 2>/dev/null || true)}
if [[ -z "$REPO" ]]; then echo "Run inside the repo or set REPO"; exit 1; fi

FNAME=$(basename "$SIGNED")
DST="bridge/inbox/${FNAME}"

# Ensure branch exists locally
if ! git rev-parse --verify "$BRANCH" >/dev/null 2>&1; then
  git checkout -b "$BRANCH"
else
  git checkout "$BRANCH"
fi

mkdir -p bridge/inbox
cp "$SIGNED" "$DST"

git add "$DST"
git commit -m "bridge: inbox add $FNAME"
git push -u origin "$BRANCH"

echo "Pushed $DST to branch $BRANCH"

