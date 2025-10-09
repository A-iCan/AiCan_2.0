#!/usr/bin/env bash
# Trinity Deployment Dashboard Launcher
# Starts dashboard in background and monitors until completion

set -Eeuo pipefail

DASHBOARD_SCRIPT="/Users/nguythe/DevAge/s23g/tools/trinity_deployment_dashboard.py"
LOG_FILE="/Users/nguythe/DevAge/s23g/monitoring/deployment_dashboard_$(date +%Y%m%d_%H%M%S).log"
PID_FILE="/Users/nguythe/DevAge/s23g/monitoring/deployment_dashboard.pid"

echo "🚀 Launching Trinity Deployment Dashboard..."
echo "Log: $LOG_FILE"

# Launch dashboard in background
nohup python3 "$DASHBOARD_SCRIPT" > "$LOG_FILE" 2>&1 &
DASHBOARD_PID=$!

# Save PID
echo "$DASHBOARD_PID" > "$PID_FILE"

echo "✅ Dashboard launched (PID: $DASHBOARD_PID)"
echo "📊 View dashboard: tail -f $LOG_FILE"
echo "🛑 Stop dashboard: kill $DASHBOARD_PID"

# Show initial output
sleep 2
echo ""
echo "=== DASHBOARD INITIAL OUTPUT ==="
tail -20 "$LOG_FILE"

echo ""
echo "Dashboard running autonomously. Will auto-terminate after 15 minutes or deployment complete."
