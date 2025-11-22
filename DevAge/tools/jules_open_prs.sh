#!/usr/bin/env bash
# Jules Bot E1: open PRs from envelopes produced by tools/jules_e1_pr_harness.py
# Usage:
#   ./tools/jules_open_prs.sh logs/jules_pr_envelopes.jsonl
# Requirements: gh CLI authenticated; git remote 'origin' writable
set -euo pipefail

JSONL_PATH="${1:-logs/jules_pr_envelopes.jsonl}"
test -f "$JSONL_PATH" || { echo "Missing $JSONL_PATH"; exit 1; }

ROOT_DIR="$(cd "$(dirname "$0")"/.. && pwd)"
cd "$ROOT_DIR"

echo "Reading envelopes from $JSONL_PATH"
while IFS= read -r line; do
  [ -z "$line" ] && continue
  branch="$(printf '%s' "$line" | jq -r '.branch')"
  base="$(printf '%s' "$line" | jq -r '.base')"
  title="$(printf '%s' "$line" | jq -r '.title')"
  body="$(printf '%s' "$line" | jq -r '.body')"

  echo "==> Processing $branch"
  git fetch origin
  git checkout -B "$branch" "origin/$base"

  # Apply file changes
  files_json="$(printf '%s' "$line" | jq -c '.changes.files[]')"
  while IFS= read -r fjson; do
    path="$(printf '%s' "$fjson" | jq -r '.path')"
    content="$(printf '%s' "$fjson" | jq -r '.content')"
    mkdir -p "$(dirname "$path")"
    printf '%s\n' "$content" > "$path"
    git add "$path"
  done <<< "$files_json"

  git commit -m "$title"
  git push -u origin "$branch"

  # Open PR
  gh pr create --title "$title" --body "$body" --base "$base" --head "$branch" || true
done < "$JSONL_PATH"

echo "Done. Review opened PRs with: gh pr list --state open"


