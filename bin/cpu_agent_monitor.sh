#!/usr/bin/env bash
# bin/cpu_agent_monitor.sh - Enterprise CPU Monitoring Agent
# Implements Google SRE load-balancing and AWS Well-Architected performance patterns
set -euo pipefail

# Configuration following enterprise patterns
CPU_THRESHOLD_HIGH="${CPU_THRESHOLD_HIGH:-80}"
CPU_THRESHOLD_CRITICAL="${CPU_THRESHOLD_CRITICAL:-90}"
MEMORY_THRESHOLD_HIGH="${MEMORY_THRESHOLD_HIGH:-85}"
SLEEP_INTERVAL="${SLEEP_INTERVAL:-10}"
GPS_CONTEXT="${GPS_CONTEXT:-AICAN_CPU_AGENT}"
AICAN_SESSION_ID="${AICAN_SESSION_ID:-CPU_AGENT_$(date +%s)}"

# Enterprise logging directories
METRICS_DIR="$HOME/.aican_sessions/metrics"
LOG_DIR="$HOME/.aican_sessions/tmux"
mkdir -p "$METRICS_DIR" "$LOG_DIR"

# Service prioritization (Google SRE-style)
CRITICAL_SERVICES=("devapp-main" "fly-app" "devapp-story-layer")
THROTTABLE_SERVICES=("platform-api" "golden-paths-engine" "tmux-integration")
PAUSABLE_SERVICES=("notion-sync" "aicanfly-autoscaler")

# Enterprise logging with GPS compliance
log_enterprise() {
  local level="$1"
  local component="CPU_AGENT"
  local message="$2"
  local action="${3:-}"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # GPS-compliant structured logging
  echo "$ts CPU_AGENT $level $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT COMPONENT=$component ACTION=\"$action\" MESSAGE=\"$message\"" \
    >> ~/.aican_sessions/enhanced.log

  # Console with enterprise formatting
  case "$level" in
    "CRITICAL") echo "🚨 [$ts] CRITICAL: CPU_AGENT - $message" ;;
    "ERROR")    echo "❌ [$ts] ERROR: CPU_AGENT - $message" ;;
    "WARN")     echo "⚠️  [$ts] WARN: CPU_AGENT - $message" ;;
    "INFO")     echo "ℹ️  [$ts] INFO: CPU_AGENT - $message" ;;
    "SUCCESS")  echo "✅ [$ts] SUCCESS: CPU_AGENT - $message" ;;
  esac
}

# Get system metrics with enterprise precision
get_system_metrics() {
  local metrics=()

  # CPU Usage (macOS and Linux compatible)
  if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    cpu_usage=$(top -l 1 | grep "CPU usage" | awk '{print $3}' | tr -d '%' || echo "0")
    memory_usage=$(vm_stat 2>/dev/null | awk 'BEGIN{total=0; used=0} /Pages free:/ {free=$3} /Pages active:/ {active=$3} /Pages inactive:/ {inactive=$3} /Pages speculative:/ {spec=$3} /Pages wired down:/ {wired=$4} END{if(free+active+inactive+spec+wired>0) printf "%.1f", (active+wired)/(free+active+inactive+spec+wired)*100; else print "0"}' || echo "0")
    load_avg=$(uptime | awk -F'load averages:' '{print $2}' | awk '{print $1}' || echo "0")
  else
    # Linux
    cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | tr -d '%us,' || echo "0")
    memory_usage=$(free | grep Mem | awk '{printf "%.1f", $3/$2 * 100.0}' || echo "0")
    load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | tr -d ',' || echo "0")
  fi

  # Validate numeric values
  cpu_usage=$(echo "$cpu_usage" | grep -o '^[0-9]*\.?[0-9]*' | head -1 || echo "0")
  memory_usage=$(echo "$memory_usage" | grep -o '^[0-9]*\.?[0-9]*' | head -1 || echo "0")
  load_avg=$(echo "$load_avg" | grep -o '^[0-9]*\.?[0-9]*' | head -1 || echo "0")

  echo "${cpu_usage:-0} ${memory_usage:-0} ${load_avg:-0}"
}

# PM2 service management with enterprise safety
manage_pm2_service() {
  local service_name="$1"
  local action="$2"  # pause, resume, restart

  # Safety check: Verify service exists
  if ! pm2 list 2>/dev/null | grep -q "$service_name"; then
    log_enterprise "WARN" "PM2 service $service_name not found" "$action"
    return 1
  fi

  case "$action" in
    "pause")
      if pm2 pause "$service_name" >/dev/null 2>&1; then
        log_enterprise "SUCCESS" "Paused PM2 service: $service_name" "PAUSE"
        return 0
      else
        log_enterprise "ERROR" "Failed to pause PM2 service: $service_name" "PAUSE_FAILED"
        return 1
      fi
      ;;
    "resume")
      if pm2 resume "$service_name" >/dev/null 2>&1; then
        log_enterprise "SUCCESS" "Resumed PM2 service: $service_name" "RESUME"
        return 0
      else
        log_enterprise "ERROR" "Failed to resume PM2 service: $service_name" "RESUME_FAILED"
        return 1
      fi
      ;;
    "restart")
      if pm2 restart "$service_name" >/dev/null 2>&1; then
        log_enterprise "SUCCESS" "Restarted PM2 service: $service_name" "RESTART"
        return 0
      else
        log_enterprise "ERROR" "Failed to restart PM2 service: $service_name" "RESTART_FAILED"
        return 1
      fi
      ;;
  esac
}

# Tmux session throttling (kitchen-safe)
throttle_tmux_sessions() {
  local action="$1"  # pause or resume

  # Get enterprise tmux sessions
  local enterprise_sessions=$(tmux list-sessions 2>/dev/null | grep "aican-enterprise" | cut -d: -f1 || echo "")

  for session in $enterprise_sessions; do
    case "$action" in
      "pause")
        # Send pause signal to session (graceful)
        tmux send-keys -t "$session" C-z 2>/dev/null || true
        log_enterprise "INFO" "Sent pause signal to tmux session: $session" "TMUX_PAUSE"
        ;;
      "resume")
        # Send resume signal to session
        tmux send-keys -t "$session" 'fg' Enter 2>/dev/null || true
        log_enterprise "INFO" "Sent resume signal to tmux session: $session" "TMUX_RESUME"
        ;;
    esac
  done
}

# Enterprise load balancing with service prioritization
apply_load_balancing() {
  local cpu_usage="$1"
  local memory_usage="$2"
  local load_avg="$3"

  log_enterprise "INFO" "System metrics - CPU: ${cpu_usage}%, Memory: ${memory_usage}%, Load: ${load_avg}"

  # Convert to integer for comparison (handle decimals)
  local cpu_int=$(echo "$cpu_usage" | cut -d'.' -f1)
  local memory_int=$(echo "$memory_usage" | cut -d'.' -f1)

  # Critical threshold: Emergency measures
  if (( cpu_int > CPU_THRESHOLD_CRITICAL )); then
    log_enterprise "CRITICAL" "CPU at critical level (${cpu_usage}%) - applying emergency throttling" "EMERGENCY_THROTTLE"

    # Pause non-critical services immediately
    for service in "${PAUSABLE_SERVICES[@]}"; do
      manage_pm2_service "$service" "pause" || true
    done

    # Throttle tmux sessions
    throttle_tmux_sessions "pause"

    return 0
  fi

  # High threshold: Gradual throttling (Google SRE pattern)
  if (( cpu_int > CPU_THRESHOLD_HIGH )) || (( memory_int > MEMORY_THRESHOLD_HIGH )); then
    log_enterprise "WARN" "System under high load - CPU: ${cpu_usage}%, Memory: ${memory_usage}%" "HIGH_LOAD_DETECTED"

    # Prioritized throttling: Pause least critical services first
    for service in "${THROTTABLE_SERVICES[@]}"; do
      if pm2 list 2>/dev/null | grep -q "$service.*online"; then
        log_enterprise "INFO" "Throttling service: $service" "THROTTLE"
        manage_pm2_service "$service" "pause" || true
        break  # Only throttle one service at a time for gradual response
      fi
    done

    return 0
  fi

  # Normal load: Resume services if they were paused
  if (( cpu_int < $((CPU_THRESHOLD_HIGH - 10)) )) && (( memory_int < $((MEMORY_THRESHOLD_HIGH - 10)) )); then
    log_enterprise "INFO" "System load normalized - resuming services" "LOAD_NORMALIZED"

    # Resume throttable services
    for service in "${THROTTABLE_SERVICES[@]}" "${PAUSABLE_SERVICES[@]}"; do
      if pm2 list 2>/dev/null | grep -q "$service.*stopped"; then
        log_enterprise "INFO" "Resuming service: $service" "RESUME"
        manage_pm2_service "$service" "resume" || true
      fi
    done

    # Resume tmux sessions
    throttle_tmux_sessions "resume"
  fi
}

# Metrics collection for enterprise observability
collect_metrics() {
  local cpu_usage="$1"
  local memory_usage="$2"
  local load_avg="$3"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # Create comprehensive metrics JSON
  local metrics=$(jq -n \
    --arg timestamp "$ts" \
    --arg cpu "$cpu_usage" \
    --arg memory "$memory_usage" \
    --arg load "$load_avg" \
    --arg context "$GPS_CONTEXT" \
    --arg session_id "$AICAN_SESSION_ID" \
    --arg threshold_cpu "$CPU_THRESHOLD_HIGH" \
    --arg threshold_memory "$MEMORY_THRESHOLD_HIGH" \
    '{
      timestamp: $timestamp,
      cpu_usage_percent: ($cpu | tonumber),
      memory_usage_percent: ($memory | tonumber),
      load_average: ($load | tonumber),
      context: $context,
      session_id: $session_id,
      thresholds: {
        cpu_high: ($threshold_cpu | tonumber),
        memory_high: ($threshold_memory | tonumber)
      },
      status: (
        if (($cpu | tonumber) > ($threshold_cpu | tonumber)) then "high_load"
        elif (($memory | tonumber) > ($threshold_memory | tonumber)) then "high_memory"
        else "normal"
        end
      )
    }')

  echo "$metrics" >> "$METRICS_DIR/cpu-agent-metrics.json"

  # Keep only last 1000 metrics (rolling window)
  tail -n 1000 "$METRICS_DIR/cpu-agent-metrics.json" > "$METRICS_DIR/cpu-agent-metrics.tmp" \
    && mv "$METRICS_DIR/cpu-agent-metrics.tmp" "$METRICS_DIR/cpu-agent-metrics.json"
}

# Health check for critical services
check_critical_services() {
  local unhealthy_services=()

  for service in "${CRITICAL_SERVICES[@]}"; do
    if pm2 list 2>/dev/null | grep -q "$service.*errored\|$service.*stopped"; then
      unhealthy_services+=("$service")
    fi
  done

  if [[ ${#unhealthy_services[@]} -gt 0 ]]; then
    log_enterprise "CRITICAL" "Critical services down: ${unhealthy_services[*]}" "CRITICAL_SERVICE_DOWN"

    # Attempt restart of critical services
    for service in "${unhealthy_services[@]}"; do
      log_enterprise "INFO" "Attempting restart of critical service: $service" "CRITICAL_RESTART"
      manage_pm2_service "$service" "restart" || true
    done
  fi
}

# Signal handlers for graceful shutdown
cleanup() {
  log_enterprise "INFO" "CPU Agent shutting down gracefully" "SHUTDOWN"
  exit 0
}
trap cleanup SIGTERM SIGINT

# Main monitoring loop
main() {
  log_enterprise "INFO" "Enterprise CPU Agent started - Monitoring interval: ${SLEEP_INTERVAL}s" "STARTUP"

  while true; do
    # Get system metrics
    local metrics_data=$(get_system_metrics)
    read -r cpu_usage memory_usage load_avg <<< "$metrics_data"

    # Apply enterprise load balancing
    apply_load_balancing "$cpu_usage" "$memory_usage" "$load_avg"

    # Collect metrics for observability
    collect_metrics "$cpu_usage" "$memory_usage" "$load_avg"

    # Check critical service health
    check_critical_services

    # Wait for next monitoring cycle
    sleep "$SLEEP_INTERVAL"
  done
}

# CLI interface
case "${1:-start}" in
  start)
    main
    ;;
  status)
    echo "📊 CPU Agent Status:"
    echo "==================="
    metrics_data=$(get_system_metrics)
    read -r cpu_usage memory_usage load_avg <<< "$metrics_data"
    echo "CPU Usage: ${cpu_usage}%"
    echo "Memory Usage: ${memory_usage}%"
    echo "Load Average: ${load_avg}"
    echo "Thresholds: CPU=${CPU_THRESHOLD_HIGH}%, Memory=${MEMORY_THRESHOLD_HIGH}%"
    echo ""
    echo "Recent Metrics (last 3):"
    tail -n 3 "$METRICS_DIR/cpu-agent-metrics.json" 2>/dev/null | jq -r '.timestamp + " - CPU: " + (.cpu_usage_percent | tostring) + "%, Status: " + .status' || echo "No metrics available"
    ;;
  metrics)
    echo "📈 CPU Agent Metrics:"
    echo "===================="
    if [[ -f "$METRICS_DIR/cpu-agent-metrics.json" ]]; then
      tail -n 10 "$METRICS_DIR/cpu-agent-metrics.json" | jq .
    else
      echo "No metrics available"
    fi
    ;;
  help|*)
    cat << 'EOF'
Enterprise CPU Agent Monitor
============================

Usage: $0 [start|status|metrics|help]

Commands:
  start   - Start CPU monitoring agent (default)
  status  - Show current system status and thresholds
  metrics - Display recent CPU/memory metrics
  help    - Show this help

Environment Variables:
  CPU_THRESHOLD_HIGH     - High CPU threshold % (default: 80)
  CPU_THRESHOLD_CRITICAL - Critical CPU threshold % (default: 90)
  MEMORY_THRESHOLD_HIGH  - High memory threshold % (default: 85)
  SLEEP_INTERVAL         - Monitoring interval in seconds (default: 10)

Features:
✓ Enterprise load balancing with service prioritization
✓ Google SRE-style gradual throttling
✓ Kitchen-safe tmux session management
✓ GPS-compliant structured logging
✓ Critical service health monitoring
✓ Comprehensive metrics collection

EOF
    ;;
esac
