#!/usr/bin/env python3
"""
P1↔P2 Coordination Validation Script

Tests file-based coordination between P1 (CC) and P2 (CC) with latency measurement.
Required validation: <2s end-to-end coordination latency.

Protocol: 4-step ping/pong handshake
1. P1 writes PING file
2. P2 reads PING, writes PONG file
3. P1 reads PONG, measures latency
4. P1 writes CONFIRM, closes loop

SOP Compliance: Close-loop communication (Section 3.4)
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone

# Atomic JSON operations
try:
    from s23g.tools.safety.atomic_json import atomic_write_json, atomic_read_json
except ImportError:
    print("⚠️  WARNING: atomic_json not available, using fallback")
    def atomic_write_json(path, data):
        import tempfile
        import os
        tmp_path = f"{path}.tmp"
        with open(tmp_path, 'w') as f:
            json.dump(data, f, indent=2)
        os.rename(tmp_path, path)

    def atomic_read_json(path):
        with open(path) as f:
            return json.load(f)

COORD_DIR = Path.home() / "DevAge/s23g/coordination"
TIMEOUT_SECONDS = 5  # Target <2s, allow 5s max


def timestamp_utc():
    """Generate ISO 8601 UTC timestamp"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_p2_coordination():
    """
    Execute P1↔P2 ping/pong validation test

    Returns:
        dict: Validation results with latency_ms and status
    """
    test_id = f"P1_P2_PING_PONG_{int(time.time())}"
    ping_file = COORD_DIR / f"P1_TO_P2_PING_{test_id}.json"
    pong_file = COORD_DIR / f"P2_TO_P1_PONG_{test_id}.json"
    confirm_file = COORD_DIR / f"P1_TO_P2_CONFIRM_{test_id}.json"

    print(f"🔄 Starting P1↔P2 coordination validation: {test_id}")
    print(f"   Target latency: <2000ms")
    print(f"   Timeout: {TIMEOUT_SECONDS}s")

    # Step 1: P1 writes PING
    start_time = time.time()
    ping_data = {
        "schema": "v2",
        "task_id": test_id,
        "type": "VALIDATION_PING",
        "action": "RESPOND_WITH_PONG",
        "priority": "P1_HIGH",
        "timestamp": timestamp_utc(),
        "from": "P1_CC",
        "to": "P2_CC",
        "payload": {
            "test_type": "coordination_latency",
            "expected_response_file": str(pong_file),
            "timeout_seconds": TIMEOUT_SECONDS
        }
    }

    try:
        atomic_write_json(str(ping_file), ping_data)
        ping_time = time.time()
        print(f"✅ PING sent: {ping_file.name}")
        print(f"   Waiting for PONG at: {pong_file.name}")

        # Step 2: Wait for P2 PONG
        pong_received = False
        elapsed = 0

        while elapsed < TIMEOUT_SECONDS:
            if pong_file.exists():
                pong_data = atomic_read_json(str(pong_file))
                pong_time = time.time()
                latency_ms = int((pong_time - ping_time) * 1000)

                print(f"✅ PONG received: {pong_file.name}")
                print(f"   Latency: {latency_ms}ms")

                # Validate PONG structure
                if pong_data.get("type") == "VALIDATION_PONG":
                    pong_received = True

                    # Step 3: P1 writes CONFIRM
                    confirm_data = {
                        "schema": "v2",
                        "task_id": test_id,
                        "type": "VALIDATION_CONFIRM",
                        "timestamp": timestamp_utc(),
                        "from": "P1_CC",
                        "to": "P2_CC",
                        "payload": {
                            "loop_closed": True,
                            "latency_ms": latency_ms,
                            "status": "PASS" if latency_ms < 2000 else "WARN_SLOW"
                        }
                    }
                    atomic_write_json(str(confirm_file), confirm_data)
                    print(f"✅ CONFIRM sent: {confirm_file.name}")

                    # Validation result
                    result = {
                        "test_id": test_id,
                        "latency_ms": latency_ms,
                        "status": "PASS" if latency_ms < 2000 else "WARN_SLOW",
                        "target_met": latency_ms < 2000,
                        "timestamp": timestamp_utc()
                    }

                    print("\n📊 VALIDATION RESULT:")
                    print(f"   Status: {result['status']}")
                    print(f"   Latency: {latency_ms}ms (target: <2000ms)")
                    print(f"   Target Met: {result['target_met']}")

                    return result
                else:
                    print(f"❌ Invalid PONG structure: {pong_data.get('type')}")
                    break

            time.sleep(0.1)
            elapsed = time.time() - ping_time

        if not pong_received:
            print(f"\n❌ TIMEOUT: No PONG received after {TIMEOUT_SECONDS}s")
            return {
                "test_id": test_id,
                "latency_ms": int(elapsed * 1000),
                "status": "TIMEOUT",
                "target_met": False,
                "error": "P2 did not respond within timeout",
                "timestamp": timestamp_utc()
            }

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return {
            "test_id": test_id,
            "status": "ERROR",
            "error": str(e),
            "timestamp": timestamp_utc()
        }


def monitor_for_p2_bootstrap(timeout_seconds=60):
    """
    Monitor for P2_BOOTSTRAP.json appearance (indicates P2 CC deployed)

    Args:
        timeout_seconds: How long to wait for P2 deployment

    Returns:
        bool: True if P2 bootstrap detected, False if timeout
    """
    bootstrap_file = COORD_DIR / "P2_BOOTSTRAP.json"
    start = time.time()

    print(f"\n👀 Monitoring for P2 deployment...")
    print(f"   Looking for: {bootstrap_file}")
    print(f"   Timeout: {timeout_seconds}s")

    while (time.time() - start) < timeout_seconds:
        if bootstrap_file.exists():
            bootstrap = atomic_read_json(str(bootstrap_file))
            print(f"\n✅ P2 BOOTSTRAP DETECTED!")
            print(f"   Role: {bootstrap.get('role')}")
            print(f"   Agent: {bootstrap.get('agent')}")
            print(f"   TTY: {bootstrap.get('tty')}")
            return True

        time.sleep(1)

    print(f"\n⏰ Timeout: P2 not deployed within {timeout_seconds}s")
    return False


if __name__ == "__main__":
    print("=" * 70)
    print("P1↔P2 COORDINATION VALIDATION")
    print("=" * 70)

    # Check if P2 is deployed
    bootstrap_file = COORD_DIR / "P2_BOOTSTRAP.json"

    if not bootstrap_file.exists():
        print("\n⚠️  P2 not yet deployed (P2_BOOTSTRAP.json missing)")
        print("   Waiting for user to deploy P2 CC in iTerm...")

        if monitor_for_p2_bootstrap(timeout_seconds=300):
            print("\n✅ P2 deployed, proceeding with validation...")
            time.sleep(2)  # Give P2 time to initialize
        else:
            print("\n❌ Cannot validate: P2 deployment timeout")
            exit(1)

    # Run validation
    result = validate_p2_coordination()

    # Write outcome lock
    outcome_file = COORD_DIR.parent / "outcomes" / f"H0M_P2_COORDINATION_VALIDATION_{int(time.time())}.json"
    outcome_data = {
        "experiment_id": result["test_id"],
        "protocol": "H0M + Coordination Validation",
        "timestamp": timestamp_utc(),
        "hypothesis": {
            "H0": "P1↔P2 coordination latency ≥2000ms (baseline assumption)",
            "H1": "Multi-CC file coordination achieves <2000ms latency"
        },
        "treatment": {
            "method": "Ping/pong file-based coordination test",
            "independent_variable": "File write/read coordination",
            "dependent_variable": "end_to_end_latency_ms"
        },
        "results": result,
        "statistical_validation": {
            "hypothesis_test": "H0 REJECTED" if result.get("target_met") else "H0 ACCEPTED",
            "confidence": 1.0 if result.get("status") == "PASS" else 0.0,
            "note": "Single trial validation, not statistical n≥30 experiment"
        },
        "svc_decision": "SHIP" if result.get("target_met") else "VALIDATE"
    }

    atomic_write_json(str(outcome_file), outcome_data)
    print(f"\n📄 Outcome lock created: {outcome_file.name}")

    exit(0 if result.get("target_met") else 1)
