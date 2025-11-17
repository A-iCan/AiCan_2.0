#!/usr/bin/env python3
"""
MLflow Integration for AiCan Experiment Framework

Industry Standard: AWS SageMaker + Azure AI Foundry + Meta AI Lab pattern
Replaces manual JSONL logging with MLflow (industry standard)

References:
    - AWS SageMaker MLOps best practices
    - Azure AI Foundry evaluation SDK
    - MLflow + Weights & Biases integration
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    import mlflow
    import mlflow.sklearn
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False
    print("⚠️  MLflow not installed. Run: pip install mlflow")

from .experiment_registry import (
    ExperimentMetadata,
    ExperimentStatus,
    ExperimentVerdict,
    RegressionCheck,
)


class MLflowExperimentTracker:
    """
    Industry-standard experiment tracking using MLflow

    Pattern: AWS SageMaker + Azure AI Foundry
    - Automatic logging of parameters, metrics, artifacts
    - Version control for models and datasets
    - Comparison across experiments
    - Web UI for visualization

    Example:
        >>> tracker = MLflowExperimentTracker()
        >>> tracker.start_experiment("H6-E1", "Coverage gate experiment")
        >>> tracker.log_hypothesis(hypothesis_id="H6", target_metric="coverage")
        >>> tracker.log_results({"coverage": 0.60, "bug_rate": 0.25})
        >>> tracker.end_experiment(verdict="KEEP", nnp_score=0.78)
    """

    def __init__(
        self,
        tracking_uri: Optional[str] = None,
        experiment_prefix: str = "aican"
    ):
        """Initialize MLflow tracker

        Args:
            tracking_uri: MLflow tracking server URI (default: local ./mlruns)
            experiment_prefix: Prefix for experiment names
        """
        if not MLFLOW_AVAILABLE:
            raise ImportError("MLflow not installed. Run: pip install mlflow")

        # Set tracking URI
        if tracking_uri is None:
            tracking_uri = f"file://{Path.cwd()}/mlruns"

        mlflow.set_tracking_uri(tracking_uri)
        self.experiment_prefix = experiment_prefix
        self.current_run = None

    def start_experiment(
        self,
        experiment_id: str,
        description: str,
        tags: Optional[Dict[str, str]] = None
    ):
        """Start a new experiment run

        Args:
            experiment_id: Unique experiment ID (e.g., "H6-E1")
            description: Human-readable description
            tags: Optional tags for categorization
        """
        experiment_name = f"{self.experiment_prefix}/{experiment_id}"

        # Set or create experiment
        mlflow.set_experiment(experiment_name)

        # Start run
        self.current_run = mlflow.start_run(
            run_name=f"{experiment_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        )

        # Log metadata
        mlflow.set_tag("description", description)
        mlflow.set_tag("experiment_id", experiment_id)
        mlflow.set_tag("started_at", datetime.now(timezone.utc).isoformat())

        if tags:
            for key, value in tags.items():
                mlflow.set_tag(key, value)

        return self.current_run

    def log_hypothesis(
        self,
        hypothesis_id: str,
        baseline: float,
        target: float,
        target_metric: str,
        approach: str
    ):
        """Log hypothesis details

        Args:
            hypothesis_id: Hypothesis ID (e.g., "H6")
            baseline: Baseline value
            target: Target value
            target_metric: Metric being optimized
            approach: Implementation approach
        """
        mlflow.log_param("hypothesis_id", hypothesis_id)
        mlflow.log_param("baseline", baseline)
        mlflow.log_param("target", target)
        mlflow.log_param("target_metric", target_metric)
        mlflow.log_param("approach", approach)

        # Calculate expected impact
        impact = abs(target - baseline) / baseline if baseline != 0 else 0
        mlflow.log_metric("expected_impact", impact)

    def log_statistical_design(
        self,
        n_required: int,
        alpha: float,
        power: float,
        effect_size: float
    ):
        """Log statistical design parameters

        Args:
            n_required: Required sample size
            alpha: Significance level
            power: Statistical power
            effect_size: Expected effect size (Cohen's d)
        """
        mlflow.log_param("n_required", n_required)
        mlflow.log_param("alpha", alpha)
        mlflow.log_param("power", power)
        mlflow.log_param("effect_size", effect_size)

    def log_capacity(
        self,
        jules_capacity: int,
        review_capacity: int,
        decision_capacity: int
    ):
        """Log capacity constraints

        Args:
            jules_capacity: AI capacity (tasks/day)
            review_capacity: Human review capacity (PRs/day)
            decision_capacity: Decision fatigue threshold (decisions/day)
        """
        mlflow.log_param("jules_capacity", jules_capacity)
        mlflow.log_param("review_capacity", review_capacity)
        mlflow.log_param("decision_capacity", decision_capacity)

    def log_data_point(
        self,
        step: int,
        metrics: Dict[str, float]
    ):
        """Log a data point during experiment

        Args:
            step: Iteration/commit number
            metrics: Dictionary of metric values
        """
        for metric_name, value in metrics.items():
            mlflow.log_metric(metric_name, value, step=step)

    def log_regression_check(
        self,
        check: RegressionCheck,
        step: Optional[int] = None
    ):
        """Log regression check results

        Args:
            check: RegressionCheck instance
            step: Optional step number
        """
        prefix = f"{check.metric_name}_"

        mlflow.log_metric(f"{prefix}baseline", check.baseline_value, step=step)
        mlflow.log_metric(f"{prefix}treatment", check.treatment_value, step=step)
        mlflow.log_metric(f"{prefix}change_pct", check.get_change_percent(), step=step)

        confidence = check.calculate_confidence()
        mlflow.set_tag(f"{prefix}confidence", confidence)

        has_regression = check.has_regression()
        mlflow.set_tag(f"{prefix}regression", str(has_regression))

    def log_results(
        self,
        final_metrics: Dict[str, float],
        n_samples: int,
        p_value: Optional[float] = None
    ):
        """Log final experiment results

        Args:
            final_metrics: Final metric values
            n_samples: Number of samples collected
            p_value: Statistical significance p-value
        """
        for metric_name, value in final_metrics.items():
            mlflow.log_metric(f"final_{metric_name}", value)

        mlflow.log_metric("n_samples", n_samples)

        if p_value is not None:
            mlflow.log_metric("p_value", p_value)
            mlflow.set_tag("statistically_significant", str(p_value < 0.05))

    def log_kio_decision(
        self,
        verdict: ExperimentVerdict,
        nnp_score: float,
        reason: str
    ):
        """Log KIO framework decision

        Args:
            verdict: KEEP/INTEGRATE/OMIT decision
            nnp_score: Net new positive score
            reason: Reason for decision
        """
        mlflow.set_tag("verdict", verdict.value)
        mlflow.log_metric("nnp_score", nnp_score)
        mlflow.set_tag("decision_reason", reason)

    def log_artifact(
        self,
        artifact_path: str,
        artifact_type: str = "file"
    ):
        """Log an artifact (file, model, dataset)

        Args:
            artifact_path: Path to artifact
            artifact_type: Type of artifact
        """
        mlflow.log_artifact(artifact_path)
        mlflow.set_tag(f"artifact_type_{Path(artifact_path).name}", artifact_type)

    def end_experiment(
        self,
        verdict: ExperimentVerdict,
        nnp_score: float,
        reason: str = ""
    ):
        """End experiment and log final decision

        Args:
            verdict: Final KIO decision
            nnp_score: NNP score
            reason: Decision reason
        """
        if self.current_run is None:
            raise RuntimeError("No active experiment run")

        # Log final decision
        self.log_kio_decision(verdict, nnp_score, reason)

        # Log completion time
        mlflow.set_tag("completed_at", datetime.now(timezone.utc).isoformat())

        # End run
        mlflow.end_run()
        self.current_run = None

    def compare_experiments(
        self,
        experiment_ids: List[str],
        metric: str = "nnp_score"
    ) -> Dict[str, Any]:
        """Compare multiple experiments

        Args:
            experiment_ids: List of experiment IDs to compare
            metric: Metric to compare

        Returns:
            Dictionary with comparison results
        """
        results = {}

        for exp_id in experiment_ids:
            experiment_name = f"{self.experiment_prefix}/{exp_id}"

            # Search runs for this experiment
            runs = mlflow.search_runs(
                experiment_names=[experiment_name],
                order_by=[f"metrics.{metric} DESC"],
                max_results=1
            )

            if not runs.empty:
                best_run = runs.iloc[0]
                results[exp_id] = {
                    "run_id": best_run.run_id,
                    "metric_value": best_run.get(f"metrics.{metric}"),
                    "verdict": best_run.get("tags.verdict"),
                    "started_at": best_run.get("tags.started_at"),
                    "completed_at": best_run.get("tags.completed_at"),
                }

        return results

    def get_best_experiment(
        self,
        metric: str = "nnp_score",
        minimum_samples: int = 30
    ) -> Optional[Dict[str, Any]]:
        """Get best experiment across all experiments

        Args:
            metric: Metric to optimize
            minimum_samples: Minimum samples required

        Returns:
            Dictionary with best experiment details
        """
        # Search all experiments
        runs = mlflow.search_runs(
            filter_string=f"metrics.n_samples >= {minimum_samples}",
            order_by=[f"metrics.{metric} DESC"],
            max_results=1
        )

        if runs.empty:
            return None

        best_run = runs.iloc[0]

        return {
            "experiment_id": best_run.get("tags.experiment_id"),
            "run_id": best_run.run_id,
            "metric_value": best_run.get(f"metrics.{metric}"),
            "verdict": best_run.get("tags.verdict"),
            "description": best_run.get("tags.description"),
            "started_at": best_run.get("tags.started_at"),
            "completed_at": best_run.get("tags.completed_at"),
        }


def create_tracker(
    tracking_uri: Optional[str] = None
) -> MLflowExperimentTracker:
    """Factory function to create MLflow tracker

    Args:
        tracking_uri: Optional MLflow tracking URI

    Returns:
        MLflowExperimentTracker instance
    """
    return MLflowExperimentTracker(tracking_uri=tracking_uri)


# Example usage
if __name__ == "__main__":
    # Create tracker
    tracker = create_tracker()

    # Start experiment
    tracker.start_experiment(
        experiment_id="H6-E1",
        description="Coverage requirements in CI prevent merges",
        tags={"priority": "HIGH", "category": "quality"}
    )

    # Log hypothesis
    tracker.log_hypothesis(
        hypothesis_id="H6",
        baseline=7.7,
        target=60.0,
        target_metric="test_coverage",
        approach="Block PRs with <60% coverage"
    )

    # Log statistical design
    tracker.log_statistical_design(
        n_required=52,
        alpha=0.01,
        power=0.80,
        effect_size=0.347
    )

    # Log capacity
    tracker.log_capacity(
        jules_capacity=300,
        review_capacity=17,
        decision_capacity=30
    )

    # Simulate data collection
    for i in range(10):
        tracker.log_data_point(
            step=i,
            metrics={"coverage": 7.7 + i * 5.0, "bug_rate": 35.4 - i * 1.5}
        )

    # Log final results
    tracker.log_results(
        final_metrics={"coverage": 60.0, "bug_rate": 20.0},
        n_samples=52,
        p_value=0.003
    )

    # End with decision
    tracker.end_experiment(
        verdict=ExperimentVerdict.KEEP,
        nnp_score=0.78,
        reason="Coverage increased 6.79x, bug rate reduced 43%"
    )

    print("✅ Example experiment logged to MLflow")
    print("View dashboard: mlflow ui")
