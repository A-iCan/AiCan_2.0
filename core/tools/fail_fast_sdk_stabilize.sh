#!/usr/bin/env bash
# fail_fast_sdk_stabilize.sh — CC side (Claude Agent SDK)

echo "🚀 Starting SDK-based fail-fast stabilization..."

# 1️⃣ Kill lingering monitors
pkill -f "cd_dispatch_tool.py --mode=monitor" 2>/dev/null
pkill -f "cd_bridge_monitor.sh" 2>/dev/null
pkill -f "claude_async_bridge.py" 2>/dev/null
sleep 0.5

# 2️⃣ Restart CD Monitor under SDK
# Note: cc_bridge_monitor.py removed - functionality covered by:
#   - cc_active_mode_30h.py (30-hour daemon, coordination monitoring)
#   - claude_async_bridge.py (async coordination file processing)
#   - cd_dispatch_tool.py (CD Monitor for CC→CD request handling)

nohup python3 ~/DevAge/s23g/tools/cd_dispatch_tool.py \
  --mode=monitor --agent=CD --bridge=claude \
  > ~/DevAge/s23g/logs/cd_dispatch_monitor.log 2>&1 &

# 3️⃣ Archive overflowed coordination files
mkdir -p ~/DevAge/s23g/coordination/archive
ls -t ~/DevAge/s23g/coordination/*.json 2>/dev/null | tail -n +101 \
  | xargs -I {} mv {} ~/DevAge/s23g/coordination/archive/ 2>/dev/null

# 4️⃣ Health snapshot
USAGE=$(df -h ~ | awk 'NR==2 {print $5}' | tr -d '%')
COORDCOUNT=$(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)
echo "📊 Disk Usage: ${USAGE}% | 📂 Files: ${COORDCOUNT}"

if [ "$USAGE" -ge 90 ]; then
  echo "⚠️ Disk usage high — delegating cleanup"
  echo "{\"type\":\"DISK_CLEANUP\",\"level\":\"URGENT\",\"usage\":${USAGE}}" \
    > ~/DevAge/s23g/coordination/CD_TO_CC_TASK_disk_cleanup_$(date +%s).json
fi

echo "✅ SDK fail-fast stabilization complete"
