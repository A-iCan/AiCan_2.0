#!/usr/bin/env bash
set -euo pipefail
fails=0
while IFS= read -r -d '' f; do
  if ! grep -q "export const runtime = 'nodejs'\|export const runtime = \"nodejs\"" "$f"; then
    echo "[RUNTIME-GUARD] Missing runtime=nodejs in $f" >&2
    fails=$((fails+1))
  fi
done < <(find apps/aican-fly/app/api -name 'route.ts' -print0 2>/dev/null)
[ "$fails" -eq 0 ] && echo "[RUNTIME-GUARD] OK" || { echo "[RUNTIME-GUARD] FAIL=$fails"; exit 1; }
