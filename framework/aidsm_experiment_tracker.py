#!/usr/bin/env python3
"""
AiDSM Experiment Tracking with Lineage
Purpose: MLflow-compatible experiment tracking inspired by industry leaders
Author: CC (Claude Code)
Date: 2025-11-15
SOP: v25.1

Industry-inspired features:
- AWS SageMaker: Experiment management and lineage tracking
- Azure ML: MLflow integration for cloud-agnostic tracking
- Meta FBLearner: Sanctity of experiments with complete predictability
- Google SRE: Comprehensive metadata and reproducibility
"""

import json
import hashlib
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import subprocess


@dataclass
class ExperimentRun:
    """Single experiment run with complete lineage"""
    run_id: str
    experiment_name: str
    hypothesis_id: Optional[str]
    status: str  # "running", "completed", "failed", "cancelled"
    start_time: str
    end_time: Optional[str] = None
    duration_seconds: float = 0.0
    parameters: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
    tags: Dict[str, str] = field(default_factory=dict)
    artifacts: List[str] = field(default_factory=list)
    git_commit: Optional[str] = None
    code_version: Optional[str] = None
    parent_run_id: Optional[str] = None  # For lineage tracking
    child_run_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)


@dataclass
class ExperimentLineage:
    """Tracks experiment lineage and dependencies"""
    experiment_name: str
    run_id: str
    ancestors: List[str]  # Parent run IDs
    descendants: List[str]  # Child run IDs
    inputs: List[Dict[str, Any]]  # Input data/configs
    outputs: List[Dict[str, Any]]  # Output artifacts
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + 'Z')

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


class ExperimentTracker:
    """
    MLflow-compatible experiment tracking with full lineage

    Features inspired by industry leaders:
    - AWS SageMaker: Experiment management, Model Registry integration
    - Azure ML: MLflow compatibility for vendor-agnostic tracking
    - Meta FBLearner: Complete experiment predictability and sanctity
    - Google SRE: Comprehensive metadata for reproducibility

    Usage:
        tracker = ExperimentTracker(workspace='/home/user/AiCan_2.0')

        # Start experiment
        run = tracker.start_run(
            experiment_name="optimize-latency",
            hypothesis_id="h001",
            parameters={"algorithm": "cache", "ttl": 300}
        )

        # Log metrics during run
        tracker.log_metric(run.run_id, "latency_ms", 45.2)
        tracker.log_metric(run.run_id, "throughput_rps", 1250)

        # Log artifacts
        tracker.log_artifact(run.run_id, "/path/to/model.pkl")

        # End run
        tracker.end_run(run.run_id, status="completed")

        # Query experiments
        runs = tracker.search_runs(experiment_name="optimize-latency")
        best_run = tracker.get_best_run("optimize-latency", metric="latency_ms", minimize=True)
    """

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.experiments_dir = self.workspace / 'framework' / 'experiments'
        self.lineage_dir = self.workspace / 'framework' / 'lineage'
        self.experiments_dir.mkdir(parents=True, exist_ok=True)
        self.lineage_dir.mkdir(parents=True, exist_ok=True)

        self.active_runs: Dict[str, ExperimentRun] = {}
        self.completed_runs: Dict[str, ExperimentRun] = {}

        # Load existing experiments
        self._load_experiments()

    def start_run(
        self,
        experiment_name: str,
        hypothesis_id: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        tags: Optional[Dict[str, str]] = None,
        parent_run_id: Optional[str] = None
    ) -> ExperimentRun:
        """
        Start a new experiment run

        Args:
            experiment_name: Name of experiment (e.g., "optimize-latency")
            hypothesis_id: Associated hypothesis ID from H0M framework
            parameters: Hyperparameters and configuration
            tags: Additional metadata tags
            parent_run_id: Parent run ID for lineage tracking

        Returns:
            ExperimentRun object
        """
        # Generate unique run ID
        run_id = self._generate_run_id(experiment_name)

        # Get git commit if available
        git_commit = self._get_git_commit()

        run = ExperimentRun(
            run_id=run_id,
            experiment_name=experiment_name,
            hypothesis_id=hypothesis_id,
            status="running",
            start_time=datetime.utcnow().isoformat() + 'Z',
            parameters=parameters or {},
            tags=tags or {},
            git_commit=git_commit,
            code_version=git_commit[:8] if git_commit else None,
            parent_run_id=parent_run_id
        )

        self.active_runs[run_id] = run

        # Update parent run if exists
        if parent_run_id and parent_run_id in self.completed_runs:
            parent = self.completed_runs[parent_run_id]
            parent.child_run_ids.append(run_id)

        # Save run
        self._save_run(run)

        # Create lineage entry
        self._create_lineage_entry(run)

        return run

    def log_metric(
        self,
        run_id: str,
        metric_name: str,
        value: float,
        step: Optional[int] = None
    ):
        """
        Log a metric for a run

        Args:
            run_id: Run identifier
            metric_name: Metric name (e.g., "latency_ms", "accuracy")
            value: Metric value
            step: Optional step/iteration number for tracking over time
        """
        if run_id not in self.active_runs:
            if run_id in self.completed_runs:
                raise ValueError(f"Run {run_id} already completed. Cannot log more metrics.")
            raise ValueError(f"Run {run_id} not found. Call start_run() first.")

        run = self.active_runs[run_id]

        # For simplicity, store latest value (production would track history)
        if step is not None:
            metric_key = f"{metric_name}_step_{step}"
        else:
            metric_key = metric_name

        run.metrics[metric_key] = value

        # Auto-save on metric updates
        self._save_run(run)

    def log_parameter(
        self,
        run_id: str,
        param_name: str,
        value: Any
    ):
        """Log a parameter for a run"""
        if run_id not in self.active_runs:
            raise ValueError(f"Run {run_id} not found or already completed.")

        run = self.active_runs[run_id]
        run.parameters[param_name] = value
        self._save_run(run)

    def log_artifact(
        self,
        run_id: str,
        artifact_path: str
    ):
        """
        Log an artifact (file) for a run

        Args:
            run_id: Run identifier
            artifact_path: Path to artifact file
        """
        if run_id not in self.active_runs:
            raise ValueError(f"Run {run_id} not found or already completed.")

        run = self.active_runs[run_id]

        # Store relative path if possible
        try:
            rel_path = str(Path(artifact_path).relative_to(self.workspace))
        except ValueError:
            rel_path = artifact_path

        run.artifacts.append(rel_path)
        self._save_run(run)

    def end_run(
        self,
        run_id: str,
        status: str = "completed"
    ):
        """
        End an experiment run

        Args:
            run_id: Run identifier
            status: Final status ("completed", "failed", "cancelled")
        """
        if run_id not in self.active_runs:
            raise ValueError(f"Run {run_id} not found in active runs.")

        run = self.active_runs[run_id]
        run.status = status
        run.end_time = datetime.utcnow().isoformat() + 'Z'

        # Calculate duration
        start = datetime.fromisoformat(run.start_time.rstrip('Z'))
        end = datetime.fromisoformat(run.end_time.rstrip('Z'))
        run.duration_seconds = (end - start).total_seconds()

        # Move to completed
        self.completed_runs[run_id] = run
        del self.active_runs[run_id]

        # Save final state
        self._save_run(run)

    def search_runs(
        self,
        experiment_name: Optional[str] = None,
        status: Optional[str] = None,
        hypothesis_id: Optional[str] = None
    ) -> List[ExperimentRun]:
        """
        Search for experiment runs

        Args:
            experiment_name: Filter by experiment name
            status: Filter by status
            hypothesis_id: Filter by hypothesis ID

        Returns:
            List of matching ExperimentRun objects
        """
        all_runs = list(self.active_runs.values()) + list(self.completed_runs.values())

        filtered = all_runs

        if experiment_name:
            filtered = [r for r in filtered if r.experiment_name == experiment_name]

        if status:
            filtered = [r for r in filtered if r.status == status]

        if hypothesis_id:
            filtered = [r for r in filtered if r.hypothesis_id == hypothesis_id]

        return filtered

    def get_best_run(
        self,
        experiment_name: str,
        metric: str,
        minimize: bool = True
    ) -> Optional[ExperimentRun]:
        """
        Find best run for an experiment based on a metric

        Args:
            experiment_name: Experiment to search
            metric: Metric to optimize
            minimize: True to minimize metric, False to maximize

        Returns:
            Best ExperimentRun or None if no runs found
        """
        runs = self.search_runs(experiment_name=experiment_name, status="completed")

        # Filter runs that have the metric
        runs_with_metric = [r for r in runs if metric in r.metrics]

        if not runs_with_metric:
            return None

        # Sort by metric
        sorted_runs = sorted(
            runs_with_metric,
            key=lambda r: r.metrics[metric],
            reverse=not minimize
        )

        return sorted_runs[0] if sorted_runs else None

    def get_lineage(self, run_id: str) -> Optional[ExperimentLineage]:
        """Get lineage information for a run"""
        lineage_file = self.lineage_dir / f"{run_id}.json"

        if not lineage_file.exists():
            return None

        with open(lineage_file) as f:
            data = json.load(f)

        return ExperimentLineage(**data)

    def compare_runs(self, run_ids: List[str]) -> Dict[str, Any]:
        """
        Compare multiple runs side-by-side

        Args:
            run_ids: List of run IDs to compare

        Returns:
            Comparison report with metrics and parameters
        """
        runs = []
        for run_id in run_ids:
            if run_id in self.completed_runs:
                runs.append(self.completed_runs[run_id])
            elif run_id in self.active_runs:
                runs.append(self.active_runs[run_id])

        if not runs:
            return {"error": "No runs found"}

        # Collect all metrics and parameters
        all_metrics = set()
        all_params = set()

        for run in runs:
            all_metrics.update(run.metrics.keys())
            all_params.update(run.parameters.keys())

        comparison = {
            "run_count": len(runs),
            "runs": {},
            "metrics_summary": {},
            "parameters_summary": {}
        }

        for run in runs:
            comparison["runs"][run.run_id] = {
                "experiment_name": run.experiment_name,
                "status": run.status,
                "duration_seconds": run.duration_seconds,
                "metrics": run.metrics,
                "parameters": run.parameters
            }

        # Summarize metrics
        for metric in all_metrics:
            values = [r.metrics.get(metric) for r in runs if metric in r.metrics]
            if values:
                comparison["metrics_summary"][metric] = {
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values),
                    "runs_with_metric": len(values)
                }

        return comparison

    def _generate_run_id(self, experiment_name: str) -> str:
        """Generate unique run ID"""
        timestamp = int(time.time() * 1000)
        seed = f"{experiment_name}_{timestamp}"
        hash_val = hashlib.sha256(seed.encode()).hexdigest()[:16]
        return f"run_{hash_val}"

    def _get_git_commit(self) -> Optional[str]:
        """Get current git commit hash"""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=self.workspace,
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.decode().strip()
        except Exception:
            pass
        return None

    def _save_run(self, run: ExperimentRun):
        """Save run to disk"""
        run_file = self.experiments_dir / f"{run.run_id}.json"

        with open(run_file, 'w') as f:
            json.dump(run.to_dict(), f, indent=2)

    def _load_experiments(self):
        """Load existing experiments from disk"""
        for run_file in self.experiments_dir.glob("run_*.json"):
            try:
                with open(run_file) as f:
                    data = json.load(f)

                run = ExperimentRun(**data)

                if run.status == "running":
                    self.active_runs[run.run_id] = run
                else:
                    self.completed_runs[run.run_id] = run

            except Exception as e:
                print(f"Warning: Failed to load experiment from {run_file}: {e}")

    def _create_lineage_entry(self, run: ExperimentRun):
        """Create lineage tracking entry"""
        ancestors = []
        if run.parent_run_id:
            ancestors.append(run.parent_run_id)

        lineage = ExperimentLineage(
            experiment_name=run.experiment_name,
            run_id=run.run_id,
            ancestors=ancestors,
            descendants=[],
            inputs=[{"parameters": run.parameters}],
            outputs=[]
        )

        lineage_file = self.lineage_dir / f"{run.run_id}.json"
        with open(lineage_file, 'w') as f:
            json.dump(lineage.to_dict(), f, indent=2)


if __name__ == '__main__':
    # Example usage
    print("AiDSM Experiment Tracker - MLflow-Compatible Implementation")
    print("Usage: See ExperimentTracker class docstring")
    print(f"Experiments directory: framework/experiments/")
    print(f"Lineage directory: framework/lineage/")
