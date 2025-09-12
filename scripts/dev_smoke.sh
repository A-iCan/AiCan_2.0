#!/usr/bin/env bash
# Run local health + arrivals smoke tests and sample Golden Signals
set -euo pipefail
source "$(dirname "$0")/lib/utils.sh"
command_exists jq || { log_error "jq not found. Install with: brew install jq"; exit 1; }
PORT="${PORT:-3000}"
log_info "Testing /api/health..."
curl -fsS "http://localhost:$PORT/api/health" | jq .
log_info "Testing /api/arrivals..."
curl -fsS -X POST "http://localhost:$PORT/api/arrivals" \
  -H "Content-Type: application/json" \
  -d '{"origin":"PDX","destination":"HND","arriveByLocal":"2025-11-03T18:00","prefs":{"minLayoverMins":75}}' \
  | jq .
log_info "Local smoke tests passed."
# Minimal latency sampling (3 calls)
ms=()
for i in {1..3}; do
  t0=$(date +%s%3N)
  curl -fsS -X POST "http://localhost:$PORT/api/arrivals" \
    -H "Content-Type: application/json" \
    -d '{"origin":"PDX","destination":"HND","arriveByLocal":"2025-11-03T18:00"}' \
    > /dev/null || { log_error "Arrival call failed"; exit 1; }
  ms+=($(($(date +%s%3N) - t0)))
done
p95=$(printf '%s\n' "${ms[@]}" | sort -n | tail -n1)
log_info "Minimal latency sample (p95): ${p95}ms"