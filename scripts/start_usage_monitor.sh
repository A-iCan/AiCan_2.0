#!/bin/bash

# Start Usage Limit Monitor
# Dynamically monitors usage limits and restarts agents when limits reset

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AICAN_ROOT="/Users/nguythe/AiCan_2.0"
LOG_FILE="$AICAN_ROOT/logs/monitoring/usage_limit_monitor.log"

# Create logs directory
mkdir -p "$AICAN_ROOT/logs/monitoring"

echo "🔍 Starting Usage Limit Monitor..."
echo "📊 This monitor will:"
echo "   - Detect when usage limits are reached"
echo "   - Learn your actual reset patterns"
echo "   - Automatically restart agents when limits reset"
echo "📋 Logs: $LOG_FILE"

cd "$AICAN_ROOT" || exit 1

# Stop any existing usage monitor
pkill -f "usage_limit_monitor" 2>/dev/null

# Start the usage limit monitor
PYTHONPATH="$AICAN_ROOT" python3 -m aican.agents.usage_limit_monitor >> "$LOG_FILE" 2>&1 &

MONITOR_PID=$!

echo "✅ Usage Limit Monitor started with PID: $MONITOR_PID"

# Save PID
mkdir -p "$AICAN_ROOT/data/pids"
echo "$MONITOR_PID" > "$AICAN_ROOT/data/pids/usage_monitor.pid"

# Create status file
mkdir -p "$AICAN_ROOT/data/status"
cat > "$AICAN_ROOT/data/status/usage_monitor.json" << EOF
{
  "service": "usage_limit_monitor",
  "status": "running",
  "pid": $MONITOR_PID,
  "started_at": "$(date -Iseconds)",
  "log_file": "$LOG_FILE",
  "features": [
    "Dynamic limit detection",
    "Adaptive reset timing",
    "Automatic agent restart",
    "Pattern learning"
  ]
}
EOF

echo ""
echo "🎯 Usage Limit Monitor is now actively monitoring!"
echo ""
echo "Commands:"
echo "  📊 Status: cat $AICAN_ROOT/data/status/usage_monitor.json"
echo "  📋 Logs: tail -f $LOG_FILE"
echo "  🔍 Check: ps -p $MONITOR_PID"
