#!/usr/bin/env python3
"""
Scientific Method API - H0M + KIO Decision Framework

Implements the [A]iCan Dev Scientific Method with:
- H0M (Hypothesis-Outcome-Measurement) validation
- KIO (Keep / Integrate / Omit) decisions based on NNP
- Automated experiment registry management
- Statistical rigor from ExperimentValidator

Usage:
    from aican.science.scientific_method import ScientificMethod, MetricSpec

    # Initialize
    method = ScientificMethod(workspace="/home/user/AiCan_2.0")

    # Define experiment
    experiment = method.create_experiment(
        hypothesis_id="H1",
        description="CG orchestrator improves coordination reliability",
        metrics=[
            MetricSpec(
                name="idempotency_rate",
                baseline=60.0,
                target=95.0,
                direction="higher_is_better",
                weight=0.30
            ),
            # ... more metrics
        ]
    )

    # Run experiment and collect data
    # ... collect baseline and variant measurements ...

    # Validate and get decision
    result = method.evaluate_experiment(
        experiment_id="H1/E1",
        baseline_data={"idempotency_rate": [...]},
        variant_data={"idempotency_rate": [...]}
    )

    # Decision
    if result.decision == "KEEP":
        print("✅ Deploy to production")
    elif result.decision == "INTEGRATE":
        print("⚠️  Conditional use, more testing")
    else:
        print("❌ Rollback, archive learnings")
"""

import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

from aican.science.statistical_validation import (
    ExperimentValidator,
    ValidationResult,
    ExperimentStatus
)


class KIODecision(str, Enum):
    """KIO decision based on NNP score."""
    KEEP = "KEEP"  # NNP ≥ 0.70 - Deploy to production
    INTEGRATE = "INTEGRATE"  # NNP 0.40-0.69 - Conditional use
    OMIT = "OMIT"  # NNP < 0.40 - Rollback, archive


@dataclass
class MetricSpec:
    """Specification for a single metric."""
    name: str
    baseline: float
    target: float
    direction: str  # "higher_is_better" or "lower_is_better"
    weight: float = 1.0  # Weight for NNP calculation


@dataclass
class ExperimentResult:
    """Complete experiment result with KIO decision."""
    experiment_id: str
    hypothesis: str
    status: ExperimentStatus
    decision: KIODecision
    nnp: float  # Net New Positive score
    metrics: Dict[str, Any]
    statistical_validation: Optional[ValidationResult]
    reason: str
    recommendation: str
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        d = asdict(self)
        d['status'] = self.status.value if isinstance(self.status, ExperimentStatus) else self.status
        d['decision'] = self.decision.value if isinstance(self.decision, KIODecision) else self.decision
        if self.statistical_validation:
            d['statistical_validation'] = {
                'accepted': self.statistical_validation.accepted,
                'p_value': self.statistical_validation.p_value,
                'effect_size': self.statistical_validation.effect_size,
                'reason': self.statistical_validation.reason
            }
        return d


class ScientificMethod:
    """
    Scientific Method API implementing H0M + KIO decision framework.

    Automates the full experimental lifecycle:
    1. Hypothesis definition (H)
    2. Experiment design (H/E-ID)
    3. Outcome measurement (M)
    4. Statistical validation
    5. KIO decision based on NNP

    Based on:
    - H0M: Hypothesis-Outcome-Measurement
    - KIO: Keep (NNP≥0.70) / Integrate (0.40-0.69) / Omit (<0.40)
    - F²S²: Fast, Safe, Simple, Scalable
    """

    # KIO thresholds
    KEEP_THRESHOLD = 0.70
    INTEGRATE_THRESHOLD = 0.40

    def __init__(self, workspace: str = "/home/user/AiCan_2.0"):
        """
        Initialize Scientific Method API.

        Args:
            workspace: Path to AiCan workspace
        """
        self.workspace = Path(workspace)
        self.registry_path = self.workspace / "experiments" / "registry.json"
        self.validator = ExperimentValidator()

        # Ensure registry exists
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.registry_path.exists():
            self._init_registry()

    def create_experiment(
        self,
        hypothesis_id: str,
        description: str,
        metrics: List[MetricSpec],
        target_surface: str = "Platform",
        branch: str = None,
        change_paths: List[str] = None,
        priority: str = "P1"
    ) -> Dict[str, Any]:
        """
        Create new experiment and add to registry.

        Args:
            hypothesis_id: Unique hypothesis ID (e.g., "H1")
            description: Clear description
            metrics: List of MetricSpec for this experiment
            target_surface: DevApp | DevAge | Platform
            branch: Git branch name
            change_paths: Files that will be changed
            priority: P0 | P1 | P2 | P3

        Returns:
            Experiment dictionary
        """
        experiment_id = "E1"  # Auto-increment in future
        full_id = f"{hypothesis_id}/{experiment_id}"

        # Pre-flight validation of design
        try:
            # Use first metric for sample size validation
            # (Assumes all metrics collected from same samples)
            self.validator.validate_experiment_design(
                hypothesis_id=hypothesis_id,
                baseline_n=30,  # Minimum required
                variant_n=30,
                metrics=[m.name for m in metrics]
            )
        except Exception as e:
            print(f"⚠️  Design validation warning: {e}")

        # Create experiment entry
        experiment = {
            "hypothesis_id": hypothesis_id,
            "experiment_id": experiment_id,
            "description": description,
            "target_surface": target_surface,
            "status": "PENDING",
            "branch": branch or f"feature/{hypothesis_id.lower()}-e1",
            "pr_url": None,
            "change_paths": change_paths or [],
            "metrics": {
                "specs": [asdict(m) for m in metrics],
                "baseline": None,
                "variant": None,
                "outcome": None
            },
            "priority": priority,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "completed_at": None
        }

        # Add to registry
        self._add_to_registry(experiment)

        return experiment

    def evaluate_experiment(
        self,
        experiment_id: str,
        baseline_data: Dict[str, List[float]],
        variant_data: Dict[str, List[float]],
        guardrails: Optional[Dict[str, float]] = None
    ) -> ExperimentResult:
        """
        Evaluate experiment and make KIO decision.

        Args:
            experiment_id: Experiment ID (e.g., "H1/E1")
            baseline_data: Dict of metric_name -> measurements
            variant_data: Dict of metric_name -> measurements
            guardrails: Optional guardrail thresholds

        Returns:
            ExperimentResult with KIO decision
        """
        # Load experiment from registry
        experiment = self._get_experiment(experiment_id)
        if not experiment:
            raise ValueError(f"Experiment {experiment_id} not found in registry")

        metric_specs = [MetricSpec(**m) for m in experiment["metrics"]["specs"]]

        # Calculate NNP across all metrics
        nnp = 0.0
        metric_results = {}
        validations = []

        for spec in metric_specs:
            if spec.name not in baseline_data or spec.name not in variant_data:
                print(f"⚠️  Skipping metric {spec.name} - no data provided")
                continue

            # Statistical validation for this metric
            validation = self.validator.validate_results(
                baseline_data=baseline_data[spec.name],
                variant_data=variant_data[spec.name],
                metric_name=spec.name,
                guardrails=guardrails,
                direction=spec.direction
            )

            validations.append(validation)

            # Calculate metric improvement
            baseline_mean = sum(baseline_data[spec.name]) / len(baseline_data[spec.name])
            variant_mean = sum(variant_data[spec.name]) / len(variant_data[spec.name])

            if spec.direction == "lower_is_better":
                # For latency, etc: (baseline - actual) / (baseline - target)
                numerator = baseline_mean - variant_mean
                denominator = baseline_mean - spec.target
            else:
                # For success rates, etc: (actual - baseline) / (target - baseline)
                numerator = variant_mean - spec.baseline
                denominator = spec.target - spec.baseline

            if denominator != 0:
                metric_improvement = numerator / denominator
            else:
                metric_improvement = 0.0

            # Clamp to [-2, 2] to prevent extreme outliers
            metric_improvement = max(-2.0, min(2.0, metric_improvement))

            # Weighted contribution to NNP
            nnp += metric_improvement * spec.weight

            metric_results[spec.name] = {
                "baseline_mean": baseline_mean,
                "variant_mean": variant_mean,
                "improvement": metric_improvement,
                "weight": spec.weight,
                "contribution_to_nnp": metric_improvement * spec.weight,
                "validation": {
                    "accepted": validation.accepted,
                    "p_value": validation.p_value,
                    "effect_size": validation.effect_size
                }
            }

        # Make KIO decision
        if nnp >= self.KEEP_THRESHOLD:
            decision = KIODecision.KEEP
            recommendation = "Deploy to production, strengthen further"
        elif nnp >= self.INTEGRATE_THRESHOLD:
            decision = KIODecision.INTEGRATE
            recommendation = "Conditional use, more testing required"
        else:
            decision = KIODecision.OMIT
            recommendation = "Rollback, archive learnings, try different approach"

        # Overall status
        all_accepted = all(v.accepted for v in validations)
        if all_accepted and decision == KIODecision.KEEP:
            status = ExperimentStatus.ACCEPTED
            reason = f"NNP={nnp:.3f} ≥ {self.KEEP_THRESHOLD} - All metrics passed statistical validation"
        elif decision == KIODecision.OMIT:
            status = ExperimentStatus.REJECTED
            reason = f"NNP={nnp:.3f} < {self.INTEGRATE_THRESHOLD} - Insufficient improvement"
        else:
            status = ExperimentStatus.ANALYZING
            reason = f"NNP={nnp:.3f} - Requires conditional integration and further testing"

        result = ExperimentResult(
            experiment_id=experiment_id,
            hypothesis=experiment["description"],
            status=status,
            decision=decision,
            nnp=nnp,
            metrics=metric_results,
            statistical_validation=validations[0] if validations else None,
            reason=reason,
            recommendation=recommendation,
            timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        )

        # Update registry
        self._update_experiment_outcome(experiment_id, result)

        return result

    def _init_registry(self):
        """Initialize empty experiment registry."""
        registry = {
            "schema": "v1",
            "description": "AiCan Dev Scientific Method - Experiment Registry",
            "experiments": [],
            "metadata": {
                "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "last_updated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "version": "1.0.0"
            }
        }
        with open(self.registry_path, 'w') as f:
            json.dump(registry, f, indent=2)

    def _add_to_registry(self, experiment: Dict[str, Any]):
        """Add experiment to registry."""
        registry = self._load_registry()
        registry["experiments"].append(experiment)
        registry["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        self._save_registry(registry)

    def _update_experiment_outcome(self, experiment_id: str, result: ExperimentResult):
        """Update experiment outcome in registry."""
        registry = self._load_registry()

        # Find experiment
        for exp in registry["experiments"]:
            full_id = f"{exp['hypothesis_id']}/{exp['experiment_id']}"
            if full_id == experiment_id:
                exp["status"] = result.status.value
                exp["metrics"]["outcome"] = result.to_dict()
                exp["completed_at"] = result.timestamp
                break

        registry["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        self._save_registry(registry)

    def _get_experiment(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Get experiment from registry by ID."""
        registry = self._load_registry()
        for exp in registry["experiments"]:
            full_id = f"{exp['hypothesis_id']}/{exp['experiment_id']}"
            if full_id == experiment_id:
                return exp
        return None

    def _load_registry(self) -> Dict[str, Any]:
        """Load experiments registry."""
        if not self.registry_path.exists():
            return {
                "schema": "v1",
                "experiments": [],
                "metadata": {}
            }

        with open(self.registry_path, 'r') as f:
            return json.load(f)

    def _save_registry(self, registry: Dict[str, Any]):
        """Save experiments registry."""
        with open(self.registry_path, 'w') as f:
            json.dump(registry, f, indent=2)


# Example usage
if __name__ == "__main__":
    print("=" * 80)
    print("Scientific Method API - Example: CG Orchestrator Validation")
    print("=" * 80)

    # Initialize
    method = ScientificMethod()

    # Create experiment
    print("\n1. Creating experiment H1/E1...")
    experiment = method.create_experiment(
        hypothesis_id="H1",
        description="CG orchestrator reduces coordination failures by ≥50%",
        metrics=[
            MetricSpec(
                name="idempotency_rate",
                baseline=60.0,
                target=95.0,
                direction="higher_is_better",
                weight=0.30
            ),
            MetricSpec(
                name="latency_p95_ms",
                baseline=12000.0,
                target=8000.0,
                direction="lower_is_better",
                weight=0.25
            ),
            MetricSpec(
                name="schema_validation_rate",
                baseline=75.0,
                target=98.0,
                direction="higher_is_better",
                weight=0.25
            ),
            MetricSpec(
                name="error_recovery_rate",
                baseline=40.0,
                target=90.0,
                direction="higher_is_better",
                weight=0.20
            )
        ],
        target_surface="Platform",
        branch="feature/h1-e1-cg-orchestrator-validation",
        priority="P0"
    )
    print(f"   ✅ Created: {experiment['hypothesis_id']}/{experiment['experiment_id']}")

    # Simulate data collection
    print("\n2. Simulating data collection...")
    import random
    random.seed(42)

    baseline_data = {
        "idempotency_rate": [random.uniform(50, 70) for _ in range(50)],
        "latency_p95_ms": [random.uniform(10000, 14000) for _ in range(50)],
        "schema_validation_rate": [random.uniform(70, 80) for _ in range(50)],
        "error_recovery_rate": [random.uniform(35, 45) for _ in range(50)]
    }

    variant_data = {
        "idempotency_rate": [random.uniform(94, 99) for _ in range(50)],
        "latency_p95_ms": [random.uniform(5000, 7000) for _ in range(50)],
        "schema_validation_rate": [random.uniform(97, 100) for _ in range(50)],
        "error_recovery_rate": [random.uniform(88, 95) for _ in range(50)]
    }
    print("   ✅ Data collected (n=50 each)")

    # Evaluate
    print("\n3. Evaluating experiment...")
    result = method.evaluate_experiment(
        experiment_id="H1/E1",
        baseline_data=baseline_data,
        variant_data=variant_data
    )

    print(f"\n{'=' * 80}")
    print("RESULTS")
    print(f"{'=' * 80}")
    print(f"\nHypothesis: {result.hypothesis}")
    print(f"Status: {result.status.value}")
    print(f"NNP Score: {result.nnp:.3f}")
    print(f"\nDecision: {result.decision.value}")
    print(f"Reason: {result.reason}")
    print(f"Recommendation: {result.recommendation}")

    print(f"\nMetric Breakdown:")
    for metric_name, metric_data in result.metrics.items():
        print(f"  {metric_name}:")
        print(f"    Baseline: {metric_data['baseline_mean']:.2f}")
        print(f"    Variant: {metric_data['variant_mean']:.2f}")
        print(f"    Improvement: {metric_data['improvement']:.2f}")
        print(f"    NNP Contribution: {metric_data['contribution_to_nnp']:.3f}")

    print(f"\n{'=' * 80}")

    if result.decision == KIODecision.KEEP:
        print("✅ KEEP - Deploy to production")
    elif result.decision == KIODecision.INTEGRATE:
        print("⚠️  INTEGRATE - Conditional use, more testing")
    else:
        print("❌ OMIT - Rollback, archive learnings")

    print(f"{'=' * 80}")
