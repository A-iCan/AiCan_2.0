#!/usr/bin/env bash
# bin/enterprise-tmux-manager.sh - Kitchen-Safe Enterprise Tmux Integration
# Integrates tmux automation with AiCan DevApp Platform following Google/AWS/Microsoft patterns
set -euo pipefail

# Enterprise Configuration with GPS Context
export GPS_CONTEXT="${GPS_CONTEXT:-AICAN_DEVAPP_TMUX}"
export AICAN_SESSION_ID="${AICAN_SESSION_ID:-AICAN_TMUX_$(date +%s)}"
TMUX_SESSION_PREFIX="aican-enterprise"
LOG_DIR="$HOME/.aican_sessions/tmux"
METRICS_DIR="$HOME/.aican_sessions/metrics"

# Create required directories
mkdir -p "$LOG_DIR" "$METRICS_DIR" ~/.aican_sessions

# Enterprise logging with GPS compliance
log_enterprise() {
  local level="$1"
  local component="$2"
  local message="$3"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # GPS-compliant structured logging
  echo "$ts ENTERPRISE_TMUX $level $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT COMPONENT=$component MESSAGE=\"$message\"" \
    >> ~/.aican_sessions/enhanced.log

  # Console with enterprise formatting
  case "$level" in
    "CRITICAL") echo "🚨 [$ts] CRITICAL: $component - $message" ;;
    "ERROR")    echo "❌ [$ts] ERROR: $component - $message" ;;
    "WARN")     echo "⚠️  [$ts] WARN: $component - $message" ;;
    "INFO")     echo "ℹ️  [$ts] INFO: $component - $message" ;;
    "SUCCESS")  echo "✅ [$ts] SUCCESS: $component - $message" ;;
  esac
}

# Kitchen-safe session management with collision avoidance
create_safe_session() {
  local session_type="$1"
  local command="$2"
  local session_name="${TMUX_SESSION_PREFIX}-${session_type}"

  # Safety check: Prevent session collision
  if tmux has-session -t "$session_name" 2>/dev/null; then
    local existing_pids=$(tmux list-panes -t "$session_name" -F '#{pane_pid}' 2>/dev/null || echo "")
    log_enterprise "WARN" "SESSION_MANAGER" "Session $session_name already exists with PIDs: $existing_pids"

    # Kitchen-safe: Ask session to gracefully shutdown instead of forcing
    tmux send-keys -t "$session_name" C-c 'exit' Enter 2>/dev/null || true
    sleep 2

    if tmux has-session -t "$session_name" 2>/dev/null; then
      log_enterprise "ERROR" "SESSION_MANAGER" "Session $session_name failed to shutdown gracefully. Manual intervention required."
      return 1
    fi
  fi

  # Create session with enterprise security
  tmux new-session -d -s "$session_name" -c "$PWD" \
    "exec $command 2>&1 | tee $LOG_DIR/${session_type}-$(date +%Y%m%d-%H%M%S).log"

  # Configure enterprise session settings
  tmux set-option -t "$session_name" status-left "[SECURE:$session_type]"
  tmux set-option -t "$session_name" status-interval 5
  tmux set-option -t "$session_name" monitor-activity on
  tmux set-option -t "$session_name" visual-activity off  # Prevent spam

  log_enterprise "SUCCESS" "SESSION_MANAGER" "Created secure session: $session_name"
  return 0
}

# Health monitoring integration with DevApp platform
monitor_session_health() {
  local session_type="$1"
  local session_name="${TMUX_SESSION_PREFIX}-${session_type}"

  # Background health monitoring
  (
    local health_file="$METRICS_DIR/${session_type}-health.json"
    local start_time=$(date +%s)

    while tmux has-session -t "$session_name" 2>/dev/null; do
      local current_time=$(date +%s)
      local uptime=$((current_time - start_time))
      local pane_content=$(tmux capture-pane -t "$session_name" -p 2>/dev/null || echo "")

      # Health metrics collection
      local health_status="healthy"
      local error_count=0

      # Error detection patterns
      if echo "$pane_content" | grep -iq "error\|failed\|exception\|crash" 2>/dev/null; then
        error_count=$(echo "$pane_content" | grep -ci "error\|failed\|exception" || echo "0")
        health_status="degraded"

        if [[ $error_count -gt 5 ]]; then
          health_status="unhealthy"
        fi
      fi

      # Success pattern detection
      local success_indicators=0
      if echo "$pane_content" | grep -iq "✅\|success\|completed\|healthy" 2>/dev/null; then
        success_indicators=$(echo "$pane_content" | grep -ci "✅\|success\|completed" || echo "0")
      fi

      # Create health metrics JSON
      local health_metrics=$(jq -n \
        --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
        --arg session "$session_type" \
        --arg status "$health_status" \
        --arg uptime "$uptime" \
        --arg errors "$error_count" \
        --arg successes "$success_indicators" \
        --arg context "$GPS_CONTEXT" \
        --arg session_id "$AICAN_SESSION_ID" \
        '{
          timestamp: $timestamp,
          session: $session,
          status: $status,
          uptime_seconds: ($uptime | tonumber),
          error_count: ($errors | tonumber),
          success_count: ($successes | tonumber),
          context: $context,
          session_id: $session_id
        }')

      echo "$health_metrics" >> "$health_file"

      # Alert on health degradation
      if [[ "$health_status" == "unhealthy" ]]; then
        log_enterprise "CRITICAL" "HEALTH_MONITOR" "Session $session_type is unhealthy (errors: $error_count)"
      elif [[ "$health_status" == "degraded" ]]; then
        log_enterprise "WARN" "HEALTH_MONITOR" "Session $session_type is degraded (errors: $error_count)"
      fi

      sleep 30  # Monitor every 30 seconds
    done

    log_enterprise "INFO" "HEALTH_MONITOR" "Health monitoring stopped for $session_type"
  ) &

  local monitor_pid=$!
  echo "$monitor_pid" > "$METRICS_DIR/${session_type}-monitor.pid"
  log_enterprise "INFO" "HEALTH_MONITOR" "Started health monitoring for $session_type (PID: $monitor_pid)"
}

# DevApp Platform Integration
integrate_with_devapp() {
  log_enterprise "INFO" "DEVAPP_INTEGRATION" "Integrating tmux with DevApp platform services"

  # Start DevApp Platform services with tmux integration
  local devapp_services=(
    "story-layer:cd apps/story-layer && npm run dev"
    "devapp:cd apps/devapp && npm run dev"
    "platform-api:cd platform && node internal-developer-platform.js"
    "golden-paths:cd platform && node golden-paths-engine.js"
  )

  for service_def in "${devapp_services[@]}"; do
    local service_name="${service_def%%:*}"
    local service_command="${service_def#*:}"

    log_enterprise "INFO" "DEVAPP_INTEGRATION" "Starting DevApp service: $service_name"

    if create_safe_session "devapp-$service_name" "$service_command"; then
      monitor_session_health "devapp-$service_name"
      log_enterprise "SUCCESS" "DEVAPP_INTEGRATION" "DevApp service started: $service_name"
    else
      log_enterprise "ERROR" "DEVAPP_INTEGRATION" "Failed to start DevApp service: $service_name"
    fi
  done

  # Start health monitoring for DevApp platform
  if create_safe_session "devapp-health" "./bin/devapp_health_loop.sh"; then
    log_enterprise "SUCCESS" "DEVAPP_INTEGRATION" "DevApp health monitoring started"
  fi
}

# Fly App Integration
integrate_with_fly() {
  log_enterprise "INFO" "FLY_INTEGRATION" "Integrating tmux with Fly app services"

  # Start Fly app with separate context
  if create_safe_session "fly-app" "cd apps/aican-fly && FLY_PORT=3007 npm run dev"; then
    monitor_session_health "fly-app"
    log_enterprise "SUCCESS" "FLY_INTEGRATION" "Fly app started on port 3007"
  else
    log_enterprise "ERROR" "FLY_INTEGRATION" "Failed to start Fly app"
  fi

  # Start Fly health monitoring
  if create_safe_session "fly-health" "FLY_PORT=3007 ./bin/fly_health_loop.sh"; then
    log_enterprise "SUCCESS" "FLY_INTEGRATION" "Fly health monitoring started"
  fi
}

# Enterprise metrics collection
collect_enterprise_metrics() {
  local metrics_file="$METRICS_DIR/enterprise-tmux-metrics.json"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # Collect tmux session metrics
  local active_sessions=0
  local total_panes=0
  local session_list=""

  if command -v tmux >/dev/null 2>&1; then
    active_sessions=$(tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" | wc -l || echo "0")
    session_list=$(tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" | cut -d: -f1 | tr '\n' ',' || echo "")

    # Count total panes across all sessions
    for session in $(tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" | cut -d: -f1); do
      local pane_count=$(tmux list-panes -t "$session" 2>/dev/null | wc -l || echo "0")
      total_panes=$((total_panes + pane_count))
    done
  fi

  # Create comprehensive metrics
  local enterprise_metrics=$(jq -n \
    --arg timestamp "$ts" \
    --arg context "$GPS_CONTEXT" \
    --arg session_id "$AICAN_SESSION_ID" \
    --arg active_sessions "$active_sessions" \
    --arg total_panes "$total_panes" \
    --arg session_list "${session_list%,}" \
    '{
      timestamp: $timestamp,
      context: $context,
      session_id: $session_id,
      tmux: {
        active_sessions: ($active_sessions | tonumber),
        total_panes: ($total_panes | tonumber),
        session_list: $session_list
      },
      platform: {
        devapp_integrated: true,
        fly_integrated: true,
        health_monitoring: true,
        enterprise_logging: true
      }
    }')

  echo "$enterprise_metrics" >> "$metrics_file"
  log_enterprise "INFO" "METRICS" "Enterprise metrics collected - Sessions: $active_sessions, Panes: $total_panes"
}

# Kitchen-safe shutdown
safe_shutdown() {
  log_enterprise "INFO" "SHUTDOWN" "Initiating kitchen-safe tmux shutdown"

  # Gracefully shutdown all enterprise sessions
  for session in $(tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" | cut -d: -f1); do
    log_enterprise "INFO" "SHUTDOWN" "Gracefully shutting down session: $session"

    # Send graceful shutdown signal
    tmux send-keys -t "$session" C-c 2>/dev/null || true
    sleep 1
    tmux send-keys -t "$session" 'exit' Enter 2>/dev/null || true
    sleep 2

    # Force kill if still running
    if tmux has-session -t "$session" 2>/dev/null; then
      tmux kill-session -t "$session" 2>/dev/null || true
      log_enterprise "WARN" "SHUTDOWN" "Force killed session: $session"
    else
      log_enterprise "SUCCESS" "SHUTDOWN" "Gracefully shutdown session: $session"
    fi
  done

  # Stop health monitors
  for pid_file in "$METRICS_DIR"/*-monitor.pid; do
    if [[ -f "$pid_file" ]]; then
      local pid=$(cat "$pid_file" 2>/dev/null || echo "")
      if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        log_enterprise "INFO" "SHUTDOWN" "Stopped health monitor: $pid"
      fi
      rm -f "$pid_file"
    fi
  done

  log_enterprise "SUCCESS" "SHUTDOWN" "Kitchen-safe tmux shutdown completed"
}

# Signal handlers
trap safe_shutdown SIGTERM SIGINT

# Main execution
main() {
  log_enterprise "INFO" "STARTUP" "Starting Enterprise Tmux Manager"

  case "${1:-start}" in
    start)
      log_enterprise "INFO" "STARTUP" "Initializing enterprise tmux integration"
      integrate_with_devapp
      integrate_with_fly
      collect_enterprise_metrics

      echo ""
      echo "🎯 ENTERPRISE TMUX INTEGRATION ACTIVE"
      echo "====================================="
      echo "📊 Active Sessions:"
      tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" || echo "  No enterprise sessions"
      echo ""
      echo "🎯 Session Management:"
      echo "  • List sessions: tmux list-sessions | grep $TMUX_SESSION_PREFIX"
      echo "  • Attach to DevApp: tmux attach -t $TMUX_SESSION_PREFIX-devapp-story-layer"
      echo "  • Attach to Fly: tmux attach -t $TMUX_SESSION_PREFIX-fly-app"
      echo "  • View logs: tail -f ~/.aican_sessions/enhanced.log"
      echo "  • Metrics: $0 metrics"
      echo "  • Safe shutdown: $0 stop"
      echo ""
      log_enterprise "SUCCESS" "STARTUP" "Enterprise Tmux Manager initialized"
      ;;

    stop)
      safe_shutdown
      ;;

    status)
      echo "📊 Enterprise Tmux Status"
      echo "========================"
      echo "Active Sessions:"
      tmux list-sessions 2>/dev/null | grep "$TMUX_SESSION_PREFIX" || echo "  No enterprise sessions"
      echo ""
      echo "Health Monitors:"
      ls -la "$METRICS_DIR"/*-monitor.pid 2>/dev/null | wc -l | xargs echo "  Active monitors:"
      ;;

    metrics)
      collect_enterprise_metrics
      echo "📊 Latest Enterprise Metrics:"
      tail -1 "$METRICS_DIR/enterprise-tmux-metrics.json" 2>/dev/null | jq . || echo "No metrics available"
      ;;

    help|*)
      cat << 'EOF'
Enterprise Tmux Manager - Kitchen-Safe DevApp Integration
========================================================

Usage: $0 [start|stop|status|metrics|help]

Commands:
  start   - Initialize enterprise tmux integration with DevApp and Fly
  stop    - Kitchen-safe shutdown of all enterprise sessions
  status  - Show current session status
  metrics - Display enterprise metrics
  help    - Show this help

Features:
✓ Kitchen-safe session management (no lockouts)
✓ Enterprise health monitoring
✓ GPS-compliant structured logging
✓ DevApp platform integration
✓ Fly app integration with separate context
✓ Comprehensive metrics collection
✓ Graceful shutdown handling

EOF
      ;;
  esac
}

# Execute main function
main "$@"
