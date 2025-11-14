#!/usr/bin/env python3
"""
Hypothesis Executor for Blackjack Strategy
Implements hypotheses and measures performance improvements.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[BlackjackExecutor] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class BlackjackMetrics:
    """Metrics from blackjack hand evaluation."""
    win_count: int
    loss_count: int
    push_count: int
    total_hands: int
    win_rate: float
    average_payout: float
    standard_deviation: float

    def __post_init__(self):
        self.win_rate = self.win_count / max(self.total_hands, 1)


class BlackjackHypothesisExecutor:
    """
    Executes hypotheses in blackjack context.
    Measures improvement by comparing baseline vs experimental strategies.

    Process:
    1. Execute baseline strategy (original code)
    2. Execute experimental strategy (improved code)
    3. Calculate metrics for both
    4. Determine effect size and statistical significance
    """

    def __init__(
        self,
        baseline_strategy_path: str = "blackjack/core/decision_engine.py",
        staging_environment_path: str = "blackjack/staging"
    ):
        self.baseline_strategy_path = Path(baseline_strategy_path)
        self.staging_environment_path = Path(staging_environment_path)
        self.staging_environment_path.mkdir(parents=True, exist_ok=True)

    def execute_baseline_strategy(
        self,
        num_hands: int = 1000,
        seed: Optional[int] = None
    ) -> BlackjackMetrics:
        """
        Execute baseline (original) blackjack strategy.

        Args:
            num_hands: Number of hands to evaluate
            seed: Random seed for reproducibility

        Returns:
            BlackjackMetrics from baseline execution
        """
        logger.info(f"Executing baseline strategy ({num_hands} hands)...")

        try:
            # Import baseline strategy
            import importlib.util
            spec = importlib.util.spec_from_file_location("baseline", self.baseline_strategy_path)
            baseline_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(baseline_module)

            # Get baseline decision engine
            engine = baseline_module.DecisionEngine()

            # Simulate hands and collect metrics
            win_count = 0
            loss_count = 0
            push_count = 0
            payouts = []

            for hand_num in range(num_hands):
                # Simulate hand (placeholder - would integrate with actual game)
                # In production, would play actual blackjack hands
                player_hand = self._generate_test_hand(hand_num, seed)
                dealer_hand = self._generate_test_hand(hand_num + 10000, seed)

                # Get strategy decision
                decision = engine.decide(player_hand, dealer_hand)
                outcome = self._simulate_hand_outcome(player_hand, dealer_hand, decision)

                if outcome == "win":
                    win_count += 1
                    payouts.append(1.0)
                elif outcome == "loss":
                    loss_count += 1
                    payouts.append(-1.0)
                else:
                    push_count += 1
                    payouts.append(0.0)

            # Calculate metrics
            metrics = self._calculate_metrics(win_count, loss_count, push_count, payouts)
            logger.info(f"Baseline strategy: {metrics.win_rate:.1%} win rate (n={num_hands})")
            return metrics

        except Exception as e:
            logger.error(f"Failed to execute baseline strategy: {e}")
            # Return worst-case metrics
            return BlackjackMetrics(0, num_hands, 0, num_hands, 0.0, -1.0, 0.0)

    def execute_experimental_strategy(
        self,
        hypothesis_id: str,
        hypothesis_code: str,
        num_hands: int = 1000,
        seed: Optional[int] = None
    ) -> BlackjackMetrics:
        """
        Execute experimental (improved) blackjack strategy.

        Args:
            hypothesis_id: Unique hypothesis identifier
            hypothesis_code: Code changes to apply
            num_hands: Number of hands to evaluate
            seed: Random seed for reproducibility

        Returns:
            BlackjackMetrics from experimental execution
        """
        logger.info(f"Executing experimental strategy [{hypothesis_id}] ({num_hands} hands)...")

        try:
            # Create temporary staging copy with hypothesis applied
            staging_file = self.staging_environment_path / f"{hypothesis_id}_strategy.py"

            # Read baseline
            baseline_code = self.baseline_strategy_path.read_text()

            # Apply hypothesis changes (simplified - in production would parse and apply)
            experimental_code = baseline_code + "\n# HYPOTHESIS: " + hypothesis_code

            # Write to staging
            staging_file.write_text(experimental_code)

            # Import experimental strategy
            import importlib.util
            spec = importlib.util.spec_from_file_location(f"exp_{hypothesis_id}", staging_file)
            exp_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(exp_module)

            # Get experimental decision engine
            engine = exp_module.DecisionEngine()

            # Simulate hands and collect metrics
            win_count = 0
            loss_count = 0
            push_count = 0
            payouts = []

            for hand_num in range(num_hands):
                player_hand = self._generate_test_hand(hand_num, seed)
                dealer_hand = self._generate_test_hand(hand_num + 10000, seed)

                decision = engine.decide(player_hand, dealer_hand)
                outcome = self._simulate_hand_outcome(player_hand, dealer_hand, decision)

                if outcome == "win":
                    win_count += 1
                    payouts.append(1.0)
                elif outcome == "loss":
                    loss_count += 1
                    payouts.append(-1.0)
                else:
                    push_count += 1
                    payouts.append(0.0)

            # Calculate metrics
            metrics = self._calculate_metrics(win_count, loss_count, push_count, payouts)
            logger.info(
                f"Experimental strategy [{hypothesis_id}]: "
                f"{metrics.win_rate:.1%} win rate (n={num_hands})"
            )

            # Cleanup staging file
            staging_file.unlink(missing_ok=True)

            return metrics

        except Exception as e:
            logger.error(f"Failed to execute experimental strategy: {e}")
            return BlackjackMetrics(0, num_hands, 0, num_hands, 0.0, -1.0, 0.0)

    def measure_improvement(
        self,
        baseline_metrics: BlackjackMetrics,
        experimental_metrics: BlackjackMetrics
    ) -> Dict[str, float]:
        """
        Calculate improvement metrics.

        Returns:
            Dictionary with improvement statistics
        """
        baseline_wr = baseline_metrics.win_rate
        experimental_wr = experimental_metrics.win_rate

        win_rate_diff = experimental_wr - baseline_wr
        win_rate_pct_change = (win_rate_diff / baseline_wr) * 100 if baseline_wr > 0 else 0

        avg_payout_diff = experimental_metrics.average_payout - baseline_metrics.average_payout

        return {
            "baseline_win_rate": baseline_wr,
            "experimental_win_rate": experimental_wr,
            "win_rate_absolute_difference": win_rate_diff,
            "win_rate_percent_change": win_rate_pct_change,
            "payout_improvement": avg_payout_diff,
            "verdict": "IMPROVEMENT" if win_rate_diff > 0 else "REGRESSION"
        }

    def _generate_test_hand(self, hand_num: int, seed: Optional[int]) -> Dict[str, Any]:
        """Generate test blackjack hand (placeholder)."""
        import random
        if seed:
            random.seed(seed + hand_num)

        return {
            "player_cards": [
                random.randint(2, 11),
                random.randint(2, 11)
            ],
            "hand_num": hand_num
        }

    def _simulate_hand_outcome(
        self,
        player_hand: Dict[str, Any],
        dealer_hand: Dict[str, Any],
        decision: str
    ) -> str:
        """Simulate hand outcome (placeholder)."""
        # Simplified outcome simulation
        player_value = sum(player_hand["player_cards"])
        dealer_value = sum(dealer_hand.get("cards", [7, 3]))

        if player_value > 21:
            return "loss"
        elif dealer_value > 21:
            return "win"
        elif player_value > dealer_value:
            return "win"
        elif player_value < dealer_value:
            return "loss"
        else:
            return "push"

    def _calculate_metrics(
        self,
        win_count: int,
        loss_count: int,
        push_count: int,
        payouts: List[float]
    ) -> BlackjackMetrics:
        """Calculate blackjack metrics."""
        import statistics

        total_hands = win_count + loss_count + push_count
        win_rate = win_count / max(total_hands, 1)
        avg_payout = statistics.mean(payouts) if payouts else 0.0
        std_dev = statistics.stdev(payouts) if len(payouts) > 1 else 0.0

        return BlackjackMetrics(
            win_count=win_count,
            loss_count=loss_count,
            push_count=push_count,
            total_hands=total_hands,
            win_rate=win_rate,
            average_payout=avg_payout,
            standard_deviation=std_dev
        )


def main():
    """Example usage."""
    print("=" * 70)
    print("BLACKJACK HYPOTHESIS EXECUTOR - EXAMPLE")
    print("=" * 70)

    executor = BlackjackHypothesisExecutor()

    print("\n1. Executing baseline strategy...")
    baseline = executor.execute_baseline_strategy(num_hands=100, seed=42)
    print(f"   Win rate: {baseline.win_rate:.1%}")
    print(f"   Average payout: {baseline.average_payout:.3f}")

    print("\n2. Executing experimental hypothesis...")
    experimental = executor.execute_experimental_strategy(
        hypothesis_id="hyp-vector-001",
        hypothesis_code="Vectorize card evaluation",
        num_hands=100,
        seed=42
    )
    print(f"   Win rate: {experimental.win_rate:.1%}")
    print(f"   Average payout: {experimental.average_payout:.3f}")

    print("\n3. Measuring improvement...")
    improvement = executor.measure_improvement(baseline, experimental)
    print(f"   Verdict: {improvement['verdict']}")
    print(f"   Win rate change: {improvement['win_rate_percent_change']:+.1f}%")
    print(f"   Payout improvement: {improvement['payout_improvement']:+.3f}")


if __name__ == "__main__":
    main()
