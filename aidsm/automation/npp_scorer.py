#!/usr/bin/env python3
"""
npp_scorer.py - Net New Performance (NNP) Scoring Calculator
AiCan Dev Scientific Method Framework
Implements NNP formula and KIO decision logic
"""

import argparse
import json
import sys
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class NNPScore:
    """Net New Performance score with metadata"""
    raw_score: float
    normalized_score: float
    decision: str
    baseline: float
    new_performance: float
    improvement_percent: float
    recommendation: str
    metadata: Dict[str, Any]


class NNPScorer:
    """Calculate and interpret NNP scores"""

    # Decision thresholds
    THRESHOLD_KEEP = 0.70      # NNP >= 0.70 → KEEP
    THRESHOLD_INTEGRATE = 0.40  # NNP >= 0.40 → INTEGRATE
    # NNP < 0.40 → OMIT

    def __init__(self, baseline: float = 0.25):
        """Initialize scorer with baseline performance

        Args:
            baseline: Baseline performance metric (0.0 to 1.0)
        """
        if not 0.0 <= baseline <= 1.0:
            raise ValueError(f"Baseline must be in [0.0, 1.0], got {baseline}")

        self.baseline = baseline

    def calculate(self, new_performance: float) -> NNPScore:
        """Calculate NNP score

        Formula: NNP = (new_performance - baseline) / (1 - baseline)

        Interpretation:
        - NNP = 1.0: Perfect improvement (new = 1.0)
        - NNP = 0.0: No improvement (new = baseline)
        - NNP < 0.0: Regression (new < baseline)

        Args:
            new_performance: New performance metric (0.0 to 1.0)

        Returns:
            NNPScore with decision and recommendation
        """
        if not 0.0 <= new_performance <= 1.0:
            raise ValueError(f"Performance must be in [0.0, 1.0], got {new_performance}")

        # Calculate raw NNP
        if self.baseline >= 1.0:
            raw_nnp = 0.0  # Already perfect baseline
        else:
            raw_nnp = (new_performance - self.baseline) / (1.0 - self.baseline)

        # Normalized score (clamp to [-1, 1] for display)
        normalized_nnp = max(-1.0, min(1.0, raw_nnp))

        # Improvement percentage
        if self.baseline > 0:
            improvement_pct = ((new_performance - self.baseline) / self.baseline) * 100
        else:
            improvement_pct = float('inf') if new_performance > 0 else 0.0

        # KIO decision logic
        decision = self._make_decision(raw_nnp)
        recommendation = self._generate_recommendation(raw_nnp, decision, new_performance)

        return NNPScore(
            raw_score=round(raw_nnp, 4),
            normalized_score=round(normalized_nnp, 4),
            decision=decision,
            baseline=self.baseline,
            new_performance=new_performance,
            improvement_percent=round(improvement_pct, 2),
            recommendation=recommendation,
            metadata={
                'threshold_keep': self.THRESHOLD_KEEP,
                'threshold_integrate': self.THRESHOLD_INTEGRATE,
                'formula': 'NNP = (new - baseline) / (1 - baseline)'
            }
        )

    def _make_decision(self, nnp: float) -> str:
        """Apply KIO decision logic

        Returns:
            "KEEP", "INTEGRATE", or "OMIT"
        """
        if nnp >= self.THRESHOLD_KEEP:
            return "KEEP"
        elif nnp >= self.THRESHOLD_INTEGRATE:
            return "INTEGRATE"
        else:
            return "OMIT"

    def _generate_recommendation(self, nnp: float, decision: str,
                                  new_performance: float) -> str:
        """Generate human-readable recommendation"""
        if decision == "KEEP":
            return (
                f"Deploy immediately. NNP {nnp:.4f} indicates strong improvement. "
                f"New performance ({new_performance:.4f}) significantly exceeds baseline "
                f"({self.baseline:.4f})."
            )
        elif decision == "INTEGRATE":
            return (
                f"Deploy with monitoring. NNP {nnp:.4f} shows moderate improvement. "
                f"Consider A/B testing or gradual rollout. Monitor for regressions."
            )
        else:
            if nnp < 0:
                return (
                    f"Reject - Performance regression detected. NNP {nnp:.4f} indicates "
                    f"new approach ({new_performance:.4f}) is worse than baseline "
                    f"({self.baseline:.4f}). Investigate root cause."
                )
            else:
                return (
                    f"Reject - Insufficient improvement. NNP {nnp:.4f} below threshold "
                    f"({self.THRESHOLD_INTEGRATE}). Consider alternative approaches or "
                    f"iterate on hypothesis."
                )

    def batch_calculate(self, performance_results: List[Dict[str, float]]) -> List[NNPScore]:
        """Calculate NNP for multiple results

        Args:
            performance_results: List of dicts with 'id' and 'performance' keys

        Returns:
            List of NNPScore objects, sorted by NNP descending
        """
        scores = []
        for result in performance_results:
            score = self.calculate(result['performance'])
            score.metadata['result_id'] = result.get('id', 'unknown')
            scores.append(score)

        # Sort by NNP descending
        scores.sort(key=lambda x: x.raw_score, reverse=True)
        return scores

    def to_json(self, score: NNPScore) -> str:
        """Convert score to JSON string"""
        return json.dumps(asdict(score), indent=2)

    def to_team_bus_format(self, score: NNPScore, context: Optional[Dict] = None) -> Dict:
        """Format score for Team Bus posting

        Returns:
            Dict suitable for gh issue comment --body
        """
        status_emoji = {
            'KEEP': '✅',
            'INTEGRATE': '⚠️',
            'OMIT': '❌'
        }

        return {
            'framework': 'AiDSM_v1.0',
            'metric': 'NNP',
            'score': score.normalized_score,
            'decision': score.decision,
            'status': f"{status_emoji.get(score.decision, '❓')} {score.decision}",
            'baseline': score.baseline,
            'new_performance': score.new_performance,
            'improvement_pct': score.improvement_percent,
            'recommendation': score.recommendation,
            'context': context or {}
        }


def main():
    parser = argparse.ArgumentParser(
        description="AiDSM NNP Scorer - Calculate Net New Performance scores"
    )
    parser.add_argument('--baseline', type=float, required=True,
                        help='Baseline performance (0.0 to 1.0)')
    parser.add_argument('--new', type=float, required=True,
                        help='New performance (0.0 to 1.0)')
    parser.add_argument('--output', help='Output JSON file path (optional)')
    parser.add_argument('--team-bus', action='store_true',
                        help='Format output for Team Bus posting')
    parser.add_argument('--batch', help='JSON file with multiple results to score')

    args = parser.parse_args()

    try:
        scorer = NNPScorer(baseline=args.baseline)

        if args.batch:
            # Batch mode
            with open(args.batch) as f:
                results = json.load(f)

            scores = scorer.batch_calculate(results)
            output_data = [asdict(s) for s in scores]
        else:
            # Single score mode
            score = scorer.calculate(args.new)

            if args.team_bus:
                output_data = scorer.to_team_bus_format(score)
            else:
                output_data = asdict(score)

        # Output
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(output_data, f, indent=2)
            print(f"[NNP_SCORER] Result saved to: {output_path}", file=sys.stderr)
        else:
            print(json.dumps(output_data, indent=2))

        # Exit with decision code
        if isinstance(output_data, dict):
            decision = output_data.get('decision', 'OMIT')
        else:
            decision = output_data[0].get('decision', 'OMIT')

        exit_code = 0 if decision in ['KEEP', 'INTEGRATE'] else 1
        sys.exit(exit_code)

    except Exception as e:
        print(f"[ERROR] NNP scorer failed: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()
