#!/usr/bin/env python3
import time, json, statistics, sys
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path.home() / "DevAge/s23g/agents"))
from handoff_validate import validated_handoff
from atomic_json import atomic_write_json

BASE = Path.home() / "DevAge/s23g"
LOCKS = BASE / "outcome_locks"

def benchmark_control(iterations=100):
    """Control: no validation"""
    latencies = []
    for i in range(iterations):
        start = time.perf_counter()
        obj = {
            "id": f"test_{i}",
            "from_agent": "test",
            "to_agent": "test",
            "payload": {"data": i},
            "ts": datetime.utcnow().isoformat() + "Z"
        }
        latencies.append((time.perf_counter() - start) * 1000)
    return statistics.median(latencies)

def benchmark_treatment(iterations=100):
    """Treatment: compiled schema + sampling"""
    latencies = []
    for i in range(iterations):
        start = time.perf_counter()
        validated_handoff("test", "test", {"data": i}, sample_rate=0.1)
        latencies.append((time.perf_counter() - start) * 1000)
    return statistics.median(latencies)

print("[H�M-B] Running control benchmark (no validation)...")
control_latency = benchmark_control(iterations=1000)
print(f"[H�M-B] Control latency: {control_latency:.3f}ms")

print("[H�M-B] Running treatment benchmark (compiled schema + 10% sampling)...")
treatment_latency = benchmark_treatment(iterations=1000)
print(f"[H�M-B] Treatment latency: {treatment_latency:.3f}ms")

regression_pct = ((treatment_latency - control_latency) / control_latency) * 100
print(f"[H�M-B] Regression: {regression_pct:+.1f}%")

# Decision: APPROVE if d10% regression
if abs(regression_pct) <= 10.0:
    decision = "APPROVE"
    reasoning = f"Regression {regression_pct:+.1f}% within �10% threshold"
else:
    decision = "ROLLBACK"
    reasoning = f"Regression {regression_pct:+.1f}% exceeds �10% threshold"

outcome = {
    "spec": "S�3G-v1",
    "experiment_id": f"H0M_ZERO_REG_{int(time.time())}",
    "timestamp": datetime.utcnow().isoformat() + "Z",
    "hypothesis": "Compiled schema + sampling adds d10% latency overhead",
    "control": {
        "validation": "none",
        "latency_ms": round(control_latency, 3)
    },
    "treatment": {
        "validation": "fastjsonschema + 10% sampling",
        "latency_ms": round(treatment_latency, 3)
    },
    "assessment": {
        "regression_pct": round(regression_pct, 1),
        "threshold_pct": 10.0,
        "ok_regression": abs(regression_pct) <= 10.0
    },
    "decision": decision,
    "reasoning": reasoning
}

outcome_path = LOCKS / f"OUTCOME_LOCK_{outcome['experiment_id']}.json"
atomic_write_json(outcome_path, outcome)
print(f"[H�M-B] {decision}: {reasoning}")
print(f"[H�M-B] Outcome lock: {outcome_path}")
