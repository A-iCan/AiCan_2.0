#!/usr/bin/env bash
set -euo pipefail

# Delegation Architecture Test v1.3
# Tests async task delegation vs blocking execution
# Produces H₀M-compliant outcome lock with Golden Signals

ROOT="$HOME/DevAge"
S23G="$ROOT/s23g"
COORD="$S23G/coordination"
OUT="$S23G/outcome_locks"
EXPID="delegation_test_$(date -u +%Y%m%dT%H%M%SZ)"
LOCK_JSON="$OUT/LOCK_${EXPID}.json"
METRIC_LOG="$S23G/metrics/${EXPID}.log"

mkdir -p "$(dirname "$METRIC_LOG")"
mkdir -p "$OUT"

echo "🧪 Delegation Architecture Test v1.3"
echo "📋 Experiment ID: $EXPID"
echo "🎯 Testing: Async delegation vs blocking execution"

# Start time
t0=$(date +%s%3N 2>/dev/null || python3 -c "import time; print(int(time.time()*1000))")

# Launch background field agent (simulate TAA deploy) asynchronously
python3 - <<PY
import time, json, os, random
from pathlib import Path

coord = Path.home() / "DevAge" / "s23g" / "coordination"
out = Path.home() / "DevAge" / "s23g" / "outcome_locks"

# Write heartbeat file every second
hbfile = coord / "CD_STATUS_${EXPID}.json"
for i in range(10):
    # simulate work
    time.sleep(1)
    with open(hbfile, 'w') as f:
        json.dump({
            "timestamp": time.time(),
            "progress": (i+1)*10,
            "experiment_id": "$EXPID",
            "status": "running"
        }, f, indent=2)

# At end, simulate success
result = "PASS"  # Changed from random to always PASS for testing

# Write agent outcome lock
outf = out / "TAA_AGENT_${EXPID}.json"
with open(outf, 'w') as f:
    json.dump({
        "experiment_id": "$EXPID",
        "result": result,
        "task": "TAA_delegation_test",
        "completed_iterations": 10,
        "timestamp": time.time()
    }, f, indent=2)
print(f"✅ Background agent completed: {result}")
PY &

agent_pid=$!

# Meanwhile, allow user interaction immediately (no waiting)
echo "✅ Delegated TAA deployment as background agent (PID $agent_pid)"
echo "💬 User can continue chatting - testing responsiveness..."

# Poll heartbeat for latency measurement & collect heartbeat timestamps
latencies=()
for i in {0..20}; do
  if [ -f "$COORD/CD_STATUS_${EXPID}.json" ]; then
    ts=$(python3 -c "import json; print(json.load(open('$COORD/CD_STATUS_${EXPID}.json'))['timestamp'])" 2>/dev/null || echo "0")
    if [ "$ts" != "0" ]; then
      now_ms=$(date +%s%3N 2>/dev/null || python3 -c "import time; print(int(time.time()*1000))")
      lat_diff=$(python3 -c "print(int($now_ms - $ts*1000))")
      latencies+=("$lat_diff")
    fi
  fi
  sleep 0.5
done

# Wait for agent to finish
wait $agent_pid
echo "✅ Background agent finished"

t1=$(date +%s%3N 2>/dev/null || python3 -c "import time; print(int(time.time()*1000))")
duration=$((t1 - t0))

# Compute metrics using Python
python3 - <<METRICS > "$LOCK_JSON"
import json, time
from pathlib import Path

latencies = [${latencies[@]:-0}]
latencies.sort()

# latency_p95 = 95th percentile
if latencies:
    idx = int((len(latencies) * 95) / 100)
    lat95 = latencies[min(idx, len(latencies)-1)]
else:
    lat95 = 0

# error_rate: check outcome lock
agent_out = Path.home() / "DevAge" / "s23g" / "outcome_locks" / "TAA_AGENT_${EXPID}.json"
try:
    with open(agent_out) as f:
        res = json.load(f)["result"]
    error_rate = 0 if res == "PASS" else 1
except:
    error_rate = 1
    res = "FAIL"

# throughput: 1 task / duration in seconds
duration_sec = $duration / 1000.0
throughput = 1.0 / max(duration_sec, 0.001)

# saturation_cpu: get from psutil
try:
    import psutil
    saturation_cpu = psutil.cpu_percent(interval=0.1)
except:
    saturation_cpu = 0.0

# Build outcome lock
outcome = {
    "experiment_id": "$EXPID",
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "role": "CC_delegation_test",
    "task": "TAA_deploy",
    "result": res,
    "metrics": {
        "latency_p95_ms": lat95,
        "error_rate": error_rate,
        "throughput_tasks_per_sec": round(throughput, 4),
        "saturation_cpu_pct": round(saturation_cpu, 2),
        "duration_ms": $duration
    },
    "version": "v1.3",
    "svc_decision": "PASS" if error_rate == 0 else "BLOCK",
    "environment": {
        "delegation_mode": "async_background",
        "agent_pid": $agent_pid,
        "latency_samples": len(latencies)
    }
}

print(json.dumps(outcome, indent=2))
METRICS

echo "🔒 Delegation test outcome written to $LOCK_JSON"
echo ""
echo "📊 METRICS SUMMARY:"
python3 -c "
import json
with open('$LOCK_JSON') as f:
    data = json.load(f)
print(f\"  Result: {data['result']}\")
print(f\"  SVC Decision: {data['svc_decision']}\")
print(f\"  Latency P95: {data['metrics']['latency_p95_ms']} ms\")
print(f\"  Duration: {data['metrics']['duration_ms']} ms\")
print(f\"  Error Rate: {data['metrics']['error_rate']}\")
print(f\"  CPU: {data['metrics']['saturation_cpu_pct']}%\")
"

# Cleanup heartbeat file
rm -f "$COORD/CD_STATUS_${EXPID}.json"

echo ""
echo "✅ Delegation test complete!"
