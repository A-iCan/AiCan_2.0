#!/usr/bin/env bash
# Start Trinity Deployment Dashboard in Background (15-minute window)
# This script launches the dashboard and ensures it runs autonomously

set -Eeuo pipefail

DASHBOARD_SCRIPT="/Users/nguythe/DevAge/s23g/tools/trinity_deployment_dashboard.py"
LOG_DIR="/Users/nguythe/DevAge/s23g/monitoring"
PID_FILE="$LOG_DIR/deployment_dashboard.pid"
LOG_FILE="$LOG_DIR/deployment_dashboard_live.log"

# Check if already running
if [[ -f "$PID_FILE" ]]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "✅ Dashboard already running (PID: $OLD_PID)"
        echo "📊 View live: tail -f $LOG_FILE"
        exit 0
    else
        echo "🗑️  Removing stale PID file"
        rm -f "$PID_FILE"
    fi
fi

echo "🚀 Starting Trinity Deployment Dashboard..."

# Start in background with nohup
nohup python3 -u "$DASHBOARD_SCRIPT" > "$LOG_FILE" 2>&1 &
DASHBOARD_PID=$!

# Save PID
echo "$DASHBOARD_PID" > "$PID_FILE"

echo "✅ Dashboard started (PID: $DASHBOARD_PID)"
echo "📊 Live log: $LOG_FILE"
echo "📈 Status file: $LOG_DIR/deployment_dashboard_live.json"
echo ""
echo "Dashboard will:"
echo "  - Update every 5 seconds"
echo "  - Auto-terminate after 15 minutes"
echo "  - Auto-terminate when deployment completes"
echo ""
echo "🛑 Stop manually: kill $DASHBOARD_PID"
echo ""
echo "View live updates:"
echo "  tail -f $LOG_FILE"
