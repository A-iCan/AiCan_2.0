---
description: Resumable chain with backoff
allowed-tools: Bash
(*)
---
set -euo pipefail
AICAN_LOGDIR="${AICAN_LOGDIR:-.aican_logs/${PROJECT:-AiCanFly}}"; mkdir -p "$AICAN_LOGDIR"
step(){ local n="$1"; shift; local c="$*"; local m="$AICAN_LOGDIR/.done_$n";
  [[ -f "$m" ]] && { echo "✓ $n (skipped)"; return 0; }
  for d in 5 20 60; do eval "$c" && { touch "$m"; echo "✓ $n"; exit 0; } || sleep "$d"; done
  echo "✖ $n failed"; exit 1
}
step capture  "claude run capture"
step enrich   "claude run enrich"
step research "claude run research"
step build    "claude run build"
step deploy   "claude run deploy"
