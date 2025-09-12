#!/usr/bin/env bash
set -euo pipefail
ROOT="$HOME/AiCan_2.0"; CFG="$ROOT/scripts/devage/services.json"
start_one(){
  local name="$1" port="$2" cmd="$3" workdir="$4" pidfile="$5"
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "[OK] $name already listening on :$port"; return 0
  fi
  echo "[START] $name → $cmd"
  mkdir -p "$(dirname "$pidfile")"
  (cd "${workdir/#~/$HOME}" && nohup bash -lc "$cmd" > "$HOME/.devage/logs/$name.out" 2>&1 & echo $! > "$pidfile")
  sleep 3
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then echo "[READY] $name listening :$port"; else echo "[FAIL] $name failed to bind :$port"; fi
}
restart_one(){ local name="$1" pidfile="$2"; [[ -f "$pidfile" ]] && kill "$(cat "$pidfile")" 2>/dev/null || true; rm -f "$pidfile"; }
case "${1:-}" in
  up)
    jq -c '.services[]' "$CFG" | while read -r s; do
      name=$(jq -r '.name' <<<"$s"); port=$(jq -r '.port' <<<"$s"); cmd=$(jq -r '.cmd' <<<"$s"); workdir=$(jq -r '.workdir' <<<"$s"); pidfile=$(jq -r '.pidfile' <<<"$s")
      start_one "$name" "$port" "$cmd" "$workdir" "${pidfile/#~/$HOME}"
    done
    ;;
  restart)
    jq -c '.services[]' "$CFG" | while read -r s; do name=$(jq -r '.name' <<<"$s"); pidfile=$(jq -r '.pidfile' <<<"$s"); restart_one "$name" "${pidfile/#~/$HOME}"; done
    "$0" up
    ;;
  status)
    python3 "$ROOT/scripts/devage/reality_health.py" | jq .
    ;;
  *) echo "Usage: $0 {up|restart|status}"; exit 2;;
esac