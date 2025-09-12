#!/usr/bin/env bash
set -Eeuo pipefail
echo "🧪 T3 Mandatory Smoke"
BP="blueprints/app-SMOKE.json"
if [[ ! -f "$BP" ]]; then
  if [[ -f scripts/lib/devarch.sh ]]; then
    source scripts/lib/devarch.sh
    devarch_plan app-SMOKE "python fastapi with database"
  else
    echo "❌ Missing T2 devarch.sh to create blueprint"; exit 1
  fi
fi
source scripts/lib/devage.sh
devage_generate "$BP"
APPDIR="apps/app-SMOKE"
# check presence of SRE endpoints in generated sources
grep -q "/live"  -r "$APPDIR" || { echo "❌ /live missing"; exit 1; }
grep -q "/ready" -r "$APPDIR" || { echo "❌ /ready missing"; exit 1; }
grep -q "/metrics" -r "$APPDIR" || { echo "❌ /metrics missing"; exit 1; }
echo "✅ Smoke PASSED (SRE endpoints present)"
