#!/usr/bin/env bash
#
# AiCan S² Multi-Terminal Coordination Bootstrap
# This script can be pasted into T1, T3, and T4. It will auto-detect its
# lane and run the appropriate coordination logic.
#
set -Eeuo pipefail
ROOT="${ROOT:-$PWD}"

# --- Terminal Identification ---
# Detects the current lane - HARDWIRED for T1 (Tu) master controller
detect_lane() {
  # Check if this is T1 (Tu) terminal by presence of config file
  if [[ -f "$ROOT/.s2_terminal_config" ]]; then
    source "$ROOT/.s2_terminal_config"
    if [[ "${TERMINAL_ROLE:-}" == "master_controller" ]]; then
      echo "1.Tu"
      return
    fi
  fi
  
  # Prioritize the environment variable if it's set
  if [[ -n "${AICAN_LANE:-}" ]]; then
    echo "${AICAN_LANE}"
  # Fallback to detecting the tmux session name
  elif command -v tmux >/dev/null 2>&1; then
    tmux display-message -p '#S' 2>/dev/null || echo "unknown"
  else
    echo "unknown"
  fi
}

LANE="$(detect_lane)"
echo "🚦 Starting coordination bootstrap in lane: $LANE"

# --- Shared Coordination Directory ---
# A simple file-based message bus for inter-lane synchronization.
COORDINATION_DIR="$ROOT/.s2_coordination"
mkdir -p "$COORDINATION_DIR"

# --- Health/Status Registration Function ---
# Lanes use this to report their status to the central controller.
register_status() {
  local status_file="$COORDINATION_DIR/status_${LANE}.json"
  # Atomically write the status file to prevent partial reads.
  cat > "${status_file}.tmp" <<EOF
{
  "lane": "$LANE",
  "ts": "$(date -Iseconds)",
  "status": "ready",
  "pid": "$$"
}
EOF
  mv "${status_file}.tmp" "$status_file"
}

# --- Controller Logic (Only for T1 Tu) ---
# The controller monitors the status of all other lanes.
controller_loop() {
  echo "💡 [T1 Tu] Running S² Controller Loop. Monitoring other lanes..."
  while true; do
    echo "--- [$(date -Iseconds)] Controller Pulse ---"
    # Use find to safely handle cases with no matching files.
    find "$COORDINATION_DIR" -name 'status_*.json' -print0 | while IFS= read -r -d '' f; do
      if [ -f "$f" ]; then
        # Pretty print the status update from each lane
        if command -v jq >/dev/null 2>&1; then
          jq -c . "$f"
        else
          cat "$f"
        fi
      fi
    done
    echo "-------------------------------------------"
    sleep 20
  done
}

# --- Main Execution Block (Lane-Aware) ---
case "$LANE" in
  "3.DevAge"|"3")
    echo "==> [T3 DevAge] Starting status registration..."
    echo "[T3 DevAge] Status will be updated every 30 seconds."
    # Run a continuous loop to register status.
    while true; do
      register_status
      sleep 30
    done
    ;;

  "4.DevOps"|"4")
    echo "==> [T4 DevOps] Starting status registration..."
    echo "[T4 DevOps] Status will be updated every 30 seconds."
    while true; do
      register_status
      sleep 30
    done
    ;;

  "1.Tu"|"Tu"|"1")
    echo "==> [T1 Tu] Master controller is starting..."
    controller_loop
    ;;

  *)
    echo "⚠️ Lane not recognized as T1, T3, or T4. Please set the AICAN_LANE environment variable or run inside a correctly named tmux session."
    exit 1
    ;;
esac