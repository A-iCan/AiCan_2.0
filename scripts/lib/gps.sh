#!/usr/bin/env bash
set -Eeuo pipefail
gps_stamp() {
  local lane="$1"; local ts; ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  mkdir -p state/gps
  tmp="state/gps/last_seen.json.tmp.$"
  printf '{"lane":"%s","timestamp":"%s"}\n' "$lane" "$ts" > "$tmp"
  mv "$tmp" state/gps/last_seen.json
  echo "=Í GPS recorded lane=$lane at $ts"
}