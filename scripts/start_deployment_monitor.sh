#!/bin/bash

# Start Deployment Monitor Agent
# Continuously monitors all agent deployments and coordinates with Tu Agent

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AICAN_ROOT="/Users/nguythe/AiCan_2.0"
LOG_FILE="$AICAN_ROOT/logs/monitoring/deployment_monitor.log"

# Create logs directory
mkdir -p "$AICAN_ROOT/logs/monitoring"

echo "🔍 Starting Deployment Monitor Agent..."
echo "📊 Logs: $LOG_FILE"

cd "$AICAN_ROOT" || exit 1

# Start the deployment monitor
PYTHONPATH="$AICAN_ROOT" python3 -m aican.agents.deployment_monitor_agent >> "$LOG_FILE" 2>&1 &

MONITOR_PID=$!

echo "✅ Deployment Monitor Agent started with PID: $MONITOR_PID"
echo "$MONITOR_PID" > "$AICAN_ROOT/data/pids/deployment_monitor.pid"

# Create status file
mkdir -p "$AICAN_ROOT/data/status"
cat > "$AICAN_ROOT/data/status/deployment_monitor.json" << EOF
{
  "service": "deployment_monitor",
  "status": "running",
  "pid": $MONITOR_PID,
  "started_at": "$(date -Iseconds)",
  "log_file": "$LOG_FILE"
}
EOF

echo "🎯 Deployment Monitor is now actively monitoring all agents!"
echo "📋 Status: cat $AICAN_ROOT/data/status/deployment_monitor.json"
echo "📊 Logs: tail -f $LOG_FILE"
