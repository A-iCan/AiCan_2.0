#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

# Replace these with your real agent launch lines; keep names observable
AGENTS=(
  "devage_agent_research:echo '[agent] research online'; sleep 2"
  "devage_agent_dev:echo '[agent] dev online'; sleep 2"
  "devage_agent_qa:echo '[agent] qa online'; sleep 2"
  "devage_agent_ops:echo '[agent] ops online'; sleep 2"
)

start_all() {
  info "Starting agents (placeholder)"
  for spec in "${AGENTS[@]}"; do
    name="${spec%%:*}"; cmd="${spec#*:}"
    nohup bash -c "$cmd" >/tmp/"$name".log 2>&1 &
    info "launched $name (pid=$!)"
  done
}

