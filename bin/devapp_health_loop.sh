#!/usr/bin/env bash
# bin/devapp_health_loop.sh - Enterprise-grade health monitoring with auto-recovery
set -euo pipefail

# Configuration
HEALTH_INTERVAL="${HEALTH_INTERVAL:-60}"  # seconds between checks
MAX_RESTART_ATTEMPTS="${MAX_RESTART_ATTEMPTS:-3}"
RESTART_COOLDOWN="${RESTART_COOLDOWN:-300}"  # 5 minutes between restart attempts
NOTION_MCP_TOKEN="${NOTION_MCP_TOKEN:-}"
NOTION_DB_ID="${NOTION_DB_ID:-}"

# GPS Context for DevApp Platform
export GPS_CONTEXT="${GPS_CONTEXT:-AICAN_DEVAPP}"
export AICAN_SESSION_ID="${AICAN_SESSION_ID:-AICAN_HEALTH_$(date +%s)}"

# Ensure logs directory
mkdir -p logs ~/.aican_sessions

# Health tracking state
RESTART_ATTEMPTS_FILE="logs/restart_attempts.log"
LAST_RESTART_FILE="logs/last_restart.timestamp"

log_event() {
  local severity="$1"
  local status="$2"
  local detail="$3"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # GPS logging
  echo "$ts DEVAPP_HEALTH $severity $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT STATUS=$status DETAIL=$detail" \
    >> ~/.aican_sessions/enhanced.log

  # Console output with color coding
  case "$severity" in
    "ERROR")   echo "🚨 [$ts] ERROR: $status - $detail" ;;
    "WARN")    echo "⚠️  [$ts] WARN: $status - $detail" ;;
    "INFO")    echo "ℹ️  [$ts] INFO: $status - $detail" ;;
    "SUCCESS") echo "✅ [$ts] SUCCESS: $status - $detail" ;;
  esac

  # Notion integration if configured
  if [[ -n "$NOTION_MCP_TOKEN" && -n "$NOTION_DB_ID" ]]; then
    log_to_notion "$ts" "$severity" "$status" "$detail"
  fi
}

log_to_notion() {
  local level="$1"
  local message="$2"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # Enhanced GPS logging with enterprise structure
  echo "$ts DEVAPP_HEALTH $level $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT MESSAGE=\"$message\"" \
    >> ~/.aican_sessions/enhanced.log

  # Golden Path: Structured Notion payload for enterprise observability
  local payload=$(jq -n \
    --arg ts "$ts" \
    --arg level "$level" \
    --arg message "$message" \
    --arg context "$GPS_CONTEXT" \
    --arg session "$AICAN_SESSION_ID" \
    '{
      parent: {database_id: env.NOTION_DB_ID},
      properties: {
        Timestamp: {date: {start: $ts}},
        Status: {select: {name: $level}},
        Details: {rich_text: [{text: {content: $message}}]},
        Context: {rich_text: [{text: {content: $context}}]},
        Session: {rich_text: [{text: {content: $session}}]},
        Service: {select: {name: "DevApp Platform"}},
        Environment: {select: {name: env.NODE_ENV}}
      }
    }')

  # Use Claude Code CLI for enterprise-grade Notion integration
  if command -v claude >/dev/null 2>&1 && [[ -n "${NOTION_MCP_TOKEN:-}" ]]; then
    claude --model="claude-3-sonnet-20240229" --output-format=json \
      --permission-prompt-tool notion <<EOF
Log DevApp health event to Notion database:
$payload
EOF
  fi
}

check_service_health() {
  local service_name="$1"
  local port="$2"
  local health_endpoint="http://localhost:$port/health"

  if curl -sf --max-time 10 "$health_endpoint" >/dev/null 2>&1; then
    return 0  # healthy
  else
    return 1  # unhealthy
  fi
}

get_restart_attempts() {
  [[ -f "$RESTART_ATTEMPTS_FILE" ]] && cat "$RESTART_ATTEMPTS_FILE" | wc -l || echo "0"
}

is_restart_cooldown_active() {
  if [[ ! -f "$LAST_RESTART_FILE" ]]; then
    return 1  # no cooldown, can restart
  fi

  local last_restart=$(cat "$LAST_RESTART_FILE")
  local current_time=$(date +%s)
  local time_diff=$((current_time - last_restart))

  [[ $time_diff -lt $RESTART_COOLDOWN ]]
}

restart_service() {
  local service_name="$1"
  local attempts=$(get_restart_attempts)

  if [[ $attempts -ge $MAX_RESTART_ATTEMPTS ]]; then
    log_event "ERROR" "Max Restarts Exceeded" "Service $service_name exceeded $MAX_RESTART_ATTEMPTS restart attempts"
    return 1
  fi

  if is_restart_cooldown_active; then
    log_event "WARN" "Restart Cooldown Active" "Service $service_name restart blocked by cooldown period"
    return 1
  fi

  log_event "INFO" "Restarting Service" "Attempting to restart $service_name (attempt $((attempts + 1))/$MAX_RESTART_ATTEMPTS)"

  # Record restart attempt
  echo "$(date +%s) $service_name" >> "$RESTART_ATTEMPTS_FILE"
  date +%s > "$LAST_RESTART_FILE"

  # Attempt PM2 restart
  if pm2 restart "$service_name" >/dev/null 2>&1; then
    log_event "SUCCESS" "Service Restarted" "Successfully restarted $service_name via PM2"

    # Wait and verify restart
    sleep 5
    local port
    case "$service_name" in
      "story-layer") port="4001" ;;
      "devapp") port="3001" ;;
      *) port="3000" ;;
    esac

    if check_service_health "$service_name" "$port"; then
      log_event "SUCCESS" "Service Healthy" "$service_name is healthy after restart"
      # Clear restart attempts on successful recovery
      rm -f "$RESTART_ATTEMPTS_FILE"
      return 0
    else
      log_event "ERROR" "Restart Failed" "$service_name failed to become healthy after restart"
      return 1
    fi
  else
    log_event "ERROR" "PM2 Restart Failed" "Failed to restart $service_name via PM2"
    return 1
  fi
}

health_check_loop() {
  log_event "INFO" "Health Loop Started" "DevApp health monitoring started (interval: ${HEALTH_INTERVAL}s)"

  while true; do
    local overall_health="HEALTHY"

    # Check Story Layer (port 4001)
    if check_service_health "story-layer" "4001"; then
      log_event "INFO" "Story Layer Healthy" "Service responding on port 4001"
    else
      log_event "ERROR" "Story Layer Unhealthy" "Service not responding on port 4001"
      overall_health="UNHEALTHY"
      restart_service "story-layer" || true
    fi

    # Check DevApp (port 3001)
    if check_service_health "devapp" "3001"; then
      log_event "INFO" "DevApp Healthy" "Service responding on port 3001"
    else
      log_event "ERROR" "DevApp Unhealthy" "Service not responding on port 3001"
      overall_health="UNHEALTHY"
      restart_service "devapp" || true
    fi

    # Overall health status
    if [[ "$overall_health" == "HEALTHY" ]]; then
      log_event "SUCCESS" "Platform Healthy" "All DevApp services are operational"
    else
      log_event "ERROR" "Platform Unhealthy" "One or more DevApp services are down"
    fi

    sleep "$HEALTH_INTERVAL"
  done
}

# Signal handlers for graceful shutdown
cleanup() {
  log_event "INFO" "Health Loop Stopped" "DevApp health monitoring stopped"
  exit 0
}

trap cleanup SIGTERM SIGINT

# Main execution
case "${1:-start}" in
  start)
    health_check_loop
    ;;
  status)
    echo "🔍 DevApp Health Status:"
    check_service_health "story-layer" "4001" && echo "  ✅ Story Layer (4001) - Healthy" || echo "  ❌ Story Layer (4001) - Unhealthy"
    check_service_health "devapp" "3001" && echo "  ✅ DevApp (3001) - Healthy" || echo "  ❌ DevApp (3001) - Unhealthy"
    echo "📊 Restart Attempts: $(get_restart_attempts)"
    [[ -f "$LAST_RESTART_FILE" ]] && echo "⏰ Last Restart: $(date -d @$(cat $LAST_RESTART_FILE) 2>/dev/null || echo 'Never')"
    ;;
  reset)
    rm -f "$RESTART_ATTEMPTS_FILE" "$LAST_RESTART_FILE"
    log_event "INFO" "Health Monitor Reset" "Cleared restart attempts and cooldown"
    ;;
  help)
    echo "Usage: $0 [start|status|reset|help]"
    echo ""
    echo "Commands:"
    echo "  start   - Start health monitoring loop (default)"
    echo "  status  - Show current health status"
    echo "  reset   - Reset restart attempts and cooldown"
    echo "  help    - Show this help"
    echo ""
    echo "Environment Variables:"
    echo "  HEALTH_INTERVAL         - Seconds between checks (default: 60)"
    echo "  MAX_RESTART_ATTEMPTS    - Max restarts before giving up (default: 3)"
    echo "  RESTART_COOLDOWN        - Seconds between restart attempts (default: 300)"
    echo "  NOTION_MCP_TOKEN        - Notion API token for logging"
    echo "  NOTION_DB_ID           - Notion database ID for health logs"
    ;;
  *)
    echo "Unknown command: $1"
    echo "Run '$0 help' for usage information"
    exit 1
    ;;
esac
