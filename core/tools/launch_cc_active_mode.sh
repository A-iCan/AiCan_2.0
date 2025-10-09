#!/bin/bash
# Launch CC 30-Hour Active Mode in background with logging

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$BASE_DIR/logs"
ACTIVE_MODE_SCRIPT="$SCRIPT_DIR/cc_active_mode_30h.py"
LOG_FILE="$LOG_DIR/cc_active_mode_$(date +%Y%m%d_%H%M%S).log"
PID_FILE="$BASE_DIR/tmp/cc_active_mode.pid"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$BASE_DIR/tmp"

# Check if already running
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "⚠️ CC Active Mode already running (PID: $OLD_PID)"
        echo "   To stop: kill $OLD_PID"
        exit 1
    else
        echo "🔄 Removing stale PID file"
        rm "$PID_FILE"
    fi
fi

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║         Launching CC 30-Hour Active Mode                     ║"
echo "╠══════════════════════════════════════════════════════════════╣"
echo "║  Script:   $ACTIVE_MODE_SCRIPT"
echo "║  Log:      $LOG_FILE"
echo "║  Duration: 30 hours"
echo "║  Mode:     Background daemon"
echo "╚══════════════════════════════════════════════════════════════╝"

# Launch in background
nohup python3 "$ACTIVE_MODE_SCRIPT" > "$LOG_FILE" 2>&1 &
PID=$!

# Save PID
echo "$PID" > "$PID_FILE"

echo ""
echo "✅ CC Active Mode launched successfully"
echo "   PID: $PID"
echo "   Log: $LOG_FILE"
echo ""
echo "📊 Monitor with:"
echo "   tail -f $LOG_FILE"
echo ""
echo "🛑 Stop with:"
echo "   kill $PID"
echo ""
echo "💡 Check status:"
echo "   ps -p $PID"
