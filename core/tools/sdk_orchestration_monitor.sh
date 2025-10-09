#!/usr/bin/env bash
echo "🚀 Starting SDK-based orchestration + monitoring"

# Kill existing processes
pkill -f "cd_dispatch_tool.py --mode=monitor" 2>/dev/null
pkill -f "cc_bridge_monitor.py" 2>/dev/null
pkill -f "claude_async_bridge.py" 2>/dev/null
sleep 0.5

# Launch monitors using Python SDK / tools
# If cc_bridge_monitor.py exists, run it
if [ -f ~/DevAge/s23g/tools/cc_bridge_monitor.py ]; then
  nohup python3 ~/DevAge/s23g/tools/cc_bridge_monitor.py     > ~/DevAge/s23g/logs/cc_bridge_monitor.log 2>&1 &
  echo "🛠 cc_bridge_monitor started via SDK tool"
fi

# Launch CD dispatch monitor
nohup python3 ~/DevAge/s23g/tools/cd_dispatch_tool.py     --mode=monitor --agent=CD --bridge=claude     > ~/DevAge/s23g/logs/cd_dispatch_monitor.log 2>&1 &

# Archive old coordination JSONs
mkdir -p ~/DevAge/s23g/coordination/archive
ls -t ~/DevAge/s23g/coordination/*.json 2>/dev/null | tail -n +101   | xargs -I {} mv {} ~/DevAge/s23g/coordination/archive/ 2>/dev/null

# Health snapshot
USAGE=$(df -h ~ | awk 'NR==2 {print $5}' | tr -d '%')
COORDCOUNT=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)
echo "📊 Disk Usage: ${USAGE}%, Coordination Files: ${COORDCOUNT}"

if [ "$USAGE" -ge 90 ]; then
  echo "⚠️ Disk high — writing disk_cleanup task"
  echo "{"schema":"v2","task_id":"disk_cleanup_$(date +%s)","type":"DISK_CLEANUP","action":"CLEAN","priority":"URGENT","timestamp":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","payload":{"usage":${USAGE}}}"     > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_disk_cleanup_$(date +%s).json
fi

# Schema sync directive
echo "{"schema":"v2","task_id":"schema_sync_$(date +%s)","type":"COMMAND","action":"SYNC_SCHEMA","priority":"HIGH","timestamp":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","payload":{}}"   > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_schema_sync_$(date +%s).json

echo "✅ SDK orchestration complete"
echo ""
echo "Processes started:"
ps aux | grep -E 'cc_bridge_monitor|cd_dispatch_tool' | grep -v grep

echo ""
echo "📂 Tailing monitor logs..."
tail -n 30 -f ~/DevAge/s23g/logs/cc_bridge_monitor.log ~/DevAge/s23g/logs/cd_dispatch_monitor.log
