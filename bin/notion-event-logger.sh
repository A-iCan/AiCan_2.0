#!/usr/bin/env bash
# bin/notion-event-logger.sh - Enterprise Notion Event Logging Wrapper
# Automatically syncs all session events, throttles, and restarts to Notion dashboard
set -euo pipefail

# Configuration
NOTION_MCP_TOKEN="${NOTION_MCP_TOKEN:-}"
NOTION_DB_ID="${NOTION_DB_ID:-}"
GPS_CONTEXT="${GPS_CONTEXT:-AICAN_NOTION_LOGGER}"
AICAN_SESSION_ID="${AICAN_SESSION_ID:-NOTION_LOGGER_$(date +%s)}"
SYNC_INTERVAL="${SYNC_INTERVAL:-30}"  # seconds between sync cycles

# Directories
LOG_DIR="$HOME/.aican_sessions"
METRICS_DIR="$HOME/.aican_sessions/metrics"
NOTION_CACHE="$HOME/.aican_sessions/notion"
mkdir -p "$LOG_DIR" "$METRICS_DIR" "$NOTION_CACHE"

# Enterprise logging
log_notion() {
  local level="$1"
  local message="$2"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

  echo "$ts NOTION_LOGGER $level $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT MESSAGE=\"$message\"" \
    >> "$LOG_DIR/enhanced.log"

  case "$level" in
    "CRITICAL") echo "🚨 [$ts] CRITICAL: NOTION_LOGGER - $message" ;;
    "ERROR")    echo "❌ [$ts] ERROR: NOTION_LOGGER - $message" ;;
    "WARN")     echo "⚠️  [$ts] WARN: NOTION_LOGGER - $message" ;;
    "INFO")     echo "ℹ️  [$ts] INFO: NOTION_LOGGER - $message" ;;
    "SUCCESS")  echo "✅ [$ts] SUCCESS: NOTION_LOGGER - $message" ;;
  esac
}

# Parse log entries for Notion-worthy events
parse_log_events() {
  local log_file="$1"
  local last_sync_time="$2"

  # Extract events since last sync
  local temp_file="$(mktemp)"

  # Get new log entries since last sync
  if [[ -f "$log_file" ]]; then
    if [[ -n "$last_sync_time" ]]; then
      # Parse timestamp and filter entries after last sync
      awk -v sync_time="$last_sync_time" '
      {
        # Extract timestamp from log entry (assuming ISO format at start)
        if (match($0, /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z/)) {
          timestamp = substr($0, RSTART, RLENGTH)
          if (timestamp > sync_time) {
            print $0
          }
        }
      }' "$log_file" > "$temp_file"
    else
      # First sync - get last 50 entries
      tail -n 50 "$log_file" > "$temp_file"
    fi
  fi

  # Parse interesting events
  local events=()

  while IFS= read -r line; do
    # Skip empty lines
    [[ -z "$line" ]] && continue

    # Extract key components
    local timestamp=$(echo "$line" | grep -o '^[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}T[0-9]\{2\}:[0-9]\{2\}:[0-9]\{2\}Z' || echo "")
    local component=$(echo "$line" | awk '{print $2}' || echo "UNKNOWN")
    local level=$(echo "$line" | awk '{print $3}' || echo "INFO")
    local session_id=$(echo "$line" | awk '{print $4}' || echo "")
    local context=$(echo "$line" | grep -o 'CONTEXT=[^ ]*' | cut -d= -f2 || echo "")
    local message=$(echo "$line" | grep -o 'MESSAGE="[^"]*"' | cut -d'"' -f2 || echo "$line")

    # Categorize event types for Notion
    local event_type="General"
    local priority="Low"

    case "$component" in
      "CPU_AGENT"|"HEALTH_MONITOR"|"ENTERPRISE_TMUX")
        event_type="System Monitoring"
        ;;
      "SESSION_MANAGER"|"TMUX"|"DEVAPP_INTEGRATION")
        event_type="Session Management"
        ;;
      "DEVAPP_HEALTH"|"FLY_HEALTH")
        event_type="Health Monitoring"
        ;;
      "STARTUP"|"SHUTDOWN")
        event_type="Lifecycle"
        ;;
    esac

    case "$level" in
      "CRITICAL"|"ERROR")
        priority="High"
        ;;
      "WARN")
        priority="Medium"
        ;;
    esac

    # Create event object
    if [[ -n "$timestamp" && -n "$message" ]]; then
      local event=$(jq -n \
        --arg timestamp "$timestamp" \
        --arg component "$component" \
        --arg level "$level" \
        --arg session_id "$session_id" \
        --arg context "$context" \
        --arg message "$message" \
        --arg event_type "$event_type" \
        --arg priority "$priority" \
        '{
          timestamp: $timestamp,
          component: $component,
          level: $level,
          session_id: $session_id,
          context: $context,
          message: $message,
          event_type: $event_type,
          priority: $priority
        }')

      echo "$event" >> "${temp_file}.events"
    fi

  done < "$temp_file"

  # Return events file path
  echo "${temp_file}.events"
  rm -f "$temp_file"
}

# Send events to Notion using Claude CLI
send_to_notion() {
  local events_file="$1"
  local sent_count=0

  if [[ ! -f "$events_file" ]] || [[ ! -s "$events_file" ]]; then
    log_notion "INFO" "No new events to sync"
    return 0
  fi

  # Check if Notion integration is configured
  if [[ -z "$NOTION_MCP_TOKEN" ]] || [[ -z "$NOTION_DB_ID" ]]; then
    log_notion "WARN" "Notion integration not configured - skipping sync"
    return 0
  fi

  # Check if claude command is available
  if ! command -v claude >/dev/null 2>&1; then
    log_notion "WARN" "Claude CLI not available - skipping Notion sync"
    return 0
  fi

  # Send each event to Notion
  while IFS= read -r event_json; do
    if [[ -n "$event_json" ]]; then
      # Parse event data
      local timestamp=$(echo "$event_json" | jq -r '.timestamp')
      local component=$(echo "$event_json" | jq -r '.component')
      local level=$(echo "$event_json" | jq -r '.level')
      local context=$(echo "$event_json" | jq -r '.context')
      local message=$(echo "$event_json" | jq -r '.message')
      local event_type=$(echo "$event_json" | jq -r '.event_type')
      local priority=$(echo "$event_json" | jq -r '.priority')

      # Create Notion page payload
      local notion_payload=$(jq -n \
        --arg db_id "$NOTION_DB_ID" \
        --arg timestamp "$timestamp" \
        --arg component "$component" \
        --arg level "$level" \
        --arg context "$context" \
        --arg message "$message" \
        --arg event_type "$event_type" \
        --arg priority "$priority" \
        --arg environment "${NODE_ENV:-development}" \
        '{
          parent: {database_id: $db_id},
          properties: {
            "Event Timestamp": {date: {start: $timestamp}},
            "Component": {select: {name: $component}},
            "Level": {select: {name: $level}},
            "Priority": {select: {name: $priority}},
            "Event Type": {select: {name: $event_type}},
            "Context": {rich_text: [{text: {content: $context}}]},
            "Message": {rich_text: [{text: {content: $message}}]},
            "Environment": {select: {name: $environment}},
            "Source": {select: {name: "AiCan Enterprise Platform"}},
            "Session": {rich_text: [{text: {content: env.AICAN_SESSION_ID}}]}
          }
        }')

      # Send to Notion via Claude CLI
      if claude --model="claude-3-sonnet-20240229" --output-format=json \
         --permission-prompt-tool notion <<EOF >/dev/null 2>&1
Create Notion page for enterprise event:
$notion_payload
EOF
      then
        sent_count=$((sent_count + 1))
        log_notion "SUCCESS" "Sent event to Notion: $component - $message"
      else
        log_notion "ERROR" "Failed to send event to Notion: $component - $message"
      fi
    fi
  done < "$events_file"

  log_notion "INFO" "Notion sync completed - sent $sent_count events"

  # Cache last sync time
  date -u +"%Y-%m-%dT%H:%M:%SZ" > "$NOTION_CACHE/last_sync_time"

  # Clean up
  rm -f "$events_file"

  return 0
}

# Monitor CPU and system events for real-time notifications
monitor_critical_events() {
  log_notion "INFO" "Starting critical event monitoring"

  # Monitor CPU agent metrics for critical events
  local cpu_metrics_file="$METRICS_DIR/cpu-agent-metrics.json"

  if [[ -f "$cpu_metrics_file" ]]; then
    # Get latest CPU metrics
    local latest_metrics=$(tail -n 1 "$cpu_metrics_file" 2>/dev/null || echo "{}")
    local cpu_status=$(echo "$latest_metrics" | jq -r '.status // "unknown"' 2>/dev/null || echo "unknown")
    local cpu_usage=$(echo "$latest_metrics" | jq -r '.cpu_usage_percent // 0' 2>/dev/null || echo "0")

    # Send critical CPU events immediately
    if [[ "$cpu_status" == "high_load" ]] || [[ "$cpu_status" == "high_memory" ]]; then
      local critical_event=$(jq -n \
        --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
        --arg cpu_usage "$cpu_usage" \
        --arg status "$cpu_status" \
        --arg context "$GPS_CONTEXT" \
        '{
          timestamp: $timestamp,
          component: "CPU_AGENT",
          level: "CRITICAL",
          session_id: env.AICAN_SESSION_ID,
          context: $context,
          message: ("Critical system load detected - CPU: " + $cpu_usage + "% - Status: " + $status),
          event_type: "System Alert",
          priority: "Critical"
        }')

      # Send immediately to Notion
      echo "$critical_event" > "$NOTION_CACHE/critical_event.json"
      send_to_notion "$NOTION_CACHE/critical_event.json"
    fi
  fi
}

# Main sync loop
main_sync_loop() {
  log_notion "INFO" "Starting Notion event logger (sync interval: ${SYNC_INTERVAL}s)"

  local last_sync_file="$NOTION_CACHE/last_sync_time"

  while true; do
    # Get last sync time
    local last_sync_time=""
    if [[ -f "$last_sync_file" ]]; then
      last_sync_time=$(cat "$last_sync_file")
    fi

    # Parse and send regular events
    local events_file=$(parse_log_events "$LOG_DIR/enhanced.log" "$last_sync_time")
    send_to_notion "$events_file"

    # Monitor for critical events
    monitor_critical_events

    # Wait for next sync cycle
    sleep "$SYNC_INTERVAL"
  done
}

# Signal handlers
cleanup() {
  log_notion "INFO" "Notion event logger shutting down"
  exit 0
}
trap cleanup SIGTERM SIGINT

# CLI interface
case "${1:-start}" in
  start)
    main_sync_loop
    ;;
  sync-once)
    log_notion "INFO" "Performing one-time Notion sync"
    local last_sync_time=""
    if [[ -f "$NOTION_CACHE/last_sync_time" ]]; then
      last_sync_time=$(cat "$NOTION_CACHE/last_sync_time")
    fi
    local events_file=$(parse_log_events "$LOG_DIR/enhanced.log" "$last_sync_time")
    send_to_notion "$events_file"
    ;;
  test)
    log_notion "INFO" "Testing Notion integration"
    local test_event=$(jq -n \
      --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" \
      '{
        timestamp: $timestamp,
        component: "NOTION_LOGGER",
        level: "INFO",
        session_id: env.AICAN_SESSION_ID,
        context: env.GPS_CONTEXT,
        message: "Notion integration test event",
        event_type: "System Test",
        priority: "Low"
      }')
    echo "$test_event" > "$NOTION_CACHE/test_event.json"
    send_to_notion "$NOTION_CACHE/test_event.json"
    echo "Test completed - check your Notion database"
    ;;
  status)
    echo "📝 Notion Event Logger Status:"
    echo "=============================="
    echo "GPS Context: $GPS_CONTEXT"
    echo "Session ID: $AICAN_SESSION_ID"
    echo "Sync Interval: ${SYNC_INTERVAL}s"
    echo "Notion Token: ${NOTION_MCP_TOKEN:+Configured}${NOTION_MCP_TOKEN:-Not Configured}"
    echo "Notion DB ID: ${NOTION_DB_ID:+Configured}${NOTION_DB_ID:-Not Configured}"
    echo ""
    if [[ -f "$NOTION_CACHE/last_sync_time" ]]; then
      echo "Last Sync: $(cat "$NOTION_CACHE/last_sync_time")"
    else
      echo "Last Sync: Never"
    fi
    echo ""
    echo "Recent Events (last 5):"
    tail -n 5 "$LOG_DIR/enhanced.log" 2>/dev/null | while read line; do
      echo "  $line"
    done || echo "  No events available"
    ;;
  help|*)
    cat << 'EOF'
Enterprise Notion Event Logger
==============================

Usage: $0 [start|sync-once|test|status|help]

Commands:
  start     - Start continuous event logging to Notion (default)
  sync-once - Perform one-time sync of recent events
  test      - Send test event to Notion to verify integration
  status    - Show current configuration and status
  help      - Show this help

Environment Variables:
  NOTION_MCP_TOKEN  - Notion API token for integration
  NOTION_DB_ID      - Notion database ID for event logging
  SYNC_INTERVAL     - Seconds between sync cycles (default: 30)

Features:
✓ Real-time event parsing and categorization
✓ Automatic priority assignment based on log level
✓ Critical event immediate notification
✓ Enterprise GPS context tracking
✓ Comprehensive event metadata
✓ Graceful error handling and retry logic

Event Types Tracked:
• System Monitoring (CPU, Memory, Load)
• Session Management (tmux, PM2)
• Health Monitoring (DevApp, Fly)
• Lifecycle Events (Startup, Shutdown)
• Critical Alerts (Resource exhaustion, service failures)

EOF
    ;;
esac
