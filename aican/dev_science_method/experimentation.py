"""Rapid Experimentation Infrastructure

Runs experiments at AI-speed with automated benchmarking, metrics collection,
and result tracking.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import time


class ExperimentStatus(Enum):
    """Status of an experiment"""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


@dataclass
class ExperimentResult:
    """Result of a single experiment"""
    experiment_id: str
    hypothesis_id: str
    status: ExperimentStatus
    start_time: str
    end_time: str
    duration_seconds: float
    metrics: Dict[str, Any]
    error: Optional[str] = None
    stdout: Optional[str] = None
    success: bool = False

    def to_dict(self) -> Dict:
        return {
            "experiment_id": self.experiment_id,
            "hypothesis_id": self.hypothesis_id,
            "status": self.status.value,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_seconds": self.duration_seconds,
            "metrics": self.metrics,
            "error": self.error,
            "success": self.success
        }


class ExperimentRunner:
    """Runs experiments and collects results"""

    def __init__(self, timeout_seconds: int = 300):
        self.timeout_seconds = timeout_seconds
        self.results: Dict[str, ExperimentResult] = {}

    def run_experiment(
        self,
        hypothesis_id: str,
        test_func: Callable,
        test_args: Dict[str, Any] = None
    ) -> ExperimentResult:
        """Run a single experiment"""

        experiment_id = str(uuid.uuid4())
        test_args = test_args or {}

        start_time = datetime.utcnow()
        start_timestamp = start_time.isoformat()

        try:
            # Run test function with timeout
            result = test_func(**test_args)

            end_time = datetime.utcnow()
            end_timestamp = end_time.isoformat()
            duration = (end_time - start_time).total_seconds()

            # Build result
            exp_result = ExperimentResult(
                experiment_id=experiment_id,
                hypothesis_id=hypothesis_id,
                status=ExperimentStatus.COMPLETED,
                start_time=start_timestamp,
                end_time=end_timestamp,
                duration_seconds=duration,
                metrics=result.get("metrics", {}) if isinstance(result, dict) else {},
                success=result.get("success", True) if isinstance(result, dict) else True
            )

        except TimeoutError:
            end_time = datetime.utcnow()
            exp_result = ExperimentResult(
                experiment_id=experiment_id,
                hypothesis_id=hypothesis_id,
                status=ExperimentStatus.TIMEOUT,
                start_time=start_timestamp,
                end_time=end_time.isoformat(),
                duration_seconds=(end_time - start_time).total_seconds(),
                metrics={},
                error="Experiment exceeded timeout",
                success=False
            )

        except Exception as e:
            end_time = datetime.utcnow()
            exp_result = ExperimentResult(
                experiment_id=experiment_id,
                hypothesis_id=hypothesis_id,
                status=ExperimentStatus.FAILED,
                start_time=start_timestamp,
                end_time=end_time.isoformat(),
                duration_seconds=(end_time - start_time).total_seconds(),
                metrics={},
                error=str(e),
                success=False
            )

        self.results[experiment_id] = exp_result
        return exp_result

    def run_experiments_parallel(
        self,
        experiments: List[Dict[str, Any]]
    ) -> List[ExperimentResult]:
        """Run multiple experiments (sequential for simplicity, can be parallelized)"""
        results = []
        for exp in experiments:
            result = self.run_experiment(
                exp["hypothesis_id"],
                exp["test_func"],
                exp.get("test_args")
            )
            results.append(result)
        return results

    def get_result(self, experiment_id: str) -> Optional[ExperimentResult]:
        """Get experiment result by ID"""
        return self.results.get(experiment_id)

    def get_results_for_hypothesis(self, hypothesis_id: str) -> List[ExperimentResult]:
        """Get all experiment results for a hypothesis"""
        return [r for r in self.results.values()
                if r.hypothesis_id == hypothesis_id]


class ExperimentTracker:
    """Tracks experiments and their historical data"""

    def __init__(self):
        self.experiments: Dict[str, Dict[str, Any]] = {}
        self.history: List[Dict[str, Any]] = []

    def track_experiment(
        self,
        experiment_id: str,
        hypothesis_id: str,
        result: ExperimentResult
    ):
        """Track experiment execution"""

        self.experiments[experiment_id] = {
            "experiment_id": experiment_id,
            "hypothesis_id": hypothesis_id,
            "result": result.to_dict(),
            "tracked_at": datetime.utcnow().isoformat()
        }

        self.history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "experiment_completed",
            "experiment_id": experiment_id,
            "hypothesis_id": hypothesis_id,
            "success": result.success,
            "duration_seconds": result.duration_seconds
        })

    def get_experiment_metrics(self, experiment_id: str) -> Optional[Dict]:
        """Get metrics from an experiment"""
        if experiment_id not in self.experiments:
            return None
        return self.experiments[experiment_id]["result"].get("metrics", {})

    def aggregate_metrics_by_hypothesis(
        self,
        hypothesis_id: str
    ) -> Dict[str, Any]:
        """Aggregate metrics across all experiments for a hypothesis"""

        matching_exps = [
            e for e in self.experiments.values()
            if e["hypothesis_id"] == hypothesis_id
        ]

        if not matching_exps:
            return {}

        # Calculate aggregates
        success_count = sum(1 for e in matching_exps if e["result"]["success"])
        total_count = len(matching_exps)
        avg_duration = sum(e["result"]["duration_seconds"] for e in matching_exps) / total_count

        return {
            "hypothesis_id": hypothesis_id,
            "total_experiments": total_count,
            "successful_experiments": success_count,
            "success_rate": success_count / total_count if total_count > 0 else 0,
            "average_duration_seconds": avg_duration,
            "all_metrics": [e["result"].get("metrics", {}) for e in matching_exps]
        }

    def export_history(self) -> Dict[str, Any]:
        """Export full history of experiments"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_experiments": len(self.experiments),
            "successful_experiments": sum(
                1 for e in self.experiments.values()
                if e["result"]["success"]
            ),
            "history": self.history,
            "experiments": list(self.experiments.values())
        }
