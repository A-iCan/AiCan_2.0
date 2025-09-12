#!/usr/bin/env bash
set -euo pipefail
ROOT="$HOME/AiCan_2.0"
MEM_LIMIT="${MEM_LIMIT:-85}"; CPU_LIMIT="${CPU_LIMIT:-95}"; SVC="$ROOT/scripts/devage/service_manager.sh"

echo "[HEAL] $(date '+%F %T') - Starting auto-heal cycle"

# Get current system state
state_json="$(python3 "$ROOT/scripts/devage/reality_health.py")"
mem=$(jq -r '.mem_pct // 0' <<<"$state_json")
cpu=$(jq -r '.cpu_pct // 0' <<<"$state_json")
python_count=$(jq -r '.python_processes // 0' <<<"$state_json")

echo "[INFO] Current state: Memory ${mem}%, CPU ${cpu}%, Python processes: $python_count"

# Memory pressure relief
if (( ${mem%.*} >= MEM_LIMIT )); then 
  echo "[HEAL] Memory high ($mem%). Pruning least-important python processes."
  # Kill background python processes, but preserve critical ones
  ps aux | grep -E 'python(3)?' | grep -v grep | grep -v '0bs_agent' | grep -v 'server_agent' | grep -v 'integration_agent' | sort -k3 -nr | head -5 | awk '{print $2}' | xargs -I{} kill -TERM {} 2>/dev/null || true
  sleep 2
fi

# CPU pressure relief
if (( ${cpu%.*} >= CPU_LIMIT )); then 
  echo "[HEAL] CPU high ($cpu%). Cooling down."
  sleep 5
fi

# Ensure critical services are up
echo "[HEAL] Ensuring services are up..."
bash "$SVC" up

# Final status check
echo "[HEAL] Post-heal status:"
python3 "$ROOT/scripts/devage/reality_health.py" | jq -r '"Memory: " + (.mem_pct | tostring) + "%, Listening ports: " + (.listening_ports | length | tostring) + ", Services up: " + ([.services[] | select(.listening == true)] | length | tostring) + "/" + (.services | length | tostring)'

echo "[HEAL] Auto-heal cycle complete"