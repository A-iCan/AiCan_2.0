#!/usr/bin/env bash
# cd_poll_monitor.sh — CD-side polling every 30s

while true; do
  ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  echo "🕒 [$ts] CD Polling Status..."

  # 1. Check monitor processes (bridge & dispatch)
  MON_BRIDGE=$(ps aux | grep -v grep | grep cc_bridge_monitor.py || true)
  MON_DISP=$(ps aux | grep -v grep | grep "cd_dispatch_tool.py --mode=monitor" || true)

  # 2. Count coordination files
  COORD_COUNT=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)

  # 3. Disk usage snapshot
  USAGE_PERCENT=$(df -h ~ | awk 'NR==2 {print $5}' | tr -d '%')

  # 4. Check recent schema-sync ACK file
  SCHEMA_ACK=$(find ~/DevAge/s23g/coordination -maxdepth 1 -type f -name 'CC_TO_CD_ACK_schema_sync_*.json' -mmin -10 | head -1 || true)

  echo "   Bridge monitor: $( [ -n "$MON_BRIDGE" ] && echo RUNNING || echo MISSING )"
  echo "   Dispatch monitor: $( [ -n "$MON_DISP" ] && echo RUNNING || echo MISSING )"
  echo "   Coord files: $COORD_COUNT"
  echo "   Disk usage: ${USAGE_PERCENT}%"

  if [ -z "$SCHEMA_ACK" ]; then
    echo "   ⚠️ No recent schema ACK (last 10 min)"
    # Optionally write a prompt to CC
    timestamp=$(date +%s)
    cat > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_schema_sync_retry_${timestamp}.json <<EOF
{
  "schema": "v2",
  "task_id": "schema_sync_retry_${timestamp}",
  "type": "COMMAND",
  "action": "SYNC_SCHEMA",
  "priority": "HIGH",
  "timestamp": "$ts",
  "payload": {}
}
EOF
    echo "   ➤ Schema sync retry task queued"
  fi

  # Health thresholds warnings
  if [ $COORD_COUNT -gt 100 ]; then
    echo "   🚨 Coordination overflow: $COORD_COUNT files"
  fi
  if [ "$USAGE_PERCENT" -ge 90 ]; then
    echo "   🚨 Disk critically high: ${USAGE_PERCENT}%"
  fi

  echo ""
  sleep 30
done
