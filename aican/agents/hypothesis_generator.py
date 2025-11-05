#!/usr/bin/env python3
"""
Hypothesis Generator: Strategic Blackjack Optimization Hypotheses

Generates hypothesis variations for blackjack strategy improvement.
Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Generate testable hypotheses for Week 1 pilot (25 hypotheses)
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[HypothesisGenerator] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HypothesisGenerator:
    """
    Generate hypothesis variations for blackjack strategy testing.

    Week 1 Target: 25 hypotheses covering:
    - Hit threshold variations (13 hypotheses)
    - Doubling down rules (6 hypotheses)
    - Split rules (6 hypotheses)
    """

    def __init__(
        self,
        output_path: str = "automation/hypotheses/queue.jsonl",
        batch_size: int = 10,
        num_batches: int = 3
    ):
        self.output_path = Path(output_path)
        self.batch_size = batch_size
        self.num_batches = num_batches

        # Ensure output directory exists
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def generate_hit_threshold_hypotheses(self) -> List[Dict[str, Any]]:
        """
        Generate hypotheses varying hit thresholds.

        Baseline: Hit on hard 12-16, Stand on 17+
        Variations: Test different thresholds (11-17)
        """
        hypotheses = []

        # Test hit thresholds from 11 to 17
        for threshold in range(11, 18):
            hyp = {
                "id": f"hyp_hit_threshold_{threshold}",
                "category": "hit_threshold",
                "description": f"Hit on hard total < {threshold}, stand on >= {threshold}",
                "parameter": "hit_threshold",
                "value": threshold,
                "expected_improvement": "Optimize when to stop hitting",
                "code_patch": f'''
def hypothesis_strategy(player_hand, dealer_upcard):
    """Hit threshold = {threshold}"""
    from blackjack.core.game_engine import BasicStrategy

    player_value = player_hand.value()

    # Test hypothesis: hit on < {threshold}
    if player_value < {threshold}:
        return "H"  # Hit
    else:
        return "S"  # Stand
''',
                "baseline_comparison": "basic_strategy",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            hypotheses.append(hyp)

        return hypotheses

    def generate_doubling_hypotheses(self) -> List[Dict[str, Any]]:
        """
        Generate hypotheses for doubling down rules.

        Baseline: Double on 9, 10, 11
        Variations: Test doubling on different totals
        """
        hypotheses = []

        # Test doubling on different hand totals
        doubling_scenarios = [
            (8, "Double on soft/hard 8"),
            (9, "Double on soft/hard 9"),
            (10, "Double on soft/hard 10 (baseline)"),
            (11, "Double on soft/hard 11 (baseline)"),
            (12, "Double on soft/hard 12 (aggressive)"),
            ([9, 10, 11], "Double on 9-11 only (conservative)")
        ]

        for idx, (value, description) in enumerate(doubling_scenarios):
            if isinstance(value, list):
                double_on = f"in {value}"
                code_condition = f"player_value in {value}"
            else:
                double_on = f"== {value}"
                code_condition = f"player_value == {value}"

            hyp = {
                "id": f"hyp_double_{idx + 1}",
                "category": "doubling",
                "description": description,
                "parameter": "double_threshold",
                "value": value,
                "expected_improvement": "Optimize doubling down strategy",
                "code_patch": f'''
def hypothesis_strategy(player_hand, dealer_upcard):
    """Doubling: {description}"""
    from blackjack.core.game_engine import BasicStrategy

    player_value = player_hand.value()

    # Test hypothesis: double when {double_on}
    if {code_condition}:
        return "D"  # Double down

    # Fall back to basic strategy
    return BasicStrategy.get_recommendation(player_hand, dealer_upcard)
''',
                "baseline_comparison": "basic_strategy",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            hypotheses.append(hyp)

        return hypotheses

    def generate_split_hypotheses(self) -> List[Dict[str, Any]]:
        """
        Generate hypotheses for pair splitting rules.

        Baseline: Always split Aces and 8s
        Variations: Test splitting other pairs
        """
        hypotheses = []

        split_scenarios = [
            ("2,2", "Split 2s (conservative)"),
            ("3,3", "Split 3s"),
            ("6,6", "Split 6s"),
            ("7,7", "Split 7s"),
            ("9,9", "Split 9s (avoid 10)"),
            ("10,10", "Never split 10s (keep 20)")
        ]

        for idx, (pair, description) in enumerate(split_scenarios):
            card_value = pair.split(',')[0]

            hyp = {
                "id": f"hyp_split_{idx + 1}",
                "category": "splitting",
                "description": description,
                "parameter": "split_pairs",
                "value": pair,
                "expected_improvement": "Optimize pair splitting strategy",
                "code_patch": f'''
def hypothesis_strategy(player_hand, dealer_upcard):
    """Splitting: {description}"""
    from blackjack.core.game_engine import BasicStrategy

    # Check if we have a pair
    if len(player_hand.cards) == 2:
        card1_rank = player_hand.cards[0].rank
        card2_rank = player_hand.cards[1].rank

        # Test hypothesis: split {pair}
        if card1_rank == card2_rank and card1_rank == "{card_value}":
            return "P"  # Split pair

    # Fall back to basic strategy
    return BasicStrategy.get_recommendation(player_hand, dealer_upcard)
''',
                "baseline_comparison": "basic_strategy",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            hypotheses.append(hyp)

        return hypotheses

    def generate_daily_hypotheses(self) -> Dict[str, Any]:
        """
        Generate complete batch of hypotheses for Week 1.

        Returns:
            Summary dict with hypothesis count and paths
        """
        logger.info("=" * 70)
        logger.info("GENERATING WEEK 1 HYPOTHESES")
        logger.info("=" * 70)

        all_hypotheses = []

        # Generate hypothesis categories
        logger.info("Generating hit threshold hypotheses...")
        hit_hypotheses = self.generate_hit_threshold_hypotheses()
        all_hypotheses.extend(hit_hypotheses[:7])  # Take 7 hit threshold variations
        logger.info(f"  Generated {len(hit_hypotheses[:7])} hit threshold hypotheses")

        logger.info("Generating doubling hypotheses...")
        double_hypotheses = self.generate_doubling_hypotheses()
        all_hypotheses.extend(double_hypotheses)
        logger.info(f"  Generated {len(double_hypotheses)} doubling hypotheses")

        logger.info("Generating split hypotheses...")
        split_hypotheses = self.generate_split_hypotheses()
        all_hypotheses.extend(split_hypotheses)
        logger.info(f"  Generated {len(split_hypotheses)} split hypotheses")

        # Add more hit threshold variations to reach 25
        remaining = 25 - len(all_hypotheses)
        if remaining > 0:
            all_hypotheses.extend(hit_hypotheses[7:7+remaining])

        # Save to output file
        try:
            with open(self.output_path, 'w') as f:
                for hyp in all_hypotheses:
                    f.write(json.dumps(hyp) + '\n')

            logger.info(f"✅ Saved {len(all_hypotheses)} hypotheses to {self.output_path}")

        except Exception as e:
            logger.error(f"❌ Failed to save hypotheses: {e}")
            raise

        summary = {
            "status": "complete",
            "hypotheses_generated": len(all_hypotheses),
            "categories": {
                "hit_threshold": len([h for h in all_hypotheses if h["category"] == "hit_threshold"]),
                "doubling": len([h for h in all_hypotheses if h["category"] == "doubling"]),
                "splitting": len([h for h in all_hypotheses if h["category"] == "splitting"])
            },
            "output_path": str(self.output_path),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        logger.info("=" * 70)
        logger.info(f"GENERATION COMPLETE: {len(all_hypotheses)} hypotheses")
        logger.info("=" * 70)

        return summary


def main():
    """Generate hypotheses for Week 1 pilot."""
    generator = HypothesisGenerator(
        output_path="automation/hypotheses/queue.jsonl",
        batch_size=10,
        num_batches=3
    )

    summary = generator.generate_daily_hypotheses()

    print("\n📊 Generation Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
