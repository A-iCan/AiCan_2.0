#!/usr/bin/env bash
# Auto-commit & push bus/coordination so GG can read via GitHub Pages
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

FILES=(
  "bus/outbox/bus_outbox.jsonl"
  "coordination/CG_ASSESS_CU.jsonl"
  "coordination/CU_LIVE_TRANSCRIPT.md"
)

# Only stage files that exist and changed
for f in "${FILES[@]}"; do
  [ -f "$f" ] && git add "$f"
done

# Create a commit only if there are staged changes
if ! git diff --cached --quiet; then
  git commit -m "ops(auto): mirror bus & coordination [$(date -u +%FT%TZ)]"
  git push
  echo "[gh_auto_push] Pushed latest bus/coordination to origin."
else
  echo "[gh_auto_push] No changes to commit."
fi
