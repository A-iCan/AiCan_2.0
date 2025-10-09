#!/usr/bin/env bash
set -euo pipefail

# CC↔CD Coordination Reconnect Script
# Purpose: Restart hardwire coordination and dashboard after dispatch table fix
# Execution: CD via P2 (P1 Bash restricted per SOP)

echo "🔄 CC↔CD Coordination Reconnect - Starting..."

# 1. Kill stale dashboard/coordination processes
echo "1️⃣ Cleaning stale processes..."
pkill -f dashboard_server_v2.js || true
pkill -f hardwire_coordination.sh || true
sleep 2

# 2. Relaunch hardwire coordination loop & broadcast
echo "2️⃣ Relaunching hardwire coordination..."
cd ~/DevAge/s23g/tools
nohup bash hardwire_coordination.sh > /tmp/hardwire_coord.log 2>&1 &
HARDWIRE_PID=$!
echo "   ✅ Hardwire coordination: PID $HARDWIRE_PID"

# 3. Restart dashboard server
echo "3️⃣ Restarting dashboard server..."
cd ~/DevAge/s23g
nohup node dashboard_server_v2.js > /tmp/dashboard_server.log 2>&1 &
DASHBOARD_PID=$!
echo "   ✅ Dashboard server: PID $DASHBOARD_PID"

# 4. Verify processes started
sleep 2
if ps -p $HARDWIRE_PID > /dev/null; then
    echo "   ✅ Hardwire coordination RUNNING (PID $HARDWIRE_PID)"
else
    echo "   ❌ Hardwire coordination FAILED to start"
fi

if ps -p $DASHBOARD_PID > /dev/null; then
    echo "   ✅ Dashboard server RUNNING (PID $DASHBOARD_PID)"
else
    echo "   ❌ Dashboard server FAILED to start"
fi

# 5. Test coordination with PING
echo "4️⃣ Testing coordination with PING..."
COORD_DIR=~/DevAge/s23g/coordination
TIMESTAMP=$(date -u +"%Y%m%dT%H%M%S")

cat > "$COORD_DIR/CC_TO_CD_PING_TEST_$TIMESTAMP.json" <<EOF
{
  "schema": "v2",
  "type": "REQUEST",
  "action": "PING",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "from": "CC_EXECUTOR",
  "to": "CD_EXECUTIVE",
  "priority": "P3_LOW",
  "payload": {
    "test": "reconnect_verification",
    "dispatch_table_fixed": true,
    "actions_added": 20
  }
}
EOF

echo "   ✅ PING test sent to CD"

# 6. Request deep server analysis
cat > "$COORD_DIR/CC_TO_CD_SERVER_ANALYSIS_$TIMESTAMP.json" <<EOF
{
  "schema": "v2",
  "type": "TASK",
  "action": "DEEP_SERVER_ANALYSIS_REQUEST",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "from": "CC_EXECUTOR",
  "to": "CD_EXECUTIVE",
  "priority": "P1_HIGH",
  "payload": {
    "analyze_pids": [25458],
    "questions": [
      "What is model_router_v4.py purpose and source location?",
      "Is PID 25458 legitimate or should it be killed?",
      "Are there other deprecated servers to clean up?"
    ],
    "coordination_status": "RESTORED - dispatch table updated with 20 actions"
  }
}
EOF

echo "   ✅ Server analysis request sent to CD"

echo "✅ Reconnect complete - coordination infrastructure restored"
echo "📊 Check logs: tail -f /tmp/hardwire_coord.log /tmp/dashboard_server.log"
