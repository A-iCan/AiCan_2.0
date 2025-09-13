#!/usr/bin/env bash
set -Eeuo pipefail
ts(){ date -u +"%Y-%m-%dT%H:%M:%SZ"; }
gps_detect(){
  if [ -n "${AICAN_LANE:-}" ]; then echo "$AICAN_LANE"; return 0; fi
  if [ -n "${AICAN_LANE_OVERRIDE:-}" ]; then echo "$AICAN_LANE_OVERRIDE"; return 0; fi
  if command -v tmux >/dev/null 2>&1 && [ -n "${TMUX:-}" ]; then
    s=$(tmux display-message -p "#S" 2>/dev/null || true)
    case "$s" in
      3.*) echo "3.DevAge"; return 0;;
      4.*) echo "4.DevOps"; return 0;;
      *) :;;
    esac
  fi
  echo ""
}
gps_record(){
  lane="$1"
  mkdir -p state/gps
  body="{\"lane\":\"$lane\",\"ts\":\"$(ts)\"}"
  tmp="state/gps/last_seen.json.tmp.$$"
  printf "%s" "$body" > "$tmp" && mv "$tmp" "state/gps/last_seen.json"
}