#!/usr/bin/env bash
# AiCan S² Multi-Terminal Coordination Bootstrap
# Paste into both T3 (DevAge) & T4 (DevOps)
set -Eeuo pipefail
ROOT="${ROOT:-$PWD}"

# Detect lane from tmux session or env var (must match naming scheme)
detect_lane() {
  if [[ -n "${AICAN_LANE:-}" ]]; then
    echo "${AICAN_LANE}"
  else
    # Try to detect via tmux session name
    if command -v tmux >/dev/null 2>&1; then
      tmux display-message -p '#S' 2>/dev/null || echo "unknown"
    else
      echo "unknown"
    fi
  fi
}

lane="$(detect_lane)"
echo "🚦 Starting coordination bootstrap in lane: $lane"

# Shared coordination directory (files for inter-lane sync)
mkdir -p "$ROOT/.s2_coordination"

# Function to register health/status
register_status() {
  local status_file="$ROOT/.s2_coordination/status_${lane}.json"
  cat > "$status_file" <<EOF
{
  "lane": "$lane",
  "ts": "$(date -Iseconds)",
  "status": "ready"
}
EOF
}

# Controller logic (runs in T1 Tu) – orchestrates flow
controller_loop() {
  echo "💡 [T1 Tu] Running S² Controller Loop. Monitoring lanes..."
  while true; do
    echo "⏱ Checking statuses..."
    for f in "$ROOT/.s2_coordination"/status_*.json; do
      if [ -f "$f" ]; then
        jq . "$f"
      fi
    done
    echo "-----"
    sleep 20
  done
}

case "$lane" in
  "3.DevAge"|"3")
    echo "==> [T3 DevAge] Starting registration..."
    register_status
    echo "[T3 DevAge] Status registered. Will update every 30 seconds."
    while true; do
      register_status
      sleep 30
    done
    ;;

  "4.DevOps"|"4")
    echo "==> [T4 DevOps] Starting registration..."
    register_status
    echo "[T4 DevOps] Status registered. Will update every 30 seconds."
    while true; do
      register_status
      sleep 30
    done
    ;;

  "1.Tu"|"Tu"|"1")
    echo "==> [T1 Tu] Master controller starting..."
    controller_loop
    ;;

  *)
    echo "⚠️ Lane not recognized as DevAge/Tu/DevOps. Please set AICAN_LANE=3 (DevAge) or 4 (DevOps) or run inside tmux session named accordingly."
    exit 1
    ;;
esac