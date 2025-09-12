#!/usr/bin/env bash
# T1 smoke orchestrator: prompt → T2 plan → T3 generate → T3 smoke → (optional) T4 push CI
set -Eeuo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"
source "scripts/lib/tmux.sh" 2>/dev/null || true
source "scripts/lib/utils.sh" 2>/dev/null || true

PROMPT="${*:-Build a Python FastAPI service with /live /ready /metrics}"
APP="app-$(date +%s)"
echo "▶️  Smoke for: $APP — $PROMPT"

# T2 plan
if ! bin/tu route "2.DevArch" "bin/tu devarch plan '$APP' \"$PROMPT\""; then
  echo "❌ T2 plan failed"; exit 2; fi

# T3 generate
if ! bin/tu route "3.DevAge" "bin/tu devage generate 'blueprints/${APP}.json'"; then
  echo "❌ T3 generate failed"; exit 3; fi

# T3 smoke test (will start ephemeral service if needed)
if ! bin/tu route "3.DevAge" "scripts/test/mandatory_smoke.sh 'apps/${APP}'"; then
  echo "❌ T3 smoke failed"; exit 4; fi

# Optional CI push if git remote exists
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && git remote -v | grep -q origin; then
  bin/tu route "4.DevOps" "scripts/ops/ci_smoke_push.sh" || true
fi

echo "✅ Smoke path completed for $APP"
