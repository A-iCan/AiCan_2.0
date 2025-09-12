#!/usr/bin/env bash
# SRE Readiness Probe - Validates golden signals implementation

set -euo pipefail

readonly TIMEOUT=10
readonly MAX_RETRIES=3

probe_endpoint() {
  local url="$1"
  local expected_status="${2:-200}"
  local retry_count=0
  
  while [[ $retry_count -lt $MAX_RETRIES ]]; do
    if response=$(curl -s -w "%{http_code}" --max-time "$TIMEOUT" "$url" 2>/dev/null); then
      local status_code="${response: -3}"
      local body="${response%???}"
      
      if [[ "$status_code" == "$expected_status" ]]; then
        echo "✅ $url -> $status_code"
        echo "$body"
        return 0
      else
        echo "❌ $url -> $status_code (expected $expected_status)"
      fi
    else
      echo "❌ $url -> TIMEOUT/ERROR"
    fi
    
    ((retry_count++))
    sleep 2
  done
  
  return 1
}

validate_golden_signals() {
  local metrics_url="$1/api/sre/metrics"
  echo "🔍 Validating Golden Signals implementation..."
  
  if ! metrics=$(probe_endpoint "$metrics_url"); then
    echo "❌ Failed to fetch metrics endpoint"
    return 1
  fi
  
  # Check for golden signals in metrics response
  local signals=("latency_ms" "traffic_rps" "errors_per_min" "saturation_pct")
  local missing_signals=()
  
  for signal in "${signals[@]}"; do
    if ! echo "$metrics" | grep -q "$signal"; then
      missing_signals+=("$signal")
    fi
  done
  
  if [[ ${#missing_signals[@]} -gt 0 ]]; then
    echo "❌ Missing golden signals: ${missing_signals[*]}"
    return 1
  fi
  
  echo "✅ All golden signals present"
  return 0
}

main() {
  local base_url="${1:-http://localhost:3000}"
  
  echo "🏥 SRE Readiness Probe - $base_url"
  echo "================================="
  
  # Test SRE endpoints
  local endpoints=("live" "ready" "metrics")
  local failed_endpoints=()
  
  for endpoint in "${endpoints[@]}"; do
    if ! probe_endpoint "$base_url/api/sre/$endpoint" >/dev/null; then
      failed_endpoints+=("$endpoint")
    fi
  done
  
  if [[ ${#failed_endpoints[@]} -gt 0 ]]; then
    echo "❌ Failed SRE endpoints: ${failed_endpoints[*]}"
    exit 1
  fi
  
  # Validate golden signals
  if ! validate_golden_signals "$base_url"; then
    echo "❌ Golden signals validation failed"
    exit 1
  fi
  
  echo "✅ SRE readiness probe PASSED"
}

main "$@"
