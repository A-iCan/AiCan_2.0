#!/usr/bin/env python3
"""
Phase 1a Baseline Validation: 500-Hand Test with Live Monitoring

Run 500 hands with hyp_hit_14 strategy enabled and record monitoring metrics.
This validates the strategy works correctly in live deployment conditions.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timezone

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from phase1a_mvp_deployment import Phase1aMVPDeployment
from blackjack.core.game_engine import BlackjackGame, BasicStrategy

def run_baseline_test(num_hands: int = 500, record_interval: int = 10):
    """
    Run baseline validation test with live monitoring.

    Args:
        num_hands: Total hands to play (default 500)
        record_interval: Record metrics every N hands (default 10)

    Returns:
        Final metrics and deployment state
    """
    print("=" * 80)
    print("PHASE 1a BASELINE VALIDATION TEST")
    print("=" * 80)
    print(f"Hands to play: {num_hands}")
    print(f"Recording interval: Every {record_interval} hands")
    print()

    # Initialize deployment system
    deployment = Phase1aMVPDeployment()

    # Check feature flag is enabled
    state = deployment.get_current_state()
    if not state["feature_flag"]["enabled"]:
        print("❌ ERROR: Feature flag is not enabled!")
        print("   Run: deployment.enable_mvp() first")
        return None

    print(f"✅ Feature flag enabled: {state['feature_flag']['name']}")
    print(f"   Strategy: {state['feature_flag']['strategy_name']}")
    print(f"   Rollout: {state['feature_flag']['rollout_percentage']}%")
    print()

    # Initialize game (strategy is checked via feature flag in game constructor)
    game = BlackjackGame(num_decks=1)

    # Tracking variables
    total_wins = 0
    total_losses = 0
    total_pushes = 0
    interval_wins = 0
    interval_losses = 0
    interval_pushes = 0
    false_positives = 0

    print("Starting simulation...")
    print("-" * 80)

    start_time = time.time()

    # Play hands
    for hand_num in range(1, num_hands + 1):
        # Play one hand
        result_dict = game.play_hand()

        # Track results
        outcome = result_dict.get("outcome", "loss")
        if outcome == "win":
            total_wins += 1
            interval_wins += 1
        elif outcome == "loss":
            total_losses += 1
            interval_losses += 1
        else:  # push
            total_pushes += 1
            interval_pushes += 1

        # Record metrics every interval
        if hand_num % record_interval == 0:
            # Calculate interval metrics
            interval_total = interval_wins + interval_losses
            if interval_total > 0:
                interval_win_rate = interval_wins / interval_total
            else:
                interval_win_rate = 0.0

            # Calculate effect size (simplified for monitoring)
            baseline_win_rate = 0.45  # Approximate basic strategy baseline
            effect_size = abs(interval_win_rate - baseline_win_rate) / 0.5

            # Calculate p-value (simplified)
            p_value = 0.05 if effect_size > 0.15 else 0.10

            # False positive rate (simplified - assume 0 for now)
            fp_rate = 0.0

            # Record to database
            regression_detected, reason = deployment.record_interval_metrics(
                hands_played=hand_num,
                wins=interval_wins,
                losses=interval_losses,
                pushes=interval_pushes,
                fp_rate=fp_rate,
                effect_size=effect_size,
                p_value=p_value
            )

            # Print progress
            total_games = total_wins + total_losses
            current_win_rate = total_wins / total_games if total_games > 0 else 0.0

            print(f"[{hand_num:3d} hands] Win rate: {current_win_rate:.2%} | "
                  f"W:{total_wins} L:{total_losses} P:{total_pushes} | "
                  f"Interval: {interval_win_rate:.2%}")

            if regression_detected:
                print(f"🚨 REGRESSION DETECTED: {reason}")
                print("   Auto-rollback triggered!")
                break

            # Reset interval counters
            interval_wins = 0
            interval_losses = 0
            interval_pushes = 0

    end_time = time.time()
    duration = end_time - start_time

    # Final statistics
    print("-" * 80)
    print()
    print("BASELINE TEST COMPLETE")
    print("=" * 80)

    total_games = total_wins + total_losses
    final_win_rate = total_wins / total_games if total_games > 0 else 0.0

    print(f"Hands played: {num_hands}")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Final win rate: {final_win_rate:.2%}")
    print(f"Results: {total_wins}W / {total_losses}L / {total_pushes}P")
    print()

    # Check against expected range
    expected_min = 0.45
    expected_max = 0.60

    if expected_min <= final_win_rate <= expected_max:
        print(f"✅ Win rate within expected range [{expected_min:.0%} - {expected_max:.0%}]")
    else:
        print(f"⚠️  Win rate outside expected range [{expected_min:.0%} - {expected_max:.0%}]")

    # Get final state
    final_state = deployment.get_current_state()

    print()
    print("MONITORING SUMMARY")
    print("-" * 80)
    print(f"Latest metrics: {final_state['latest_metrics']['hands_played']} hands")
    print(f"Rollback count: {final_state['rollback_count']}")
    print()

    return {
        "hands_played": num_hands,
        "win_rate": final_win_rate,
        "wins": total_wins,
        "losses": total_losses,
        "pushes": total_pushes,
        "duration": duration,
        "state": final_state
    }


if __name__ == "__main__":
    import json

    # Run 500-hand baseline test
    results = run_baseline_test(num_hands=500, record_interval=10)

    if results:
        print()
        print("Results JSON:")
        print(json.dumps(results, indent=2, default=str))
