#!/usr/bin/env python3
"""
AiCan Dev Scientific Method - Experiment Wrapper
================================================

User-Provided Framework Definition (2025-10-08)

Conceptual Design:
- Hypothesis-driven testing (single testable change)
- Control baseline maintenance
- One-variable change enforcement
- Outcome locks with structured JSON
- Golden Signals (latency_p95, error_rate, throughput, saturation_cpu)
- Zero regression enforcement (auto-rollback on guardrail violations)
- Truth over claims (verifiable metrics only)
- S²3G JSON metadata (full context capture)
- Environment capture (OS, Python, libraries)
- Assessment by programmer (human review of outcomes)
- Research integration (Big Tech best practices)

Integration with ADSM:
- NNP Principle 2: Zero Regression Tolerance → Guardrail enforcement
- H₀M Protocol: Hypothesis structure → Experiment wrapper
- Fail-Fast: Immediate violation detection → Regression checks
- KASD: Orchestrate experiments → run_experiment() wrapper
"""

import json
import os
import time
import platform
import sys
from datetime import datetime, timezone
from typing import Callable, Any, Dict, Optional

# Try to import psutil (graceful degradation if unavailable)
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


def capture_env() -> Dict[str, Any]:
    """Capture full environment context for reproducibility."""
    env = {
        "os": platform.system(),
        "os_version": platform.version(),
        "python_executable": os.path.abspath(sys.executable),
        "python_version": platform.python_version(),
        "psutil_version": None,
    }

    if PSUTIL_AVAILABLE:
        env["psutil_version"] = psutil.__version__
    else:
        env["psutil_version"] = "not_installed"

    return env


def run_experiment(
    task_fn: Callable,
    *args,
    hypothesis: Optional[str] = None,
    experiment_id: Optional[str] = None,
    max_latency_ms: float = 2000.0,
    max_error_rate: float = 0.01,
    max_cpu_saturation: float = 90.0,
    **kwargs
) -> Dict[str, Any]:
    """
    Wrap an experiment execution with AiCan Dev Scientific Method.

    Args:
        task_fn: Function to execute
        *args: Positional arguments for task_fn
        hypothesis: Hypothesis being tested (e.g., "Adding golden_signals will not increase latency >5%")
        experiment_id: Unique experiment identifier
        max_latency_ms: Guardrail threshold for latency (default: 2000ms)
        max_error_rate: Guardrail threshold for error rate (default: 1%)
        max_cpu_saturation: Guardrail threshold for CPU (default: 90%)
        **kwargs: Keyword arguments for task_fn

    Returns:
        Outcome lock dict with metrics and guardrail assessment
    """

    env = capture_env()
    start = time.time()
    outcome = None
    error = None
    result = None

    # Execute task function
    try:
        result = task_fn(*args, **kwargs)
        outcome = "SUCCESS"
    except Exception as e:
        error = str(e)
        outcome = "FAILURE"

    duration_s = time.time() - start

    # Golden signals collection
    if PSUTIL_AVAILABLE:
        try:
            # Prime cpu_percent
            _ = psutil.cpu_percent(interval=0.0)
            cpu_pct = psutil.cpu_percent(interval=0.1)
        except Exception:
            cpu_pct = -1.0
    else:
        cpu_pct = -1.0  # Unavailable marker

    latency_ms = duration_s * 1000.0
    err_rate = 1.0 if outcome != "SUCCESS" else 0.0
    throughput = (1.0 / duration_s) if duration_s > 0 else 0.0

    golden = {
        "latency_p95_ms": latency_ms,
        "error_rate": err_rate,
        "throughput": throughput,
        "saturation_cpu": cpu_pct
    }

    # Build outcome lock (S²3G-ACKv1 protocol)
    lock = {
        "protocol": "S²3G-ACKv1",
        "type": "AICAN_SCIENTIFIC_EXPERIMENT",
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "experiment_id": experiment_id or f"EXP_{int(time.time())}",
            "hypothesis": hypothesis or "No hypothesis provided",
            "task_function": task_fn.__name__,
            "duration_s": duration_s,
            "outcome": outcome
        },
        "golden_signals": golden,
        "guardrails": {
            "thresholds": {
                "max_latency_ms": max_latency_ms,
                "max_error_rate": max_error_rate,
                "max_cpu_saturation": max_cpu_saturation
            }
        },
        "error": error,
        "environment": env,
        "result": str(result)[:1000] if result is not None else None  # Truncate large results
    }

    # Write outcome lock JSON file
    lock_dir = os.path.expanduser("~/DevAge/s23g/outcomes")
    os.makedirs(lock_dir, exist_ok=True)
    fname = f"AICAN_EXPERIMENT_{lock['metadata']['experiment_id']}.json"
    path = os.path.join(lock_dir, fname)
    with open(path, "w") as f:
        json.dump(lock, f, indent=2)

    # Guardrail checks (Zero Regression Enforcement)
    regression = False
    violation_msgs = []

    if golden["latency_p95_ms"] > max_latency_ms:
        regression = True
        violation_msgs.append(f"latency {golden['latency_p95_ms']:.1f}ms exceeded threshold {max_latency_ms}ms")

    if golden["error_rate"] > max_error_rate:
        regression = True
        violation_msgs.append(f"error_rate {golden['error_rate']} > {max_error_rate}")

    if cpu_pct > 0 and golden["saturation_cpu"] > max_cpu_saturation:
        regression = True
        violation_msgs.append(f"cpu saturation {golden['saturation_cpu']:.1f}% > {max_cpu_saturation}%")

    lock["guardrails"]["regression_detected"] = regression
    lock["guardrails"]["violations"] = violation_msgs

    # Update outcome lock with guardrail results
    with open(path, "w") as f:
        json.dump(lock, f, indent=2)

    # Print results
    if regression:
        print("⚠️ REGRESSION DETECTED:")
        for msg in violation_msgs:
            print(f"  - {msg}")
        print(f"Action: Auto-rollback required (NNP Zero Regression Tolerance)")
    else:
        print("✅ Experiment passed guardrails")
        print(f"  - Latency: {golden['latency_p95_ms']:.1f}ms (threshold: {max_latency_ms}ms)")
        print(f"  - Error rate: {golden['error_rate']} (threshold: {max_error_rate})")
        print(f"  - Throughput: {golden['throughput']:.2f} ops/s")
        if cpu_pct > 0:
            print(f"  - CPU saturation: {golden['saturation_cpu']:.1f}% (threshold: {max_cpu_saturation}%)")

    print(f"Outcome lock: {path}")

    return lock


# Example usage:
if __name__ == "__main__":
    print("🔬 AiCan Dev Scientific Method - Experiment Wrapper")
    print("=" * 60)

    # Example task function
    def example_task(n: int) -> int:
        """Simulate doing work."""
        time.sleep(0.5)  # Simulate 500ms latency
        return n * 2

    # Run experiment with hypothesis
    lock = run_experiment(
        example_task,
        42,
        hypothesis="Example task completes within 2000ms with <1% error rate",
        experiment_id="DEMO_001",
        max_latency_ms=2000.0,
        max_error_rate=0.01,
        max_cpu_saturation=90.0
    )

    print()
    print("=" * 60)
    print(f"Experiment Complete: {lock['metadata']['outcome']}")
    print(f"Decision: {'PASS' if not lock['guardrails']['regression_detected'] else 'FAIL (rollback required)'}")
