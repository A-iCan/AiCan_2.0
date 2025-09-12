#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/utils.sh"

PORTS=(3007 9004 9010 9014 8899 8080)
ENDPOINTS=("http://localhost:3000/api/health")

main() {
  local failed=0
  for p in "${PORTS[@]}"; do
    if port_listening "$p"; then info "Port $p: LISTENING"; else warn "Port $p: not listening"; failed=1; fi
  done
  for u in "${ENDPOINTS[@]}"; do
    s=$(http_status "$u" || true)
    if [[ "$s" == "200" ]]; then info "Health $u: 200"; else warn "Health $u: $s"; failed=1; fi
  done
  exit $failed
}
main "$@"
