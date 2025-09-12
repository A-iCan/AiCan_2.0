#!/usr/bin/env bash
# Golden Signals monitoring (Google SRE best practices)
set -euo pipefail
source "$(dirname "$0")/../lib/utils.sh"

# Configuration
APP_DIR="${APP_DIR:-apps/aican-fly}"
PORT="${PORT:-3000}"
METRICS_FILE="${METRICS_FILE:-/tmp/golden_signals.json}"
ALERT_THRESHOLD_P95="${ALERT_THRESHOLD_P95:-2000}" # 2s
ERROR_RATE_THRESHOLD="${ERROR_RATE_THRESHOLD:-5}" # 5%

# Initialize metrics
init_metrics() {
  cat > "$METRICS_FILE" <<EOF
{
  "timestamp": "$(date -Iseconds)",
  "latency": {
    "p50": 0,
    "p95": 0,
    "p99": 0
  },
  "traffic": {
    "requests_per_second": 0,
    "total_requests": 0
  },
  "errors": {
    "error_rate": 0,
    "4xx_count": 0,
    "5xx_count": 0
  },
  "saturation": {
    "cpu_usage": 0,
    "memory_usage": 0,
    "active_connections": 0
  }
}
EOF
}

# Measure latency across critical endpoints
measure_latency() {
  log_info "📊 Measuring latency golden signals..."
  
  local endpoints=(
    "/api/health"
    "/api/arrivals"
    "/api/departures"
  )
  
  local latencies=()
  
  for endpoint in "${endpoints[@]}"; do
    for i in {1..10}; do
      local start_time
      start_time=$(date +%s%3N)
      
      local status_code
      if [[ "$endpoint" == "/api/arrivals" ]]; then
        status_code=$(curl -s -w "%{http_code}" -o /dev/null \
          -X POST "http://localhost:$PORT$endpoint" \
          -H "Content-Type: application/json" \
          -d '{"origin":"LAX","destination":"JFK","arriveByLocal":"2025-12-01T18:00"}' || echo "000")
      else
        status_code=$(curl -s -w "%{http_code}" -o /dev/null "http://localhost:$PORT$endpoint" || echo "000")
      fi
      
      local end_time
      end_time=$(date +%s%3N)
      local latency=$((end_time - start_time))
      
      latencies+=("$latency")
      
      # Track errors
      if [[ "$status_code" -ge 400 ]]; then
        log_warn "⚠️ Error response $status_code from $endpoint"
      fi
    done
  done
  
  # Calculate percentiles
  IFS=$'\n' sorted_latencies=($(printf '%s\n' "${latencies[@]}" | sort -n))
  local count=${#sorted_latencies[@]}
  
  local p50_idx=$((count * 50 / 100))
  local p95_idx=$((count * 95 / 100))
  local p99_idx=$((count * 99 / 100))
  
  local p50=${sorted_latencies[$p50_idx]}
  local p95=${sorted_latencies[$p95_idx]}
  local p99=${sorted_latencies[$p99_idx]}
  
  log_info "📈 Latency P50: ${p50}ms, P95: ${p95}ms, P99: ${p99}ms"
  
  # Alert on high latency
  if [[ "$p95" -gt "$ALERT_THRESHOLD_P95" ]]; then
    log_error "🚨 HIGH LATENCY ALERT: P95 latency ${p95}ms exceeds threshold ${ALERT_THRESHOLD_P95}ms"
    send_alert "high_latency" "P95 latency: ${p95}ms"
  fi
  
  # Update metrics file
  jq --argjson p50 "$p50" --argjson p95 "$p95" --argjson p99 "$p99" \
    '.latency = {"p50": $p50, "p95": $p95, "p99": $p99}' \
    "$METRICS_FILE" > "${METRICS_FILE}.tmp" && mv "${METRICS_FILE}.tmp" "$METRICS_FILE"
}

# Measure traffic patterns
measure_traffic() {
  log_info "🚦 Measuring traffic golden signals..."
  
  # Simulate load testing for traffic measurement
  local start_time
  start_time=$(date +%s)
  
  local total_requests=0
  for i in {1..60}; do # 1 minute test
    curl -s "http://localhost:$PORT/api/health" > /dev/null && ((total_requests++))
    sleep 1
  done
  
  local end_time
  end_time=$(date +%s)
  local duration=$((end_time - start_time))
  local rps=$((total_requests / duration))
  
  log_info "📊 Traffic: $total_requests requests, ${rps} RPS"
  
  # Update metrics
  jq --argjson rps "$rps" --argjson total "$total_requests" \
    '.traffic = {"requests_per_second": $rps, "total_requests": $total}' \
    "$METRICS_FILE" > "${METRICS_FILE}.tmp" && mv "${METRICS_FILE}.tmp" "$METRICS_FILE"
}

# Monitor system saturation
measure_saturation() {
  log_info "⚡ Measuring saturation golden signals..."
  
  # CPU usage
  local cpu_usage
  cpu_usage=$(top -l 1 -n 0 | awk '/CPU usage/ {print $3}' | sed 's/%//')
  
  # Memory usage
  local memory_usage
  memory_usage=$(vm_stat | awk '/Pages free:/ {free=$3} /Pages active:/ {active=$3} /Pages inactive:/ {inactive=$3} END {printf "%.1f", (active+inactive)/(free+active+inactive)*100}')
  
  # Active connections
  local active_connections
  active_connections=$(lsof -i ":$PORT" | wc -l || echo "0")
  
  log_info "💻 CPU: ${cpu_usage}%, Memory: ${memory_usage}%, Connections: $active_connections"
  
  # Update metrics
  jq --argjson cpu "$cpu_usage" --argjson memory "$memory_usage" --argjson connections "$active_connections" \
    '.saturation = {"cpu_usage": $cpu, "memory_usage": $memory, "active_connections": $connections}' \
    "$METRICS_FILE" > "${METRICS_FILE}.tmp" && mv "${METRICS_FILE}.tmp" "$METRICS_FILE"
}

# Send alert to monitoring system
send_alert() {
  local alert_type="$1"
  local message="$2"
  
  log_error "🚨 ALERT [$alert_type]: $message"
  
  # Integration with PagerDuty, Slack, etc.
  if [[ -n "${SLACK_WEBHOOK:-}" ]]; then
    curl -X POST "$SLACK_WEBHOOK" \
      -H 'Content-type: application/json' \
      --data "{
        \"text\": \"🚨 AiCan Fly Alert\nType: $alert_type\nMessage: $message\nTime: $(date)\"
      }" || log_warn "Failed to send Slack alert"
  fi
  
  # Log to centralized monitoring
  echo "{\"timestamp\": \"$(date -Iseconds)\", \"level\": \"ALERT\", \"type\": \"$alert_type\", \"message\": \"$message\"}" >> /var/log/aican-fly/alerts.log
}

# Generate monitoring dashboard data
generate_dashboard() {
  log_info "📊 Generating monitoring dashboard..."
  
  local dashboard_file="/tmp/monitoring_dashboard.json"
  
  cat > "$dashboard_file" <<EOF
{
  "dashboard": {
    "title": "AiCan Fly - Golden Signals",
    "timestamp": "$(date -Iseconds)",
    "panels": [
      {
        "title": "Latency",
        "type": "graph",
        "metrics": $(jq '.latency' "$METRICS_FILE")
      },
      {
        "title": "Traffic",
        "type": "stat",
        "metrics": $(jq '.traffic' "$METRICS_FILE")
      },
      {
        "title": "Errors",
        "type": "alert",
        "metrics": $(jq '.errors' "$METRICS_FILE")
      },
      {
        "title": "Saturation",
        "type": "gauge",
        "metrics": $(jq '.saturation' "$METRICS_FILE")
      }
    ]
  }
}
EOF
  
  log_success "✅ Dashboard generated at $dashboard_file"
}

# Main execution
main() {
  log_info "🔍 Starting Golden Signals monitoring..."
  
  # Ensure metrics directory exists
  mkdir -p "$(dirname "$METRICS_FILE")"
  mkdir -p /var/log/aican-fly
  
  init_metrics
  measure_latency
  measure_traffic
  measure_saturation
  generate_dashboard
  
  log_success "✅ Golden Signals monitoring completed"
  
  # Display summary
  echo "📊 Monitoring Summary:"
  jq -r '.latency | "Latency - P50: \(.p50)ms, P95: \(.p95)ms, P99: \(.p99)ms"' "$METRICS_FILE"
  jq -r '.traffic | "Traffic - RPS: \(.requests_per_second), Total: \(.total_requests)"' "$METRICS_FILE"
  jq -r '.saturation | "Saturation - CPU: \(.cpu_usage)%, Memory: \(.memory_usage)%, Connections: \(.active_connections)"' "$METRICS_FILE"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi