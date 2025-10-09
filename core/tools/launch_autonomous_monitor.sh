#!/usr/bin/env bash
# Launch autonomous monitor in background - NO user input required
# Design: Fire-and-forget, monitor runs continuously

set -euo pipefail

MONITOR_SCRIPT="$HOME/DevAge/s23g/tools/autonomous_monitor.py"
MONITOR_LOG="$HOME/DevAge/s23g/monitoring/autonomous_monitor_output.log"
PID_FILE="$HOME/DevAge/s23g/monitoring/autonomous_monitor.pid"

mkdir -p "$(dirname "$MONITOR_LOG")"
mkdir -p "$(dirname "$PID_FILE")"

# Check if already running
if [ -f "$PID_FILE" ]; then
  old_pid=$(cat "$PID_FILE")
  if kill -0 "$old_pid" 2>/dev/null; then
    echo "✅ Autonomous monitor already running (PID: $old_pid)"
    exit 0
  else
    echo "🧹 Cleaning stale PID file"
    rm -f "$PID_FILE"
  fi
fi

# Launch in background, detached
nohup python3 "$MONITOR_SCRIPT" > "$MONITOR_LOG" 2>&1 &
monitor_pid=$!

# Save PID
echo "$monitor_pid" > "$PID_FILE"

echo "✅ Autonomous monitor launched (PID: $monitor_pid)"
echo "   Log: tail -f $MONITOR_LOG"
echo "   Heartbeat: ~/DevAge/s23g/outcome_locks/AUTONOMOUS_MONITOR_HEARTBEAT.json"
echo "   Stop: kill $monitor_pid"
