#!/bin/bash
#
# Cron Failure Alerting System
#
# Purpose: Monitor cron execution and alert on failures
# Authority: SOP v25.2 - Autonomous Agent Operations
# Created: 2025-11-19
#

PROJECT_ROOT="/Users/nguythe/AiCan_2.0"
LOG_FILE="$PROJECT_ROOT/logs/orchestrator-cron.log"
ALERT_FILE="$PROJECT_ROOT/logs/cron_alerts.log"
STATE_FILE="$PROJECT_ROOT/logs/.cron_last_check"

# Expected interval: 5 minutes (300 seconds)
EXPECTED_INTERVAL=300
ALERT_THRESHOLD=420  # 7 minutes (allow 2-minute grace period)

# Create alert log if doesn't exist
touch "$ALERT_FILE"
touch "$STATE_FILE"

# Function: Send alert (can be extended to Discord/Slack/PagerDuty)
send_alert() {
    local message="$1"
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    echo "[$timestamp] ALERT: $message" >> "$ALERT_FILE"
    echo "[$timestamp] ALERT: $message" >&2

    # Future: Add Discord webhook, Slack, or PagerDuty integration
    # curl -X POST "https://discord.com/api/webhooks/..." -d "{\"content\": \"$message\"}"
}

# Check if log file exists
if [ ! -f "$LOG_FILE" ]; then
    send_alert "Cron log file missing: $LOG_FILE"
    exit 1
fi

# Get last execution timestamp from log
LAST_EXECUTION=$(grep "AGENT HEALTH CHECK" "$LOG_FILE" | tail -1 | cut -d',' -f1)

if [ -z "$LAST_EXECUTION" ]; then
    send_alert "No cron executions found in log file"
    exit 1
fi

# Convert to epoch seconds (macOS date format)
LAST_EPOCH=$(date -j -f "%Y-%m-%d %H:%M:%S" "$LAST_EXECUTION" +%s 2>/dev/null)

if [ -z "$LAST_EPOCH" ]; then
    send_alert "Failed to parse last execution timestamp: $LAST_EXECUTION"
    exit 1
fi

# Current time
NOW_EPOCH=$(date +%s)

# Calculate time since last execution
TIME_SINCE=$((NOW_EPOCH - LAST_EPOCH))

# Check if execution is overdue
if [ $TIME_SINCE -gt $ALERT_THRESHOLD ]; then
    send_alert "Cron execution OVERDUE: Last run $TIME_SINCE seconds ago (expected: ${EXPECTED_INTERVAL}s)"
    exit 1
fi

# Success - log heartbeat
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
echo "[$TIMESTAMP] OK: Cron last ran $TIME_SINCE seconds ago" >> "$STATE_FILE"

exit 0
