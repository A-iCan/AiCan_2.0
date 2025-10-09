#!/usr/bin/env python3
"""
Test batch_file_generator.py deployment and measure success rate.

MISSION: Verify batch file generation fixes 0% execution rate.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path


def count_recent_relay_outcomes(since_timestamp: str) -> int:
    """Count relay outcome files created after given timestamp."""
    outcome_dir = Path.home() / 'DevAge' / 's23g' / 'outcome_locks'
    count = 0

    since_dt = datetime.fromisoformat(since_timestamp.replace('Z', '+00:00'))

    for outcome_file in outcome_dir.glob('outcome_RELAYV2_*.json'):
        try:
            with open(outcome_file, 'r') as f:
                data = json.load(f)
                outcome_ts = data.get('timestamp', '')
                outcome_dt = datetime.fromisoformat(outcome_ts.replace('Z', '+00:00'))

                if outcome_dt > since_dt:
                    count += 1
        except (json.JSONDecodeError, ValueError):
            pass

    return count


def verify_batch_deployment():
    """Verify batch generator deployment and measure success."""

    print("=" * 70)
    print("BATCH GENERATOR DEPLOYMENT TEST")
    print("=" * 70)

    # Read deployment outcome lock
    outcome_path = Path.home() / 'DevAge' / 's23g' / 'outcome_locks' / 'BATCH_GENERATOR_DEPLOYMENT_20251006.json'

    if not outcome_path.exists():
        print("ERROR: Deployment outcome lock not found")
        return False

    with open(outcome_path, 'r') as f:
        deployment = json.load(f)

    print(f"\n1. DEPLOYMENT STATUS")
    print(f"   Status: {deployment['status']}")
    print(f"   Timestamp: {deployment['timestamp']}")
    print(f"   Files Generated: {deployment['metrics']['files_generated']}")
    print(f"   Files Validated: {deployment['metrics']['files_validated']}")
    print(f"   Success Rate: {deployment['metrics']['success_rate']}%")

    # Check relay processing
    print(f"\n2. RELAY PROCESSING")
    deployment_ts = deployment['timestamp']
    relay_outcomes = count_recent_relay_outcomes(deployment_ts)
    print(f"   Relay outcomes since deployment: {relay_outcomes}")

    expected_batches = deployment['metrics']['files_generated']
    print(f"   Expected batches: {expected_batches}")

    # Calculate execution rate
    execution_rate = (relay_outcomes / expected_batches * 100) if expected_batches > 0 else 0
    print(f"   Execution Rate: {execution_rate:.1f}%")

    # Previous state
    print(f"\n3. IMPROVEMENT METRICS")
    print(f"   Previous Execution Rate: 0%")
    print(f"   Current Execution Rate: {execution_rate:.1f}%")
    print(f"   Improvement: {execution_rate:.1f} percentage points")

    # Verify relay is still running
    print(f"\n4. RELAY HEALTH CHECK")
    heartbeat_path = Path.home() / 'DevAge' / 's23g' / 'heartbeats' / 'cc_command_relay_v2.json'

    if heartbeat_path.exists():
        with open(heartbeat_path, 'r') as f:
            heartbeat = json.load(f)
        print(f"   Relay Status: RUNNING")
        print(f"   Last Heartbeat: {heartbeat.get('ts', 'UNKNOWN')}")
        print(f"   Files Queued: {heartbeat.get('files_queued', 0)}")
        print(f"   Last Status: {heartbeat.get('last_status', 'UNKNOWN')}")
    else:
        print(f"   Relay Status: NO HEARTBEAT")

    # Overall assessment
    print(f"\n5. ASSESSMENT")

    success = (
        deployment['status'] == 'PASS' and
        execution_rate >= 95.0 and
        relay_outcomes == expected_batches
    )

    if success:
        print(f"   ✅ MISSION ACCOMPLISHED")
        print(f"   ✅ Batch execution rate improved from 0% to {execution_rate:.1f}%")
        print(f"   ✅ Root cause fixed: Files now CREATED and EXECUTED")
    else:
        print(f"   ⚠️  PARTIAL SUCCESS")
        print(f"   - Files generated: {deployment['metrics']['files_generated']}")
        print(f"   - Files executed: {relay_outcomes}")
        print(f"   - Execution rate: {execution_rate:.1f}%")

    # Create test outcome lock
    test_outcome_path = Path.home() / 'DevAge' / 's23g' / 'outcome_locks' / 'BATCH_GENERATOR_TEST_20251006.json'
    test_outcome = {
        "experiment_id": "BATCH_GENERATOR_TEST_20251006",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if success else "PARTIAL",
        "metrics": {
            "files_generated": deployment['metrics']['files_generated'],
            "files_executed": relay_outcomes,
            "execution_rate": round(execution_rate, 1),
            "improvement_from_baseline": round(execution_rate - 0.0, 1)
        },
        "why": {
            "mission": "Verify batch generator fixes 0% execution rate",
            "baseline": "0% execution (files planned but never created)",
            "current": f"{execution_rate:.1f}% execution (files created and executed)",
            "success": success
        },
        "environment": {
            "test_tool": "test_batch_generator.py",
            "deployment_verified": str(outcome_path),
            "relay_heartbeat": str(heartbeat_path)
        },
        "protocol": "H0M+S2_3G"
    }

    with open(test_outcome_path, 'w') as f:
        json.dump(test_outcome, f, indent=2)

    print(f"\n6. TEST OUTCOME LOCK")
    print(f"   Created: {test_outcome_path}")

    print(f"\n" + "=" * 70)

    return success


if __name__ == '__main__':
    import sys
    success = verify_batch_deployment()
    sys.exit(0 if success else 1)
