#!/usr/bin/env bash
set -euo pipefail

log_ts()   { date +"%Y-%m-%d %H:%M:%S"; }
info()     { echo "[INFO]  $(log_ts) $*"; }
warn()     { echo "[WARN]  $(log_ts) $*" >&2; }
error()    { echo "[ERROR] $(log_ts) $*" >&2; }
require()  { command -v "$1" >/dev/null 2>&1 || { error "Missing command: $1"; exit 1; }; }

# MAC: fast TCP listen check using lsof/netstat fallback
port_listening() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then lsof -nPiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1 && return 0; fi
  if command -v netstat >/dev/null 2>&1; then netstat -anp tcp 2>/dev/null | grep "\.$port \\.*LISTEN" >/dev/null && return 0; fi
  return 1
}

http_status() {
  local url="$1"; require curl
  curl -s -o /dev/null -w '%{http_code}' "$url" || echo 000
}

json() { jq -cM "."; }
ensure_dir() { mkdir -p "$1"; }
