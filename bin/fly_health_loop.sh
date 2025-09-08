#!/usr/bin/env bash
# bin/fly_health_loop.sh – Enterprise-grade health monitoring for AiCan Fly App
# Implements Google SRE, AWS Well-Architected, and Microsoft DevSecOps best practices

set -euo pipefail

# Configuration with enterprise defaults
HEALTH_INTERVAL="${HEALTH_INTERVAL:-30}"  # 30s for user-facing app (more frequent than DevApp)
MAX_RESTART_ATTEMPTS="${MAX_RESTART_ATTEMPTS:-5}"
RESTART_COOLDOWN="${RESTART_COOLDOWN:-180}"  # 3 minutes for Fly app
FLY_PORT="${FLY_PORT:-3007}"
HEALTH_ENDPOINT="${HEALTH_ENDPOINT:-/health}"
NOTION_MCP_TOKEN="${NOTION_MCP_TOKEN:-}"
NOTION_DB_ID="${NOTION_DB_ID:-}"

# GPS Context for Fly App
export GPS_CONTEXT="${GPS_CONTEXT:-AICAN_FLY}"
export AICAN_SESSION_ID="${AICAN_SESSION_ID:-AICAN_FLY_HEALTH_$(date +%s)}"

# Health tracking state files
mkdir -p logs ~/.aican_sessions
RESTART_ATTEMPTS_FILE="logs/fly_restart_attempts.log"
LAST_RESTART_FILE="logs/fly_last_restart.timestamp"
METRICS_FILE="logs/fly_health_metrics.json"

# Enterprise-grade logging function
log_to_notion() {
  local level="$1"
  local message="$2"
  local service_name="${3:-Fly App}"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  # Structured GPS logging with CRM-grade traceability
  echo "$ts FLY_HEALTH $level $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT SERVICE=$service_name MESSAGE=\"$message\"" \
    >> ~/.aican_sessions/enhanced.log

  # Console output with enterprise formatting
  case "$level" in
    "CRITICAL") echo "🚨 [$ts] CRITICAL: $service_name - $message" ;;
    "ERROR")    echo "❌ [$ts] ERROR: $service_name - $message" ;;
    "WARN")     echo "⚠️  [$ts] WARN: $service_name - $message" ;;
    "INFO")     echo "ℹ️  [$ts] INFO: $service_name - $message" ;;
    "SUCCESS")  echo "✅ [$ts] SUCCESS: $service_name - $message" ;;
  esac

  # Golden Path: Enhanced Notion integration for enterprise observability
  if command -v claude >/dev/null 2>&1 && [[ -n "${NOTION_MCP_TOKEN:-}" ]] && [[ -n "${NOTION_DB_ID:-}" ]]; then
    local payload=$(jq -n \
      --arg ts "$ts" \
      --arg level "$level" \
      --arg message "$message" \
      --arg service "$service_name" \
      --arg context "$GPS_CONTEXT" \
      --arg session "$AICAN_SESSION_ID" \
      --arg port "$FLY_PORT" \
      '{
        parent: {database_id: env.NOTION_DB_ID},
        properties: {
          Timestamp: {date: {start: $ts}},
          Status: {select: {name: $level}},
          Service: {select: {name: $service}},
          Details: {rich_text: [{text: {content: $message}}]},
          Context: {rich_text: [{text: {content: $context}}]},
          Session: {rich_text: [{text: {content: $session}}]},
          Port: {number: ($port | tonumber)},
          Environment: {select: {name: (env.NODE_ENV // "development")}},
          Type: {select: {name: "Health Check"}}
        }
      }')

    claude --model="claude-3-sonnet-20240229" --output-format=json \
      --permission-prompt-tool notion <<EOF >/dev/null 2>&1 || true
Log Fly app health event to Notion database:
$payload
EOF
  fi
}

# Advanced health checking with multiple validation layers
check_fly_health() {
  local health_url="http://localhost:${FLY_PORT}${HEALTH_ENDPOINT}"
  local response_time_threshold=2000  # 2 seconds max response time

  # Layer 1: Basic connectivity check
  if ! curl -sf --max-time 5 --connect-timeout 3 "$health_url" >/dev/null 2>&1; then
    return 1
  fi

  # Layer 2: Response time validation (SRE SLI/SLO approach)
  local response_time=$(curl -sf -w "%{time_total_ms}" -o /dev/null --max-time 5 "$health_url" 2>/dev/null || echo "999999")
  if (( $(echo "$response_time > $response_time_threshold" | bc -l) )); then
    log_to_notion "WARN" "Slow response time: ${response_time}ms (threshold: ${response_time_threshold}ms)"
    return 1
  fi

  # Layer 3: Health endpoint JSON validation
  local health_response=$(curl -sf --max-time 5 "$health_url" 2>/dev/null || echo "{}")
  local status=$(echo "$health_response" | jq -r '.status // "unknown"' 2>/dev/null || echo "unknown")

  if [[ "$status" != "healthy" && "$status" != "ok" ]]; then
    log_to_notion "ERROR" "Health endpoint returned status: $status"
    return 1
  fi

  # Record successful health metrics
  record_health_metrics "$response_time" "healthy"
  return 0
}

# CRM-grade metrics collection
record_health_metrics() {
  local response_time="$1"
  local status="$2"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  local metrics=$(jq -n \
    --arg timestamp "$ts" \
    --arg response_time "$response_time" \
    --arg status "$status" \
    --arg port "$FLY_PORT" \
    '{
      timestamp: $timestamp,
      response_time_ms: ($response_time | tonumber),
      status: $status,
      port: ($port | tonumber),
      session_id: env.AICAN_SESSION_ID
    }')

  echo "$metrics" >> "$METRICS_FILE"

  # Keep only last 1000 metrics (rolling window)
  tail -n 1000 "$METRICS_FILE" > "${METRICS_FILE}.tmp" && mv "${METRICS_FILE}.tmp" "$METRICS_FILE"
}

# Enterprise restart management with circuit breaker pattern
attempt_restart() {
  local service_name="$1"
  local attempts=$(get_restart_attempts)

  # Circuit breaker: Check if we've exceeded max attempts
  if [[ $attempts -ge $MAX_RESTART_ATTEMPTS ]]; then
    log_to_notion "CRITICAL" "Max restart attempts ($MAX_RESTART_ATTEMPTS) exceeded. Manual intervention required."
    return 1
  fi

  # Rate limiting: Check cooldown period
  if is_restart_cooldown_active; then
    local remaining=$(get_remaining_cooldown)
    log_to_notion "WARN" "Restart blocked by cooldown. ${remaining}s remaining."
    return 1
  fi

  log_to_notion "INFO" "Attempting restart (attempt $((attempts + 1))/$MAX_RESTART_ATTEMPTS)"

  # Record restart attempt
  echo "$(date +%s) $service_name attempt_$((attempts + 1))" >> "$RESTART_ATTEMPTS_FILE"
  date +%s > "$LAST_RESTART_FILE"

  # Multiple restart strategies (enterprise resilience)
  local restart_success=false

  # Strategy 1: PM2 restart
  if pm2 restart "$service_name" >/dev/null 2>&1; then
    log_to_notion "SUCCESS" "PM2 restart successful for $service_name"
    restart_success=true
  elif pm2 start --name "$service_name" ./apps/aican-fly/server.js >/dev/null 2>&1; then
    log_to_notion "SUCCESS" "PM2 start successful for $service_name (was not running)"
    restart_success=true
  fi

  # Strategy 2: npm-based restart (fallback)
  if [[ "$restart_success" == false ]]; then
    if cd apps/aican-fly && npm run restart >/dev/null 2>&1; then
      log_to_notion "SUCCESS" "npm restart successful for $service_name"
      restart_success=true
    fi
  fi

  if [[ "$restart_success" == false ]]; then
    log_to_notion "ERROR" "All restart strategies failed for $service_name"
    return 1
  fi

  # Verification: Wait and check if restart was successful
  sleep 10
  if check_fly_health; then
    log_to_notion "SUCCESS" "$service_name is healthy after restart"
    # Clear restart attempts on successful recovery
    rm -f "$RESTART_ATTEMPTS_FILE"
    return 0
  else
    log_to_notion "ERROR" "$service_name failed to become healthy after restart"
    return 1
  fi
}

# Health monitoring loop with enterprise error handling
health_monitoring_loop() {
  log_to_notion "INFO" "Fly app health monitoring started (interval: ${HEALTH_INTERVAL}s)"

  local consecutive_failures=0
  local max_consecutive_failures=3

  while true; do
    # Primary health check
    if check_fly_health; then
      if [[ $consecutive_failures -gt 0 ]]; then
        log_to_notion "SUCCESS" "Fly app recovered after $consecutive_failures failures"
      fi
      consecutive_failures=0
      log_to_notion "SUCCESS" "Fly app is healthy (port $FLY_PORT)"

    else
      consecutive_failures=$((consecutive_failures + 1))
      log_to_notion "ERROR" "Fly app unhealthy (failure #$consecutive_failures)"

      # Enterprise escalation: Restart after consecutive failures
      if [[ $consecutive_failures -ge $max_consecutive_failures ]]; then
        log_to_notion "WARN" "Triggering auto-restart due to $consecutive_failures consecutive failures"
        if attempt_restart "aican-fly"; then
          consecutive_failures=0
        else
          log_to_notion "CRITICAL" "Auto-restart failed. Escalating to operations team."
          # In production: Send to PagerDuty, OpsGenie, etc.
        fi
      fi
    fi

    sleep "$HEALTH_INTERVAL"
  done
}

# Helper functions
get_restart_attempts() {
  [[ -f "$RESTART_ATTEMPTS_FILE" ]] && wc -l < "$RESTART_ATTEMPTS_FILE" || echo "0"
}

is_restart_cooldown_active() {
  if [[ ! -f "$LAST_RESTART_FILE" ]]; then
    return 1  # No cooldown
  fi

  local last_restart=$(cat "$LAST_RESTART_FILE")
  local current_time=$(date +%s)
  local time_diff=$((current_time - last_restart))

  [[ $time_diff -lt $RESTART_COOLDOWN ]]
}

get_remaining_cooldown() {
  if [[ -f "$LAST_RESTART_FILE" ]]; then
    local last_restart=$(cat "$LAST_RESTART_FILE")
    local current_time=$(date +%s)
    local remaining=$((RESTART_COOLDOWN - (current_time - last_restart)))
    echo $((remaining > 0 ? remaining : 0))
  else
    echo "0"
  fi
}

# Signal handlers for graceful shutdown
cleanup() {
  log_to_notion "INFO" "Fly app health monitoring stopped"
  exit 0
}
trap cleanup SIGTERM SIGINT

# CLI interface
case "${1:-start}" in
  start)
    health_monitoring_loop
    ;;
  status)
    echo "🛩️ Fly App Health Status:"
    if check_fly_health; then
      echo "  ✅ Fly App (port $FLY_PORT) - Healthy"
    else
      echo "  ❌ Fly App (port $FLY_PORT) - Unhealthy"
    fi
    echo "📊 Restart Attempts: $(get_restart_attempts)"
    [[ -f "$LAST_RESTART_FILE" ]] && echo "⏰ Last Restart: $(date -d @$(cat "$LAST_RESTART_FILE") 2>/dev/null || echo 'Never')"
    echo "🎯 Response Time SLA: <2000ms"
    ;;
  metrics)
    echo "📊 Fly App Health Metrics (last 10):"
    if [[ -f "$METRICS_FILE" ]]; then
      tail -n 10 "$METRICS_FILE" | jq -r '"\(.timestamp): \(.status) (\(.response_time_ms)ms)"'
    else
      echo "No metrics available"
    fi
    ;;
  reset)
    rm -f "$RESTART_ATTEMPTS_FILE" "$LAST_RESTART_FILE" "$METRICS_FILE"
    log_to_notion "INFO" "Fly app health monitor reset - cleared all tracking data"
    ;;
  help)
    echo "Usage: $0 [start|status|metrics|reset|help]"
    echo ""
    echo "Commands:"
    echo "  start    - Start health monitoring loop (default)"
    echo "  status   - Show current health status"
    echo "  metrics  - Show recent performance metrics"
    echo "  reset    - Reset restart attempts and metrics"
    echo "  help     - Show this help"
    echo ""
    echo "Environment Variables:"
    echo "  HEALTH_INTERVAL      - Seconds between checks (default: 30)"
    echo "  MAX_RESTART_ATTEMPTS - Max restarts before escalation (default: 5)"
    echo "  RESTART_COOLDOWN     - Seconds between restart attempts (default: 180)"
    echo "  FLY_PORT            - Fly app port (default: 3007)"
    echo "  NOTION_MCP_TOKEN    - Notion API token for enterprise logging"
    echo "  NOTION_DB_ID        - Notion database ID for health logs"
    ;;
  *)
    echo "Unknown command: $1"
    echo "Run '$0 help' for usage information"
    exit 1
    ;;
esac
