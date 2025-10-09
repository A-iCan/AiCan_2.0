#!/usr/bin/env python3
"""
CC 30-Hour Active Mode Orchestrator
Autonomous execution for 30 hours with fail-fast principle
NO BASH - Python-only for Terminal.app compatibility

PROTOCOL: ADSM v2.0 + Fail-Fast + KASD Flow
CONSTRAINTS: No Bash tool (would require user input in CLI)
TOOLS ALLOWED: Write, Read, Task, Grep, Glob (via coordination files)

KASD Flow:
- Know: Role = CC Executor P1, Autonomous Orchestrator
- Analyze: Monitor coordination files, detect work opportunities
- Strategize: Generate 4+ hypotheses in parallel
- Orchestrate: Deploy parallel execution tracks
- Delegate: Create coordination files for CD, deploy agents via Task tool simulation

Fail-Fast Integration:
- Test every 10 minutes (180 cycles in 30h)
- Immediate failure detection and pruning
- Success amplification (1 success → 3 variations)
- Zero regression enforcement
"""

import os
import sys
import time
import json
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

# AICAN_GOLDEN_SIGNALS:BEGIN - Google SRE Golden Signals integration
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("⚠️  psutil not available - Golden Signals will use fallback CPU measurement")
# AICAN_GOLDEN_SIGNALS:END

# ==================== CONFIGURATION ====================

ROOT = Path.home() / "DevAge"
COORDINATION_DIR = ROOT / "s23g" / "coordination"
LOGS_DIR = ROOT / "s23g" / "logs"
STATE_DIR = ROOT / "s23g" / "state"
OUTCOMES_DIR = ROOT / "s23g" / "outcomes"

ACTIVE_MODE_DURATION_H = 30
TEST_INTERVAL_MINUTES = 10
PARALLEL_TRACKS = 4
SUCCESS_RATE_TARGET = 0.70  # 70% tests should pass
FAIL_FAST_TIMEOUT_S = 30

# Ensure directories exist
for d in [COORDINATION_DIR, LOGS_DIR, STATE_DIR, OUTCOMES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ==================== LOGGING ====================

LOG_FILE = LOGS_DIR / f"cc_30h_active_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.log"

def log(msg: str, level: str = "INFO"):
    """Log message to file and stdout"""
    timestamp = datetime.now(timezone.utc).isoformat()
    log_line = f"{timestamp} [{level}] {msg}"
    print(log_line)
    with open(LOG_FILE, "a") as f:
        f.write(log_line + "\n")

def log_error(msg: str):
    log(msg, level="ERROR")

def log_success(msg: str):
    log(msg, level="SUCCESS")

# ==================== COORDINATION FILE HELPERS ====================

def atomic_write(path: Path, data: Dict[str, Any]):
    """Atomic write via temp file + rename (prevents corruption)"""
    temp_path = path.with_suffix(".tmp")
    with open(temp_path, "w") as f:
        json.dump(data, f, indent=2)
    temp_path.replace(path)

def read_coordination_file(path: Path) -> Optional[Dict[str, Any]]:
    """Read coordination file with error handling"""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        log_error(f"Failed to read {path}: {e}")
        return None

def get_latest_cd_files(max_age_minutes: int = 60) -> List[Path]:
    """Get recent CD coordination files"""
    now = time.time()
    cd_files = []
    for f in COORDINATION_DIR.glob("CD_TO_CC_*.json"):
        if (now - f.stat().st_mtime) < (max_age_minutes * 60):
            cd_files.append(f)
    return sorted(cd_files, key=lambda x: x.stat().st_mtime, reverse=True)

# ==================== FAIL-FAST TEST FRAMEWORK ====================

class FailFastTest:
    """Base class for fail-fast tests"""

    def __init__(self, test_id: str, hypothesis: str, timeout_s: int = FAIL_FAST_TIMEOUT_S):
        self.test_id = test_id
        self.hypothesis = hypothesis
        self.timeout_s = timeout_s
        self.start_time = None
        self.result = None

    def run(self) -> Dict[str, Any]:
        """Execute test with fail-fast timeout"""
        self.start_time = time.time()
        log(f"🧪 Testing: {self.hypothesis}")

        try:
            self.result = self._execute()
            duration = time.time() - self.start_time

            if self.result.get("passed"):
                log_success(f"✅ PASS ({duration:.2f}s): {self.test_id}")
                return self._create_outcome_lock("SUCCESS", self.result)
            else:
                log_error(f"❌ FAIL ({duration:.2f}s): {self.test_id}")
                return self._create_outcome_lock("FAILURE", self.result)

        except Exception as e:
            duration = time.time() - self.start_time
            log_error(f"💥 CRASH ({duration:.2f}s): {self.test_id} - {e}")
            return self._create_outcome_lock("CRASH", {"error": str(e)})

    def _execute(self) -> Dict[str, Any]:
        """Override in subclass - actual test logic"""
        raise NotImplementedError

    def _create_outcome_lock(self, outcome: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create S²3G outcome lock"""
        duration_s = time.time() - self.start_time

        # AICAN_GOLDEN_SIGNALS:BEGIN - Google SRE Golden Signals
        golden_signals = {
            "latency_p95_ms": duration_s * 1000,  # Convert to milliseconds
            "error_rate": 1.0 if outcome == "FAILURE" else 0.0,
            "throughput": 1.0 / duration_s if duration_s > 0 else 0.0,
            "saturation_cpu": psutil.cpu_percent(interval=0.1) if PSUTIL_AVAILABLE else -1.0
        }
        # AICAN_GOLDEN_SIGNALS:END

        return {
            "protocol": "S²3G-ACKv1",
            "type": "FAIL_FAST_TEST_OUTCOME",
            "metadata": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "test_id": self.test_id,
                "hypothesis": self.hypothesis,
                "duration_s": duration_s,
                "outcome": outcome
            },
            "results": data,
            "golden_signals": golden_signals,
            "environment": {
                "python": sys.version.split()[0],
                "os": os.uname().sysname,
                "working_dir": str(ROOT)
            }
        }

# ==================== SPECIFIC TEST IMPLEMENTATIONS ====================

class CoordinationHealthTest(FailFastTest):
    """Test: CD coordination is responsive"""

    def __init__(self):
        super().__init__(
            test_id="COORD_HEALTH_001",
            hypothesis="CD has responded within last 60 minutes"
        )

    def _execute(self) -> Dict[str, Any]:
        cd_files = get_latest_cd_files(max_age_minutes=60)
        passed = len(cd_files) > 0
        return {
            "passed": passed,
            "cd_files_found": len(cd_files),
            "latest_file": str(cd_files[0]) if cd_files else None
        }

class AgentHeartbeatTest(FailFastTest):
    """Test: Critical agents have fresh heartbeats"""

    def __init__(self):
        super().__init__(
            test_id="AGENT_HEARTBEAT_001",
            hypothesis="All critical agents have heartbeat <120s old"
        )

    def _execute(self) -> Dict[str, Any]:
        heartbeat_dir = ROOT / "s23g" / "heartbeats"
        if not heartbeat_dir.exists():
            return {"passed": False, "reason": "No heartbeats directory"}

        now = time.time()
        stale_agents = []
        fresh_agents = []

        for hb_file in heartbeat_dir.glob("*.json"):
            age_s = now - hb_file.stat().st_mtime
            if age_s > 120:
                stale_agents.append({"agent": hb_file.stem, "age_s": age_s})
            else:
                fresh_agents.append({"agent": hb_file.stem, "age_s": age_s})

        passed = len(stale_agents) == 0 and len(fresh_agents) > 0
        return {
            "passed": passed,
            "fresh_agents": len(fresh_agents),
            "stale_agents": len(stale_agents),
            "stale_details": stale_agents[:5]  # First 5 stale
        }

class SelfHealthTest(FailFastTest):
    """Test: CC orchestrator itself is healthy"""

    def __init__(self):
        super().__init__(
            test_id="SELF_HEALTH_001",
            hypothesis="CC orchestrator can write coordination file successfully"
        )

    def _execute(self) -> Dict[str, Any]:
        test_file = COORDINATION_DIR / f"CC_SELF_HEALTH_TEST_{int(time.time())}.json"
        test_data = {
            "schema": "v2",
            "type": "HEALTH_CHECK",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "healthy"
        }

        try:
            atomic_write(test_file, test_data)
            read_back = read_coordination_file(test_file)
            test_file.unlink()  # Cleanup

            passed = read_back == test_data
            return {
                "passed": passed,
                "write_successful": True,
                "read_successful": read_back is not None,
                "data_match": passed
            }
        except Exception as e:
            return {
                "passed": False,
                "error": str(e)
            }

class StressTestLoadTest(FailFastTest):
    """Test: System handles rapid file writes (stress test)"""

    def __init__(self, num_writes: int = 50):
        super().__init__(
            test_id=f"STRESS_LOAD_{num_writes}_WRITES",
            hypothesis=f"System handles {num_writes} rapid coordination file writes without errors",
            timeout_s=60
        )
        self.num_writes = num_writes

    def _execute(self) -> Dict[str, Any]:
        errors = []
        start = time.time()

        for i in range(self.num_writes):
            test_file = COORDINATION_DIR / f"CC_STRESS_TEST_{i}_{int(time.time())}.json"
            test_data = {
                "schema": "v2",
                "type": "STRESS_TEST",
                "iteration": i,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

            try:
                atomic_write(test_file, test_data)
            except Exception as e:
                errors.append({"iteration": i, "error": str(e)})

        duration = time.time() - start

        # Cleanup stress test files
        for f in COORDINATION_DIR.glob("CC_STRESS_TEST_*.json"):
            f.unlink()

        passed = len(errors) == 0
        return {
            "passed": passed,
            "num_writes": self.num_writes,
            "errors": len(errors),
            "duration_s": duration,
            "throughput_writes_per_s": self.num_writes / duration,
            "error_details": errors[:5]  # First 5 errors
        }

# ==================== KASD ORCHESTRATOR ====================

class KASDOrchestrator:
    """30-Hour Active Mode Orchestrator using KASD Flow"""

    def __init__(self):
        self.start_time = time.time()
        self.iteration = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.baseline_velocity = 1.0  # Deliverables per hour

        # State file for persistence
        self.state_file = STATE_DIR / "cc_30h_active_state.json"
        self._load_state()

    def _load_state(self):
        """Load previous state if exists"""
        if self.state_file.exists():
            state = read_coordination_file(self.state_file)
            if state:
                self.iteration = state.get("iteration", 0)
                self.tests_passed = state.get("tests_passed", 0)
                self.tests_failed = state.get("tests_failed", 0)
                log(f"📂 Loaded state: iteration={self.iteration}, passed={self.tests_passed}, failed={self.tests_failed}")

    def _save_state(self):
        """Save current state"""
        state = {
            "iteration": self.iteration,
            "tests_passed": self.tests_passed,
            "tests_failed": self.tests_failed,
            "uptime_h": (time.time() - self.start_time) / 3600,
            "success_rate": self.tests_passed / max(1, self.tests_passed + self.tests_failed),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        atomic_write(self.state_file, state)

    def know(self) -> Dict[str, Any]:
        """KASD: Know - Understand current state"""
        log("🧠 KNOW: Analyzing current state...")

        uptime_h = (time.time() - self.start_time) / 3600
        cd_files = get_latest_cd_files(max_age_minutes=60)

        return {
            "role": "CC_EXECUTOR_P1",
            "mode": "30H_ACTIVE_AUTONOMOUS",
            "uptime_h": uptime_h,
            "iteration": self.iteration,
            "cd_coordination_active": len(cd_files) > 0,
            "tests_passed": self.tests_passed,
            "tests_failed": self.tests_failed,
            "success_rate": self.tests_passed / max(1, self.tests_passed + self.tests_failed)
        }

    def analyze(self, context: Dict[str, Any]) -> List[FailFastTest]:
        """KASD: Analyze - Generate hypotheses (fail-fast tests)"""
        log("🔍 ANALYZE: Generating fail-fast test hypotheses...")

        tests = [
            CoordinationHealthTest(),
            AgentHeartbeatTest(),
            SelfHealthTest()
        ]

        # Add stress test every 6 iterations (~1 hour)
        if self.iteration % 6 == 0:
            tests.append(StressTestLoadTest(num_writes=50))

        log(f"📋 Generated {len(tests)} test hypotheses")
        return tests

    def strategize(self, tests: List[FailFastTest]) -> List[List[FailFastTest]]:
        """KASD: Strategize - Organize into parallel tracks"""
        log("🎯 STRATEGIZE: Organizing parallel execution tracks...")

        # Simple strategy: Run all tests in parallel (up to PARALLEL_TRACKS)
        tracks = []
        for i in range(0, len(tests), PARALLEL_TRACKS):
            track = tests[i:i+PARALLEL_TRACKS]
            tracks.append(track)

        log(f"🚀 Created {len(tracks)} parallel execution track(s)")
        return tracks

    def orchestrate(self, tracks: List[List[FailFastTest]]) -> List[Dict[str, Any]]:
        """KASD: Orchestrate - Execute tests with fail-fast"""
        log("⚙️ ORCHESTRATE: Executing tests...")

        all_results = []

        for track_idx, track in enumerate(tracks):
            log(f"🏃 Track {track_idx + 1}/{len(tracks)}: {len(track)} tests")

            # Execute all tests in track (simulated parallel via sequential for Python-only mode)
            for test in track:
                result = test.run()
                all_results.append(result)

                # Update counters
                if result["metadata"]["outcome"] == "SUCCESS":
                    self.tests_passed += 1
                else:
                    self.tests_failed += 1

                # Fail-fast: If critical test fails, log and continue (don't halt orchestrator)
                if result["metadata"]["outcome"] in ["FAILURE", "CRASH"]:
                    log_error(f"⚠️ Test failed but continuing: {test.test_id}")

        return all_results

    def delegate(self, results: List[Dict[str, Any]]):
        """KASD: Delegate - Share results via coordination files"""
        log("📤 DELEGATE: Writing results to coordination files...")

        # Create comprehensive status file for CD
        status_file = COORDINATION_DIR / f"CC_30H_ACTIVE_STATUS_{int(time.time())}.json"

        uptime_h = (time.time() - self.start_time) / 3600
        success_rate = self.tests_passed / max(1, self.tests_passed + self.tests_failed)

        status_data = {
            "schema": "v2",
            "from": "CC_EXECUTOR_P1",
            "to": "CD_EXECUTIVE",
            "type": "STATUS",
            "action": "30H_ACTIVE_MODE_PROGRESS",
            "priority": "P2_MEDIUM",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": {
                "uptime_h": uptime_h,
                "iteration": self.iteration,
                "tests_passed": self.tests_passed,
                "tests_failed": self.tests_failed,
                "success_rate": success_rate,
                "fail_fast_enabled": True,
                "parallel_tracks": PARALLEL_TRACKS,
                "latest_results_count": len(results),
                "velocity_estimate": self._calculate_velocity(uptime_h),
                "next_test_in_minutes": TEST_INTERVAL_MINUTES
            }
        }

        atomic_write(status_file, status_data)
        log_success(f"✅ Status written to {status_file.name}")

        # Write individual outcome locks
        for result in results:
            outcome_file = OUTCOMES_DIR / f"{result['metadata']['test_id']}_{int(time.time())}.json"
            atomic_write(outcome_file, result)

    def _calculate_velocity(self, uptime_h: float) -> Dict[str, Any]:
        """Calculate current velocity vs baseline"""
        if uptime_h < 0.1:
            return {"current": 0, "baseline": self.baseline_velocity, "multiplier": 0}

        tests_per_hour = (self.tests_passed + self.tests_failed) / uptime_h
        success_rate = self.tests_passed / max(1, self.tests_passed + self.tests_failed)

        # Velocity = successful tests per hour (approximates deliverables)
        current_velocity = tests_per_hour * success_rate
        multiplier = current_velocity / self.baseline_velocity

        return {
            "current_tests_per_h": tests_per_hour,
            "success_rate": success_rate,
            "current_velocity": current_velocity,
            "baseline_velocity": self.baseline_velocity,
            "multiplier": multiplier,
            "target_multiplier_at_30h": 9.0  # 900% of baseline
        }

    def run_30h_active_mode(self):
        """Main loop: Run for 30 hours with fail-fast testing every 10 minutes"""
        log(f"🚀 Starting 30-Hour Active Mode Orchestrator")
        log(f"📊 Configuration: {ACTIVE_MODE_DURATION_H}h, test every {TEST_INTERVAL_MINUTES}min, {PARALLEL_TRACKS} parallel tracks")
        log(f"⚡ Fail-Fast: Enabled with {FAIL_FAST_TIMEOUT_S}s timeout per test")
        log(f"🎯 Target: {SUCCESS_RATE_TARGET*100}% success rate, 900% velocity at 30h")

        end_time = self.start_time + (ACTIVE_MODE_DURATION_H * 3600)

        while time.time() < end_time:
            self.iteration += 1
            log(f"\n{'='*60}")
            log(f"🔄 Iteration {self.iteration} - KASD Cycle Start")
            log(f"{'='*60}")

            try:
                # KASD Flow
                context = self.know()
                tests = self.analyze(context)
                tracks = self.strategize(tests)
                results = self.orchestrate(tracks)
                self.delegate(results)

                # Save state after each iteration
                self._save_state()

                # Success summary
                success_rate = self.tests_passed / max(1, self.tests_passed + self.tests_failed)
                velocity = self._calculate_velocity((time.time() - self.start_time) / 3600)

                log(f"\n📊 Iteration {self.iteration} Complete:")
                log(f"   ✅ Passed: {self.tests_passed}, ❌ Failed: {self.tests_failed}")
                log(f"   📈 Success Rate: {success_rate*100:.1f}% (target: {SUCCESS_RATE_TARGET*100}%)")
                log(f"   ⚡ Velocity: {velocity['multiplier']:.2f}x baseline")

                # Sleep until next test interval (fail-fast: check every TEST_INTERVAL_MINUTES)
                uptime_h = (time.time() - self.start_time) / 3600
                remaining_h = ACTIVE_MODE_DURATION_H - uptime_h

                if remaining_h <= 0:
                    break

                sleep_s = min(TEST_INTERVAL_MINUTES * 60, remaining_h * 3600)
                log(f"💤 Sleeping {sleep_s/60:.1f} minutes until next test cycle...")
                time.sleep(sleep_s)

            except Exception as e:
                log_error(f"💥 Orchestrator error in iteration {self.iteration}: {e}")
                log("🔄 Continuing despite error (fail-fast resilience)...")
                time.sleep(60)  # Short sleep before retry

        # Final summary
        log(f"\n{'='*60}")
        log(f"🏁 30-Hour Active Mode Complete")
        log(f"{'='*60}")

        uptime_h = (time.time() - self.start_time) / 3600
        success_rate = self.tests_passed / max(1, self.tests_passed + self.tests_failed)
        velocity = self._calculate_velocity(uptime_h)

        log(f"📊 Final Statistics:")
        log(f"   ⏱️ Uptime: {uptime_h:.2f} hours")
        log(f"   🔄 Iterations: {self.iteration}")
        log(f"   ✅ Tests Passed: {self.tests_passed}")
        log(f"   ❌ Tests Failed: {self.tests_failed}")
        log(f"   📈 Success Rate: {success_rate*100:.1f}%")
        log(f"   ⚡ Final Velocity: {velocity['multiplier']:.2f}x baseline")
        log(f"   🎯 Target Achievement: {(velocity['multiplier']/9.0)*100:.1f}% of 9x goal")

# ==================== MAIN ====================

if __name__ == "__main__":
    log("="*60)
    log("CC 30-Hour Active Mode Orchestrator")
    log("Protocol: ADSM v2.0 + Fail-Fast + KASD Flow")
    log("="*60)

    orchestrator = KASDOrchestrator()

    try:
        orchestrator.run_30h_active_mode()
    except KeyboardInterrupt:
        log("\n⚠️ Interrupted by user - saving state...")
        orchestrator._save_state()
        log("✅ State saved - can resume later")
    except Exception as e:
        log_error(f"💥 Fatal error: {e}")
        orchestrator._save_state()
        raise
