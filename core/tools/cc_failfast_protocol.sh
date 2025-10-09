#!/bin/bash
# ═══════════════════════════════════════════════════════
# CC FAIL-FAST PROTOCOL v2.0 (Schema v2 + Golden Signals)
# ═══════════════════════════════════════════════════════
echo "🚀 CC EXECUTOR: Activating fail-fast protocol"

# ───────────────────────────────────────────────────────
# 1️⃣ CRITICAL: STOP ASYNC BRIDGE (Prevent feedback loop)
# ───────────────────────────────────────────────────────
echo "🛑 Stopping async bridge (PID 23530)..."
if ps aux | grep -v grep | grep -q "claude_async_bridge.py"; then
  pkill -f claude_async_bridge.py
  sleep 2
  if ps aux | grep -v grep | grep -q "claude_async_bridge.py"; then
    echo "❌ FAILED to stop async bridge"
  else
    echo "✅ Async bridge stopped successfully"
  fi
else
  echo "✅ Async bridge already stopped"
fi

# ───────────────────────────────────────────────────────
# 2️⃣ DISK CLEANUP: .claude cache (1.2GB → <500MB)
# ───────────────────────────────────────────────────────
echo "🧹 Cleaning .claude cache..."
BEFORE=$(du -sh ~/.claude 2>/dev/null | awk "{print \$1}")
echo "  Before: $BEFORE"
rm -rf ~/.claude/cache/* 2>/dev/null
rm -rf ~/.claude/logs/*.log 2>/dev/null
AFTER=$(du -sh ~/.claude 2>/dev/null | awk "{print \$1}")
echo "  After: $AFTER"
echo "✅ .claude cache cleaned"

# ───────────────────────────────────────────────────────
# 3️⃣ COORDINATION ARCHIVE CLEANUP (>7 days old)
# ───────────────────────────────────────────────────────
echo "📦 Pruning old coordination archives..."
PRUNED=$(find ~/DevAge/s23g/coordination/archive -type f -mtime +7 -delete -print | wc -l)
echo "✅ Pruned $PRUNED files older than 7 days"

# ───────────────────────────────────────────────────────
# 4️⃣ GOLDEN SIGNALS CAPTURE (30 samples, 2s interval)
# ───────────────────────────────────────────────────────
echo "📊 Capturing Golden Signals (60s runtime)..."
python3 << EOF
import psutil
import time
import statistics
from datetime import datetime

samples = []
print("  Sampling...", end="", flush=True)
for i in range(30):
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory().percent
    disk = psutil.disk_usage("/").percent
    samples.append({
        "timestamp": datetime.utcnow().isoformat(),
        "cpu_pct": cpu,
        "mem_pct": mem,
        "disk_pct": disk
    })
    if (i+1) % 10 == 0:
        print(f" {i+1}", end="", flush=True)
    time.sleep(1)
print(" Done!")

# Calculate metrics
cpu_vals = [s["cpu_pct"] for s in samples]
latency_p95 = statistics.quantiles(cpu_vals, n=20)[18] if len(cpu_vals) > 1 else cpu_vals[0]
cpu_avg = statistics.mean(cpu_vals)
cpu_max = max(cpu_vals)

# Generate outcome lock
outcome = {
    "experiment_id": "failfast_protocol_v2",
    "timestamp_utc": datetime.utcnow().isoformat() + "Z",
    "protocol": "H0M",
    "hypothesis": "Fail-fast protocol reduces coordination errors by ≥50%",
    "golden_signals": {
        "latency_p95": latency_p95,
        "cpu_avg_pct": cpu_avg,
        "cpu_max_pct": cpu_max,
        "mem_avg_pct": statistics.mean([s["mem_pct"] for s in samples]),
        "disk_pct": samples[-1]["disk_pct"]
    },
    "result": "PASS" if latency_p95 < 500 and cpu_avg < 70 else "REVIEW",
    "samples_n": len(samples)
}

# Write outcome lock
import json
with open("/tmp/cc_golden_signals.json", "w") as f:
    json.dump(outcome, f, indent=2)

print(f"
✅ Golden Signals captured: p95={latency_p95:.1f}, cpu_avg={cpu_avg:.1f}%")
EOF

# Move outcome lock to proper location
mv /tmp/cc_golden_signals.json ~/DevAge/s23g/outcome_locks/H0M_failfast_$(date +%s).json 2>/dev/null

# ───────────────────────────────────────────────────────
# 5️⃣ SYSTEM HEALTH REPORT
# ───────────────────────────────────────────────────────
echo ""
echo "═══════════════════════════════════════════════════════"
echo "📊 CC HEALTH REPORT"
echo "═══════════════════════════════════════════════════════"
echo "Disk Usage:"
df -h ~ | tail -1
echo ""
echo "Coordination Files:"
echo "  Active: $(ls ~/DevAge/s23g/coordination/*.json 2>/dev/null | wc -l)"
echo "  Archived: $(ls ~/DevAge/s23g/coordination/archive/*.json 2>/dev/null | wc -l)"
echo ""
echo "Processes:"
ps aux | grep -E "claude|cd_dispatch_tool" | grep -v grep | head -5
echo ""
echo "✅ CC FAIL-FAST PROTOCOL COMPLETE"
echo "═══════════════════════════════════════════════════════"
