#!/usr/bin/env bash
# cd_polling_monitor_30s.sh — CD-side lightweight polling (30s interval)
# Role: CD as traffic cop - observe, verify, delegate (no heavy logic/loops in CD)
# Execute in D1 (Claude Desktop with MCP/AppleScript) via osascript or direct terminal

echo "🚦 CD Polling Monitor Starting (30s interval)"
echo "Role: Observe → Verify → Delegate"
echo ""

POLL_COUNT=0
MAX_POLLS=120  # 1 hour of polling (120 × 30s)

while [ $POLL_COUNT -lt $MAX_POLLS ]; do
  TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "📊 CD Poll #$((POLL_COUNT + 1)) — $TIMESTAMP"
  echo ""

  # 1️⃣ Truth Gate: Verify monitor processes running
  echo "🔍 Monitor Processes:"
  ACTIVE_MONITORS=$(ps aux | grep -E "cd_dispatch_tool|cc_active_mode_30h|claude_async_bridge" | grep -v grep | wc -l | tr -d ' ')
  ps aux | grep -E "cd_dispatch_tool|cc_active_mode_30h|claude_async_bridge" | grep -v grep | awk '{print "  ✅ PID " $2 ": " $11}' | head -5

  if [ "$ACTIVE_MONITORS" -eq 0 ]; then
    echo "  ⚠️ WARNING: No monitors running!"
  else
    echo "  ✅ $ACTIVE_MONITORS monitor(s) operational"
  fi
  echo ""

  # 2️⃣ Coordination File Health
  echo "📂 Coordination Files:"
  COORD_COUNT=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l | tr -d ' ')
  CC_TO_CD_COUNT=$(ls ~/DevAge/s23g/coordination/CC_TO_CD_*.json 2>/dev/null | wc -l | tr -d ' ')
  CD_TO_CC_COUNT=$(ls ~/DevAge/s23g/coordination/CD_TO_CC_*.json 2>/dev/null | wc -l | tr -d ' ')

  echo "  Total: $COORD_COUNT files"
  echo "  CC→CD: $CC_TO_CD_COUNT responses"
  echo "  CD→CC: $CD_TO_CC_COUNT tasks"

  if [ "$COORD_COUNT" -gt 150 ]; then
    echo "  ⚠️ WARNING: Coordination overflow ($COORD_COUNT > 150)"
    echo "  → Recommendation: Archive old files"
  fi
  echo ""

  # 3️⃣ Disk Usage
  echo "💾 Disk Usage:"
  USAGE=$(df -h ~ | awk 'NR==2 {print $5}')
  USAGE_NUM=$(echo "$USAGE" | tr -d '%')
  FREE=$(df -h ~ | awk 'NR==2 {print $4}')

  echo "  Usage: $USAGE (Free: $FREE)"

  if [ "$USAGE_NUM" -ge 95 ]; then
    echo "  🔴 CRITICAL: Disk usage ≥95%"
    echo "  → Action: Create URGENT cleanup task"
  elif [ "$USAGE_NUM" -ge 90 ]; then
    echo "  ⚠️ WARNING: Disk usage ≥90%"
  else
    echo "  ✅ Disk usage healthy (<90%)"
  fi
  echo ""

  # 4️⃣ Recent Coordination Activity (last 30s)
  echo "🔄 Recent Coordination (last 30s):"
  RECENT_FILES=$(find ~/DevAge/s23g/coordination -name "*.json" -mtime -30s 2>/dev/null | wc -l | tr -d ' ')

  if [ "$RECENT_FILES" -gt 0 ]; then
    echo "  ✅ $RECENT_FILES new file(s) in last 30s"
    find ~/DevAge/s23g/coordination -name "*.json" -mtime -30s 2>/dev/null | head -3 | xargs -I {} basename {} | sed 's/^/    - /'
  else
    echo "  ⏸️ No new coordination files in last 30s"
  fi
  echo ""

  # 5️⃣ Schema v2 Adoption Check
  echo "📋 Schema v2 Adoption:"
  V2_FILES=$(grep -l '"schema":"v2"' ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l | tr -d ' ')
  TOTAL_FILES=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l | tr -d ' ')

  if [ "$TOTAL_FILES" -gt 0 ]; then
    V2_PCT=$((V2_FILES * 100 / TOTAL_FILES))
    echo "  v2 Files: $V2_FILES/$TOTAL_FILES ($V2_PCT%)"

    if [ "$V2_PCT" -ge 80 ]; then
      echo "  ✅ v2 adoption strong (≥80%)"
    elif [ "$V2_PCT" -ge 50 ]; then
      echo "  ⚠️ v2 adoption moderate (50-79%)"
    else
      echo "  ⚠️ v2 adoption low (<50%)"
    fi
  fi
  echo ""

  # 6️⃣ Error Detection (check logs for recent errors)
  echo "🚨 Error Detection:"
  ERROR_COUNT=$(tail -100 ~/DevAge/s23g/logs/cd_dispatch_monitor.log 2>/dev/null | grep -ci "error\|exception\|failed" || echo "0")

  if [ "$ERROR_COUNT" -gt 0 ]; then
    echo "  ⚠️ $ERROR_COUNT error keyword(s) in last 100 log lines"
  else
    echo "  ✅ No errors detected in recent logs"
  fi
  echo ""

  # 7️⃣ Agent Registry Health
  echo "📝 Agent Registry:"
  REGISTRY_SIZE=$(du -h ~/DevAge/s23g/bus/agent_registry.jsonl 2>/dev/null | awk '{print $1}')
  RECENT_EVENTS=$(tail -10 ~/DevAge/s23g/bus/agent_registry.jsonl 2>/dev/null | wc -l | tr -d ' ')

  if [ -f ~/DevAge/s23g/bus/agent_registry.jsonl ]; then
    echo "  Registry Size: $REGISTRY_SIZE"
    echo "  Recent Events: $RECENT_EVENTS (last 10 lines)"
  else
    echo "  ⚠️ Agent registry not found"
  fi
  echo ""

  # 8️⃣ Golden Signals Summary
  echo "📊 System Health Summary:"
  echo "  Monitors: $ACTIVE_MONITORS active"
  echo "  Disk: $USAGE"
  echo "  Coordination: $COORD_COUNT files"
  echo "  Schema v2: $V2_PCT% adoption"
  echo "  Errors: $ERROR_COUNT in recent logs"

  # Overall health indicator
  if [ "$ACTIVE_MONITORS" -gt 0 ] && [ "$USAGE_NUM" -lt 90 ] && [ "$ERROR_COUNT" -eq 0 ]; then
    echo "  ✅ SYSTEM HEALTHY"
  elif [ "$ACTIVE_MONITORS" -eq 0 ] || [ "$USAGE_NUM" -ge 95 ]; then
    echo "  🔴 SYSTEM CRITICAL"
  else
    echo "  ⚠️ SYSTEM WARNING"
  fi
  echo ""

  POLL_COUNT=$((POLL_COUNT + 1))

  if [ $POLL_COUNT -lt $MAX_POLLS ]; then
    echo "⏳ Next poll in 30 seconds... (Ctrl+C to stop)"
    sleep 30
  fi
done

echo "✅ CD Polling Monitor complete (reached max polls: $MAX_POLLS)"
