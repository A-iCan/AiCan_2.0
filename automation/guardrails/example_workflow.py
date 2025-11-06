#!/usr/bin/env python3
"""
Complete Workflow Example: Phase 1a with Regression Guardrails

Demonstrates the full cycle:
1. Enable MVP hypothesis
2. Run gameplay with monitoring
3. Detect regression (if any)
4. Automatic rollback (if triggered)

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from blackjack.core.game_engine import BlackjackGame
from phase1a_mvp_deployment import Phase1aMVPDeployment
from automation.guardrails.monitoring_loop import MonitoringLoop


def run_complete_workflow():
    """
    Execute complete Phase 1a workflow with regression guardrails.
    """
    print("=" * 70)
    print("PHASE 1a COMPLETE WORKFLOW WITH REGRESSION GUARDRAILS")
    print("=" * 70)
    print()

    # Step 1: Initialize deployment and monitoring
    print("Step 1: Initialize deployment and monitoring")
    print("-" * 70)
    deployment = Phase1aMVPDeployment()
    loop = MonitoringLoop()
    print("✅ Deployment initialized")
    print("✅ Monitoring loop initialized")
    print()

    # Step 2: Check initial state
    print("Step 2: Check initial state")
    print("-" * 70)
    state = deployment.get_current_state()
    print(f"Feature flag enabled: {state['feature_flag']['enabled']}")
    print(f"Hypothesis: {state['feature_flag']['hypothesis_id']}")
    print(f"Strategy: {state['feature_flag']['strategy_name']}")
    print(f"Rollback count: {state['rollback_count']}")
    print()

    # Step 3: Enable MVP (optional - can run with disabled flag too)
    print("Step 3: Enable MVP hypothesis")
    print("-" * 70)
    # deployment.enable_mvp(rollout_percentage=1, approved_by="example_workflow")
    print("⚠️  Skipping enable for demo (run with disabled flag)")
    print("   To enable: deployment.enable_mvp(rollout_percentage=1)")
    print()

    # Step 4: Create game with monitoring
    print("Step 4: Create blackjack game with monitoring")
    print("-" * 70)
    game = BlackjackGame()
    print("✅ Game engine initialized")
    print("   Strategy: BasicStrategy (feature flag disabled)")
    print()

    # Step 5: Run gameplay session with monitoring
    print("Step 5: Run gameplay session (100 hands)")
    print("-" * 70)
    print("Monitoring configuration:")
    print("  - Metrics recorded every 10 hands")
    print("  - Regression check after each metric")
    print("  - Auto-rollback if win_rate < 40% OR fp_rate > 15%")
    print()

    stats = game.play_session(
        num_hands=100,
        seed=42,  # Reproducible results
        deployment=deployment,
        monitoring_interval=10
    )

    print("Session complete!")
    print(f"  Hands played: {stats['hands_played']}")
    print(f"  Wins: {stats['wins']} ({stats['wins']/stats['hands_played']:.1%})")
    print(f"  Losses: {stats['losses']} ({stats['losses']/stats['hands_played']:.1%})")
    print(f"  Pushes: {stats['pushes']} ({stats['pushes']/stats['hands_played']:.1%})")
    print(f"  Win rate: {stats['win_rate']:.2%}")
    print(f"  Total payout: {stats['total_payout']:.1f}")
    print()

    # Step 6: Check monitoring status
    print("Step 6: Check monitoring status")
    print("-" * 70)
    monitoring_status = loop.get_monitoring_status()
    print(f"Monitoring active: {monitoring_status['monitoring_active']}")
    print(f"Total metrics recorded: {monitoring_status['total_metrics']}")
    print(f"Regressions detected: {monitoring_status['regression_count']}")

    if monitoring_status['latest_metric']:
        latest = monitoring_status['latest_metric']
        print(f"\nLatest metric:")
        print(f"  Hands played: {latest['hands_played']}")
        print(f"  Win rate: {latest['win_rate']:.2%}")
        print(f"  FP rate: {latest['fp_rate']:.2%}")
        print(f"  Regression: {latest['regression_detected']}")
    print()

    # Step 7: Check final state
    print("Step 7: Check final deployment state")
    print("-" * 70)
    final_state = deployment.get_current_state()
    print(f"Feature flag enabled: {final_state['feature_flag']['enabled']}")
    print(f"Total rollbacks: {final_state['rollback_count']}")

    if final_state['rollback_count'] > state['rollback_count']:
        print(f"\n⚠️  ROLLBACK OCCURRED during session")
        print(f"   Rollbacks: {state['rollback_count']} → {final_state['rollback_count']}")
    else:
        print(f"\n✅ NO ROLLBACK - Clean operation")
    print()

    # Step 8: Summary
    print("=" * 70)
    print("WORKFLOW SUMMARY")
    print("=" * 70)
    print(f"Hands played: {stats['hands_played']}")
    print(f"Win rate: {stats['win_rate']:.2%}")
    print(f"Metrics recorded: {monitoring_status['total_metrics']}")
    print(f"Regressions: {monitoring_status['regression_count']}")
    print(f"Rollbacks: {final_state['rollback_count']}")
    print()

    if stats['win_rate'] >= 0.40:
        print("✅ RESULT: System operating within acceptable range")
    else:
        print("🚨 RESULT: Performance below threshold (rollback would trigger)")
    print()

    return stats, monitoring_status, final_state


if __name__ == "__main__":
    run_complete_workflow()
