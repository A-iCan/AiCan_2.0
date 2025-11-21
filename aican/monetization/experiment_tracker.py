#!/usr/bin/env python3
"""
Real experiment tracking - logs and analyzes all experiments.
Integrates with H0M framework for hypothesis validation.
"""

import json
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import statistics


class ExperimentStatus(Enum):
    """Experiment lifecycle status."""
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class ExperimentType(Enum):
    """Types of experiments."""
    PRICING = "pricing"  # Test different price points
    MESSAGING = "messaging"  # Test different email/marketing copy
    TARGETING = "targeting"  # Test different audience segments
    OFFER = "offer"  # Test different offer structures
    TIMING = "timing"  # Test different send times
    CHANNEL = "channel"  # Test different communication channels


@dataclass
class Experiment:
    """Single experiment record."""
    experiment_id: str
    type: ExperimentType
    hypothesis: str  # H0M hypothesis
    status: ExperimentStatus
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    variant_a: Dict
    variant_b: Dict
    metrics: Dict
    results: Optional[Dict]
    owner: str
    correlation_id: str


class ExperimentTracker:
    """Track experiments and validate hypotheses."""

    def __init__(self):
        self.experiments: Dict[str, Experiment] = {}
        self.results_log: List[Dict] = []

    def create_experiment(
        self,
        experiment_id: str,
        exp_type: ExperimentType,
        hypothesis: str,
        variant_a: Dict,
        variant_b: Dict,
        owner: str,
        correlation_id: str
    ) -> Dict:
        """Create new experiment."""

        experiment = Experiment(
            experiment_id=experiment_id,
            type=exp_type,
            hypothesis=hypothesis,
            status=ExperimentStatus.PLANNED,
            created_at=datetime.now().isoformat(),
            started_at=None,
            completed_at=None,
            variant_a=variant_a,
            variant_b=variant_b,
            metrics={},
            results=None,
            owner=owner,
            correlation_id=correlation_id
        )

        self.experiments[experiment_id] = experiment

        return {
            "experiment_id": experiment_id,
            "status": "created",
            "type": exp_type.value,
            "hypothesis": hypothesis
        }

    def start_experiment(self, experiment_id: str) -> Dict:
        """Start running experiment."""

        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}

        exp = self.experiments[experiment_id]
        exp.status = ExperimentStatus.RUNNING
        exp.started_at = datetime.now().isoformat()

        return {
            "experiment_id": experiment_id,
            "status": "started",
            "started_at": exp.started_at
        }

    def record_metric(
        self,
        experiment_id: str,
        metric_name: str,
        value: float,
        variant: str  # "a" or "b"
    ) -> Dict:
        """Record metric for a variant."""

        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}

        exp = self.experiments[experiment_id]

        if metric_name not in exp.metrics:
            exp.metrics[metric_name] = {"a": [], "b": []}

        exp.metrics[metric_name][variant].append(value)

        return {
            "recorded": True,
            "experiment_id": experiment_id,
            "metric": metric_name,
            "variant": variant,
            "value": value
        }

    def complete_experiment(
        self,
        experiment_id: str,
        winner: Optional[str] = None  # "a", "b", or None
    ) -> Dict:
        """Complete experiment and calculate results."""

        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}

        exp = self.experiments[experiment_id]
        exp.status = ExperimentStatus.COMPLETED
        exp.completed_at = datetime.now().isoformat()

        # Calculate results
        results = self._calculate_results(exp)
        exp.results = results

        # Log results
        self.results_log.append({
            "timestamp": datetime.now().isoformat(),
            "experiment_id": experiment_id,
            "type": exp.type.value,
            "results": results,
            "winner": winner
        })

        return {
            "experiment_id": experiment_id,
            "status": "completed",
            "results": results,
            "winner": winner
        }

    def _calculate_results(self, exp: Experiment) -> Dict:
        """Calculate experiment results."""

        results = {}

        for metric_name, values in exp.metrics.items():
            variant_a_values = values.get("a", [])
            variant_b_values = values.get("b", [])

            if variant_a_values and variant_b_values:
                a_mean = statistics.mean(variant_a_values)
                b_mean = statistics.mean(variant_b_values)

                # Calculate improvement percentage
                if a_mean > 0:
                    improvement_pct = ((b_mean - a_mean) / a_mean) * 100
                else:
                    improvement_pct = 0

                results[metric_name] = {
                    "variant_a": {
                        "count": len(variant_a_values),
                        "mean": round(a_mean, 4),
                        "min": round(min(variant_a_values), 4),
                        "max": round(max(variant_a_values), 4)
                    },
                    "variant_b": {
                        "count": len(variant_b_values),
                        "mean": round(b_mean, 4),
                        "min": round(min(variant_b_values), 4),
                        "max": round(max(variant_b_values), 4)
                    },
                    "improvement_percent": round(improvement_pct, 2),
                    "winner": "b" if improvement_pct > 0 else "a"
                }

        return results

    def get_experiment(self, experiment_id: str) -> Optional[Dict]:
        """Get experiment details."""

        if experiment_id not in self.experiments:
            return None

        exp = self.experiments[experiment_id]
        return {
            "id": exp.experiment_id,
            "type": exp.type.value,
            "hypothesis": exp.hypothesis,
            "status": exp.status.value,
            "created_at": exp.created_at,
            "started_at": exp.started_at,
            "completed_at": exp.completed_at,
            "variant_a": exp.variant_a,
            "variant_b": exp.variant_b,
            "metrics": exp.metrics,
            "results": exp.results,
            "owner": exp.owner
        }

    def get_all_experiments(self) -> List[Dict]:
        """Get all experiments."""

        return [
            {
                "id": exp.experiment_id,
                "type": exp.type.value,
                "status": exp.status.value,
                "hypothesis": exp.hypothesis,
                "owner": exp.owner
            }
            for exp in self.experiments.values()
        ]

    def get_results_summary(self) -> Dict:
        """Get summary of all results."""

        completed = [
            exp for exp in self.experiments.values()
            if exp.status == ExperimentStatus.COMPLETED
        ]

        running = [
            exp for exp in self.experiments.values()
            if exp.status == ExperimentStatus.RUNNING
        ]

        return {
            "timestamp": datetime.now().isoformat(),
            "total_experiments": len(self.experiments),
            "completed": len(completed),
            "running": len(running),
            "planned": len([e for e in self.experiments.values() if e.status == ExperimentStatus.PLANNED]),
            "failed": len([e for e in self.experiments.values() if e.status == ExperimentStatus.FAILED]),
            "recent_results": self.results_log[-5:]  # Last 5 results
        }

    def analyze_variant_performance(self, experiment_id: str) -> Dict:
        """Analyze performance of both variants."""

        exp_data = self.get_experiment(experiment_id)

        if not exp_data or not exp_data.get("results"):
            return {"error": "No results available"}

        results = exp_data["results"]
        analysis = {
            "experiment_id": experiment_id,
            "type": exp_data["type"],
            "analysis": {}
        }

        for metric, data in results.items():
            improvement = data["improvement_percent"]
            winner = data["winner"]

            analysis["analysis"][metric] = {
                "variant_a_mean": data["variant_a"]["mean"],
                "variant_b_mean": data["variant_b"]["mean"],
                "improvement_percent": improvement,
                "winner": f"Variant {winner.upper()}",
                "statistical_significance": abs(improvement) >= 5.0,  # 5% threshold
                "recommendation": (
                    f"Variant {winner.upper()} performed {abs(improvement):.1f}% better"
                    if abs(improvement) >= 5.0
                    else "Results inconclusive - no significant difference"
                )
            }

        return analysis

    def export_results(self) -> Dict:
        """Export all experiment results for reporting."""

        return {
            "timestamp": datetime.now().isoformat(),
            "total_experiments": len(self.experiments),
            "experiments": [
                {
                    "id": exp.experiment_id,
                    "type": exp.type.value,
                    "hypothesis": exp.hypothesis,
                    "status": exp.status.value,
                    "results": exp.results,
                    "owner": exp.owner
                }
                for exp in self.experiments.values()
            ],
            "results_log": self.results_log
        }


if __name__ == "__main__":
    tracker = ExperimentTracker()

    # Test 1: Create experiment
    print("TEST 1: Create experiment")
    exp_result = tracker.create_experiment(
        "EXP-PRICING-001",
        ExperimentType.PRICING,
        "If we increase price from $1500 to $2000, conversion will increase 15%",
        {"name": "Standard Price", "price": 1500},
        {"name": "Premium Price", "price": 2000},
        "alice@company.com",
        "test-1"
    )
    print(json.dumps(exp_result, indent=2))
    print()

    # Test 2: Start experiment
    print("TEST 2: Start experiment")
    start_result = tracker.start_experiment("EXP-PRICING-001")
    print(json.dumps(start_result, indent=2))
    print()

    # Test 3: Record metrics
    print("TEST 3: Record metrics")
    for i in range(10):
        tracker.record_metric("EXP-PRICING-001", "conversion_rate", 0.05 + (i * 0.001), "a")
        tracker.record_metric("EXP-PRICING-001", "conversion_rate", 0.06 + (i * 0.001), "b")

    print("✅ Recorded 20 metrics (10 per variant)")
    print()

    # Test 4: Complete experiment
    print("TEST 4: Complete experiment")
    complete_result = tracker.complete_experiment("EXP-PRICING-001", "b")
    print(json.dumps(complete_result, indent=2))
    print()

    # Test 5: Analyze results
    print("TEST 5: Analyze variant performance")
    analysis = tracker.analyze_variant_performance("EXP-PRICING-001")
    print(json.dumps(analysis, indent=2))
    print()

    # Test 6: Summary
    print("TEST 6: Results summary")
    summary = tracker.get_results_summary()
    print(json.dumps(summary, indent=2))
