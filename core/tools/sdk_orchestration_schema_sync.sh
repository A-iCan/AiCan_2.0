#!/usr/bin/env bash
echo "🚀 Starting SDK Orchestration + Schema Sync"

# 1. Kill existing monitors
pkill -f "cd_dispatch_tool.py --mode=monitor" 2>/dev/null
pkill -f "cc_bridge_monitor.py" 2>/dev/null
sleep 0.5

# 2. Launch bridge monitor (if exists)
if [ -f ~/DevAge/s23g/tools/cc_bridge_monitor.py ]; then
  nohup python3 ~/DevAge/s23g/tools/cc_bridge_monitor.py \
    > ~/DevAge/s23g/logs/cc_bridge_monitor.log 2>&1 &
  echo "🛠 Bridge monitor launched"
else
  echo "⚠️ cc_bridge_monitor.py not found — skipping bridge launch (functionality covered by 30h daemon + async bridge)"
fi

# 3. Launch CD dispatch monitor
nohup python3 ~/DevAge/s23g/tools/cd_dispatch_tool.py \
  --mode=monitor --agent=CD --bridge=claude \
  > ~/DevAge/s23g/logs/cd_dispatch_monitor.log 2>&1 &

# 4. Archive overflowed coordination JSON
mkdir -p ~/DevAge/s23g/coordination/archive
ls -t ~/DevAge/s23g/coordination/*.json 2>/dev/null | tail -n +101 \
  | xargs -I {} mv {} ~/DevAge/s23g/coordination/archive/ 2>/dev/null

# 5. Health snapshot
USAGE=$(df -h ~ | awk 'NR==2 {print $5}' | tr -d '%')
COORDCOUNT=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)
echo "📊 Disk: ${USAGE}% | Files: ${COORDCOUNT}"

if [ "$USAGE" -ge 90 ]; then
  echo "⚠️ Disk high — writing cleanup task (v2 schema)"
  echo "{\"schema\":\"v2\",\"task_id\":\"disk_cleanup_$(date +%s)\",\"type\":\"DISK_CLEANUP\",\"action\":\"CLEAN\",\"priority\":\"URGENT\",\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"payload\":{\"usage\":${USAGE}}}" \
    > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_disk_cleanup_$(date +%s).json
fi

# 6. Schema sync directive (CD→CC) — ask CC to confirm schema v2 support
echo "{\"schema\":\"v2\",\"task_id\":\"schema_sync_$(date +%s)\",\"type\":\"COMMAND\",\"action\":\"SYNC_SCHEMA\",\"priority\":\"HIGH\",\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"payload\":{}}" \
  > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_schema_sync_$(date +%s).json

echo "✅ SDK Orchestration complete"
echo ""
echo "📂 Monitor Status:"
ps aux | grep -E "cd_dispatch_tool|cc_bridge_monitor|cc_active_mode" | grep -v grep | awk '{print "  PID " $2 ": " $11 " " $12 " " $13 " " $14}'
