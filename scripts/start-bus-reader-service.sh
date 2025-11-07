#!/bin/bash
# Auto-start Bus Reader Service
# Runs bus reader in background with auto-restart

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BUS_READER="$PROJECT_ROOT/l2-agents/aican-l2-agents/src/agents/bus_reader.py"
PID_FILE="/tmp/bus_reader.pid"
LOG_FILE="/tmp/bus_reader.log"

# Check if already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "Bus reader already running (PID: $OLD_PID)"
        exit 0
    fi
fi

# Start bus reader
echo "Starting Bus Reader Service..."
cd "$PROJECT_ROOT"
nohup python3 "$BUS_READER" >> "$LOG_FILE" 2>&1 &
PID=$!

echo "$PID" > "$PID_FILE"
echo "✅ Bus Reader started (PID: $PID)"
echo "   Log: $LOG_FILE"
echo "   PID: $PID_FILE"
echo ""
echo "To stop: kill \$(cat $PID_FILE)"
echo "To view logs: tail -f $LOG_FILE"
