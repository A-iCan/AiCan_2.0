#!/usr/bin/env bash
# ITERM_INTEGRATION_AGENT - Shell integration & attachment handling
set -euo pipefail

STATE_DIR="$HOME/.aidsm/state"
COORD_DIR="$HOME/DevAge/s23g/coordination"
WHITELIST="$STATE_DIR/.hook_whitelist"

# Detect iTerm and setup whitelist
if [ -n "${ITERM_SESSION_ID:-}" ]; then
  mkdir -p "$STATE_DIR"
  touch "$WHITELIST"
  chmod 600 "$WHITELIST"
  echo "[ITERM_AGENT] iTerm detected, whitelist configured"
fi

# Monitor and filter large attachments
while true; do
  for f in "$COORD_DIR"/CD_TO_D1_*.json; do
    [ -e "$f" ] || continue
    SIZE=$(stat -f%z "$f" 2>/dev/null || echo 0)
    if [ "$SIZE" -gt 100000 ]; then
      echo "[ITERM_AGENT] Large attachment detected: $(basename $f) ($SIZE bytes)"
    fi
  done
  sleep 30
done
