#!/usr/bin/env bash
set -euo pipefail
name="$1"; pattern="$2"; start_cmd="$3"
running=$(pgrep -f "$pattern" | wc -l | tr -d ' ')
if [ "$running" -ge 1 ]; then
  echo "[Singleton] $name already running ($running) — skipping start."
  exit 0
fi
echo "[Singleton] starting $name …"
eval "$start_cmd"
