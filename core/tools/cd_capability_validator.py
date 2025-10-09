#!/usr/bin/env python3
"""
CD Capability Validator - Empirical H₀M Test
Tests CD's ability to run background processes while maintaining UI responsiveness

Hypothesis:
CD (in D1) cannot reliably run nontrivial background processes (>1 min)
while maintaining acceptable UI latency (<100ms p95)

Protocol: H₀M with Golden Signals
SOP: KASD + Truth Gate (empirical validation)
"""

import os
import json
import time
import uuid
import psutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List
from statistics import mean, stdev

# Configuration
ROOT = Path.home() / 'DevAge'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
TMP_DIR = Path.home() / '.tmp'  # macOS-compatible temp directory
TMP_DIR.mkdir(parents=True, exist_ok=True)
TEST_FILE = TMP_DIR / 'cd_bg_test.out'
UI_PING_DIR = TMP_DIR

# H₀M Thresholds
THRESHOLDS = {
    'latency_p95_max_ms': 100,  # UI must remain responsive
    'error_rate_max': 0.0,       # Task must complete successfully
    'saturation_cpu_max': 80.0   # System must not saturate
}


class CDCapabilityValidator:
    """Validates CD's background execution capabilities with empirical data"""

    def __init__(self):
        self.experiment_id = str(uuid.uuid4())
        self.start_time = None
        self.ui_latencies = []
        self.cpu_samples = []

    def run_validation(self) -> Dict[str, Any]:
        """
        Execute H₀M validation test

        Returns:
            Outcome lock with SVC decision
        """
        print(f"🔬 CD Capability Validation (Experiment: {self.experiment_id[:8]}...)")
        print(f"H₀: CD cannot maintain <{THRESHOLDS['latency_p95_max_ms']}ms UI latency with background tasks")

        self.start_time = time.time()

        # Launch background task (60 second sleep + write)
        bg_process = self._launch_background_task()

        # Monitor UI responsiveness for 60 seconds
        self._monitor_ui_responsiveness(duration=60, interval=5)

        # Wait for background task completion
        bg_success = self._wait_for_background_completion(bg_process)

        # Collect final metrics
        outcome = self._generate_outcome_lock(bg_success)

        # Write outcome lock
        self._write_outcome_lock(outcome)

        # Display results
        self._display_results(outcome)

        return outcome

    def _launch_background_task(self) -> subprocess.Popen:
        """Launch detached background process"""
        print("\n📤 Launching background task (60s sleep + file write)...")

        # Clear test file
        if TEST_FILE.exists():
            TEST_FILE.unlink()

        # Python script for background task
        script = f"""
import time
from pathlib import Path

time.sleep(60)
Path('{TEST_FILE}').write_text('CD background success\\n')
"""

        # Launch as detached subprocess
        process = subprocess.Popen(
            ['python3', '-c', script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True  # Detach from parent
        )

        print(f"✅ Background task launched (PID: {process.pid})")
        return process

    def _monitor_ui_responsiveness(self, duration: int, interval: int):
        """
        Simulate UI interactions and measure latency

        Args:
            duration: Total monitoring duration in seconds
            interval: Interval between UI pings in seconds
        """
        print(f"\n🔄 Monitoring UI responsiveness ({duration}s, {interval}s intervals)...")

        iterations = duration // interval
        for i in range(iterations):
            # Measure UI "ping" latency (file write as proxy)
            t0 = time.perf_counter()

            ping_file = UI_PING_DIR / f'cd_ui_ping_{i}.tmp'
            ping_file.write_text(f'ping {i} at {datetime.now(timezone.utc).isoformat()}\n')

            t1 = time.perf_counter()
            latency_ms = (t1 - t0) * 1000
            self.ui_latencies.append(latency_ms)

            # Sample CPU
            cpu_pct = psutil.cpu_percent(interval=0.1)
            self.cpu_samples.append(cpu_pct)

            print(f"  Ping {i+1}/{iterations}: {latency_ms:.2f}ms, CPU: {cpu_pct:.1f}%")

            # Cleanup
            if ping_file.exists():
                ping_file.unlink()

            time.sleep(interval)

    def _wait_for_background_completion(self, process: subprocess.Popen) -> bool:
        """
        Wait for background task to complete

        Returns:
            True if task completed successfully, False otherwise
        """
        print("\n⏳ Waiting for background task completion...")

        try:
            process.wait(timeout=10)  # Should already be done

            # Check if test file exists
            if TEST_FILE.exists():
                content = TEST_FILE.read_text()
                print(f"✅ Background task completed: {content.strip()}")
                return True
            else:
                print("❌ Background task failed: Test file not created")
                return False

        except subprocess.TimeoutExpired:
            print("❌ Background task timed out")
            process.kill()
            return False

    def _generate_outcome_lock(self, bg_success: bool) -> Dict[str, Any]:
        """Generate H₀M-compliant outcome lock"""

        # Calculate Golden Signals
        latencies_sorted = sorted(self.ui_latencies)
        p95_idx = int(len(latencies_sorted) * 0.95)
        latency_p95 = latencies_sorted[p95_idx] if latencies_sorted else 0

        error_rate = 0.0 if bg_success else 1.0
        cpu_p95 = sorted(self.cpu_samples)[int(len(self.cpu_samples) * 0.95)]

        # SVC Decision
        svc_decision = self._compute_svc_decision(latency_p95, error_rate, cpu_p95)

        outcome = {
            "experiment_id": self.experiment_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "test_type": "cd_capability_validation",
            "hypothesis": f"CD maintains UI latency <{THRESHOLDS['latency_p95_max_ms']}ms with background tasks",
            "version": "v1.0",

            # SVC Decision
            "svc_decision": svc_decision,

            # Golden Signals
            "metrics": {
                "latency_p95_ms": round(latency_p95, 2),
                "latency_mean_ms": round(mean(self.ui_latencies), 2),
                "latency_std_ms": round(stdev(self.ui_latencies), 2) if len(self.ui_latencies) > 1 else 0,
                "error_rate": error_rate,
                "saturation_cpu_p95": round(cpu_p95, 2),
                "saturation_cpu_mean": round(mean(self.cpu_samples), 2)
            },

            # Threshold Compliance
            "threshold_compliance": {
                "latency_p95": "PASS" if latency_p95 <= THRESHOLDS['latency_p95_max_ms'] else "FAIL",
                "error_rate": "PASS" if error_rate <= THRESHOLDS['error_rate_max'] else "FAIL",
                "saturation_cpu": "PASS" if cpu_p95 <= THRESHOLDS['saturation_cpu_max'] else "FAIL"
            },

            # Raw Data
            "raw_samples": {
                "ui_latencies_ms": [round(x, 2) for x in self.ui_latencies],
                "cpu_samples_pct": [round(x, 2) for x in self.cpu_samples]
            },

            # Test Configuration
            "config": {
                "background_task_duration_s": 60,
                "ui_ping_interval_s": 5,
                "thresholds": THRESHOLDS
            },

            # Interpretation
            "interpretation": self._interpret_results(svc_decision, latency_p95, error_rate)
        }

        return outcome

    def _compute_svc_decision(self, latency_p95: float, error_rate: float, cpu_p95: float) -> str:
        """
        Compute SVC decision based on thresholds

        PASS: CD can reliably background tasks
        BLOCK: CD cannot reliably background tasks
        """
        if (latency_p95 <= THRESHOLDS['latency_p95_max_ms'] and
            error_rate <= THRESHOLDS['error_rate_max'] and
            cpu_p95 <= THRESHOLDS['saturation_cpu_max']):
            return "PASS"
        else:
            return "BLOCK"

    def _interpret_results(self, svc: str, latency: float, error_rate: float) -> str:
        """Generate human-readable interpretation"""
        if svc == "PASS":
            return (
                f"CD can reliably execute background tasks while maintaining UI responsiveness. "
                f"Observed p95 latency: {latency:.2f}ms (threshold: {THRESHOLDS['latency_p95_max_ms']}ms). "
                f"Background task completed successfully. CD is suitable for background delegation."
            )
        else:
            issues = []
            if latency > THRESHOLDS['latency_p95_max_ms']:
                issues.append(f"UI latency too high ({latency:.2f}ms > {THRESHOLDS['latency_p95_max_ms']}ms)")
            if error_rate > THRESHOLDS['error_rate_max']:
                issues.append("Background task failed to complete")

            return (
                f"CD cannot reliably execute background tasks. Issues: {', '.join(issues)}. "
                f"Recommendation: Use CD as orchestrator only, delegate execution to CC or external services."
            )

    def _write_outcome_lock(self, outcome: Dict[str, Any]):
        """Write outcome lock to disk"""
        OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)
        outcome_file = OUTCOME_LOCKS / f"CD_CAPABILITY_TEST_{self.experiment_id[:8]}.json"

        with open(outcome_file, 'w') as f:
            json.dump(outcome, f, indent=2)

        print(f"\n📝 Outcome Lock: {outcome_file}")

    def _display_results(self, outcome: Dict[str, Any]):
        """Display validation results"""
        metrics = outcome['metrics']
        compliance = outcome['threshold_compliance']

        print(f"\n{'='*80}")
        print(f"🔒 CD Capability Validation Complete")
        print(f"{'='*80}")
        print(f"SVC Decision: {outcome['svc_decision']}")

        print(f"\n📊 Golden Signals:")
        print(f"  UI Latency (p95): {metrics['latency_p95_ms']:.2f}ms [{compliance['latency_p95']}]")
        print(f"  UI Latency (mean): {metrics['latency_mean_ms']:.2f}ms ± {metrics['latency_std_ms']:.2f}ms")
        print(f"  Error Rate: {metrics['error_rate']:.1%} [{compliance['error_rate']}]")
        print(f"  CPU Saturation (p95): {metrics['saturation_cpu_p95']:.1f}% [{compliance['saturation_cpu']}]")

        print(f"\n💡 Interpretation:")
        print(f"  {outcome['interpretation']}")


def main():
    """Execute CD capability validation test"""
    try:
        validator = CDCapabilityValidator()
        outcome = validator.run_validation()

        # Exit code based on SVC decision
        exit(0 if outcome['svc_decision'] == 'PASS' else 1)

    except Exception as e:
        print(f"❌ Validation failed with exception: {e}")
        import traceback
        traceback.print_exc()
        exit(2)


if __name__ == '__main__':
    main()
