#!/usr/bin/env python3
"""
Regression Guardrails Demo: Manual Testing and Verification

Demonstrates how to manually trigger and test the regression guardrails system.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import sys
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Import guardrails systems
from automation.guardrails.monitoring_loop import MonitoringLoop
from phase1a_mvp_deployment import Phase1aMVPDeployment


def simulate_regression_scenario(scenario: str):
    """
    Simulate different regression scenarios for testing.

    Scenarios:
    - "win_rate_drop": Win rate drops to 35% (below 40% floor)
    - "fp_rate_spike": FP rate jumps to 20% (above 15% ceiling)
    - "clean_operation": Normal operation (48% win, 5% FP)
    """
    print("=" * 70)
    print(f"SCENARIO: {scenario.upper()}")
    print("=" * 70)

    # Initialize deployment and monitoring
    deployment = Phase1aMVPDeployment()
    loop = MonitoringLoop()

    # Define scenario parameters
    scenarios = {
        "win_rate_drop": {
            "hands_played": 100,
            "wins": 35,
            "losses": 65,
            "pushes": 0,
            "win_rate": 0.35,
            "fp_rate": 0.05,
            "expected_rollback": True,
            "description": "Win rate drops to 35% (below 40% floor)"
        },
        "fp_rate_spike": {
            "hands_played": 100,
            "wins": 48,
            "losses": 52,
            "pushes": 0,
            "win_rate": 0.48,
            "fp_rate": 0.20,
            "expected_rollback": True,
            "description": "FP rate spikes to 20% (above 15% ceiling)"
        },
        "clean_operation": {
            "hands_played": 100,
            "wins": 48,
            "losses": 52,
            "pushes": 0,
            "win_rate": 0.48,
            "fp_rate": 0.05,
            "expected_rollback": False,
            "description": "Normal operation (48% win, 5% FP)"
        }
    }

    if scenario not in scenarios:
        print(f"❌ Unknown scenario: {scenario}")
        print(f"Available: {list(scenarios.keys())}")
        return

    params = scenarios[scenario]

    print(f"\nDescription: {params['description']}")
    print(f"\nMetrics:")
    print(f"  Hands played: {params['hands_played']}")
    print(f"  Wins: {params['wins']}")
    print(f"  Losses: {params['losses']}")
    print(f"  Win rate: {params['win_rate']:.2%}")
    print(f"  FP rate: {params['fp_rate']:.2%}")
    print(f"  Expected rollback: {params['expected_rollback']}")

    # Record metrics using deployment system
    regression_detected, regression_reason = deployment.record_interval_metrics(
        hands_played=params["hands_played"],
        wins=params["wins"],
        losses=params["losses"],
        pushes=params["pushes"],
        fp_rate=params["fp_rate"],
        effect_size=0.20,  # Example effect size
        p_value=0.05  # Example p-value
    )

    print(f"\n{'='*70}")
    print("RESULT")
    print("=" * 70)

    if regression_detected:
        print(f"🚨 REGRESSION DETECTED")
        print(f"   Reason: {regression_reason}")
        print(f"   Rollback: EXECUTED")
    else:
        print(f"✅ NO REGRESSION")
        print(f"   System operating normally")

    # Check current state
    state = deployment.get_current_state()
    print(f"\nCurrent State:")
    print(f"  Feature flag enabled: {state['feature_flag']['enabled']}")
    print(f"  Total rollbacks: {state['rollback_count']}")

    print()


def manual_rollback_test():
    """
    Manually test the rollback mechanism (dry-run).
    """
    print("=" * 70)
    print("MANUAL ROLLBACK TEST (DRY-RUN)")
    print("=" * 70)

    from automation.guardrails.regression_detector import RegressionDetector

    detector = RegressionDetector()

    # Test rollback simulation
    test_hyp_id = "hyp_test_manual"
    print(f"\nTesting rollback for: {test_hyp_id}")

    rollback_ok = detector.simulate_rollback(test_hyp_id)

    if rollback_ok:
        print(f"✅ PASS: Rollback mechanism operational")
    else:
        print(f"⚠️  WARNING: Rollback test failed (this is OK if no test hypothesis exists)")

    print()


def check_guardrails_status():
    """
    Check current status of guardrails system.
    """
    print("=" * 70)
    print("GUARDRAILS STATUS CHECK")
    print("=" * 70)

    from automation.guardrails.regression_detector import RegressionDetector

    detector = RegressionDetector()

    # Calculate current metrics
    fpr, fpr_count = detector.calculate_false_positive_rate(24)
    pr, pr_count = detector.calculate_passage_rate(24)

    print(f"\nMetrics (last 24 hours):")
    print(f"  False Positive Rate: {fpr:.2%} (threshold: 15%)")
    print(f"  Passage Rate: {pr:.2%} (expected: 5-50%)")
    print(f"  Hypotheses evaluated: {fpr_count}")

    # Get recent alerts
    alerts = detector.get_alerts(hours=24)

    print(f"\nRecent Alerts: {len(alerts)}")
    for alert in alerts[:5]:  # Show last 5
        print(f"  - {alert['alert_type']}: {alert['message']}")

    # Check monitoring loop status
    loop = MonitoringLoop()
    status = loop.get_monitoring_status()

    print(f"\nMonitoring Status:")
    print(f"  Active: {status['monitoring_active']}")
    print(f"  Total metrics: {status['total_metrics']}")
    print(f"  Regression count: {status['regression_count']}")

    if status['latest_metric']:
        print(f"  Latest metric:")
        print(f"    Hands played: {status['latest_metric']['hands_played']}")
        print(f"    Win rate: {status['latest_metric']['win_rate']:.2%}")
        print(f"    FP rate: {status['latest_metric']['fp_rate']:.2%}")

    print()


def main():
    """Run guardrails demonstration."""
    print("=" * 70)
    print("REGRESSION GUARDRAILS DEMONSTRATION")
    print("=" * 70)
    print()

    # 1. Check current status
    check_guardrails_status()

    # 2. Test scenarios
    print("\n" + "=" * 70)
    print("SCENARIO TESTING")
    print("=" * 70)
    print()

    scenarios = [
        "clean_operation",  # Should NOT trigger rollback
        "win_rate_drop",    # Should trigger rollback
        "fp_rate_spike"     # Should trigger rollback
    ]

    for scenario in scenarios:
        simulate_regression_scenario(scenario)

    # 3. Manual rollback test
    manual_rollback_test()

    # 4. Final status check
    print("=" * 70)
    print("FINAL STATUS")
    print("=" * 70)
    print()
    check_guardrails_status()


if __name__ == "__main__":
    main()
