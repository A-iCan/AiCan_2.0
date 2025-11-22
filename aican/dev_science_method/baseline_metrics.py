"""Baseline Metrics System - Store and retrieve baseline metrics for regression detection

Enables DevScienceOrchestrator to:
1. Store baseline metrics for workflow types
2. Retrieve baselines for regression comparison
3. Track metrics history with timestamps
4. Support multi-version baselines (per environment/branch)

Architecture:
- In-memory storage for development
- Ready for database persistence (SQL, MongoDB, etc.)
- Immutable baseline records with audit trail
- Support for gradual baseline updates
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, Optional, List, Tuple
from datetime import datetime, timezone
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class MetricsSnapshot:
    """Single point-in-time metrics measurement"""
    error_rate_percent: float
    latency_p95_ms: float
    cost_per_request_dollars: float
    success_rate_percent: float
    validation_score_percent: float
    performance_regression_percent: float = 0.0
    reliability_regression_percent: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, float]:
        """Convert to dict excluding timestamp"""
        d = asdict(self)
        del d['timestamp']
        return d


@dataclass
class BaselineMetric:
    """Baseline metric with history tracking"""
    metric_name: str
    baseline_value: float
    target_value: Optional[float] = None
    min_acceptable: Optional[float] = None
    max_acceptable: Optional[float] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    measured_samples: int = 0


@dataclass
class BaselineRecord:
    """Complete baseline for a workflow type"""
    baseline_id: str
    workflow_type: str
    environment: str = "production"
    branch: str = "main"
    metrics: Dict[str, BaselineMetric] = field(default_factory=dict)
    measurement_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_active: bool = True
    description: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dict"""
        return {
            "baseline_id": self.baseline_id,
            "workflow_type": self.workflow_type,
            "environment": self.environment,
            "branch": self.branch,
            "metrics": {k: asdict(v) for k, v in self.metrics.items()},
            "measurement_count": self.measurement_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "is_active": self.is_active,
            "description": self.description
        }


class BaselineMetricsStore:
    """In-memory baseline metrics store with persistence interface

    Supports:
    - Store baseline metrics for workflow types
    - Retrieve baselines for comparison
    - Track measurement history
    - Support multiple baselines per workflow (environment/branch variants)
    - Export/import for persistence
    """

    def __init__(self):
        self.baselines: Dict[str, BaselineRecord] = {}
        self.measurement_history: Dict[str, List[MetricsSnapshot]] = {}
        self.logger = logger

    def create_baseline(
        self,
        baseline_id: str,
        workflow_type: str,
        initial_metrics: Dict[str, float],
        environment: str = "production",
        branch: str = "main",
        description: Optional[str] = None
    ) -> BaselineRecord:
        """Create new baseline from initial metrics

        Args:
            baseline_id: Unique baseline identifier
            workflow_type: Type of workflow (e.g., "api_request", "data_pipeline")
            initial_metrics: Dict of metric_name -> value
            environment: Deployment environment
            branch: Git branch
            description: Human-readable description

        Returns:
            Created BaselineRecord
        """
        baseline = BaselineRecord(
            baseline_id=baseline_id,
            workflow_type=workflow_type,
            environment=environment,
            branch=branch,
            description=description
        )

        # Initialize metrics
        for metric_name, value in initial_metrics.items():
            baseline.metrics[metric_name] = BaselineMetric(
                metric_name=metric_name,
                baseline_value=value,
                measured_samples=1  # Count the initial measurement
            )

        baseline.measurement_count = 1
        self.baselines[baseline_id] = baseline

        self.logger.info(
            f"Created baseline: {baseline_id} for {workflow_type} "
            f"({environment}/{branch}) with {len(initial_metrics)} metrics"
        )

        return baseline

    def record_measurement(
        self,
        baseline_id: str,
        metrics_snapshot: MetricsSnapshot
    ) -> bool:
        """Record a measurement against baseline

        Used to update baseline with new measurements for gradual convergence.

        Args:
            baseline_id: Which baseline to update
            metrics_snapshot: Measured metrics

        Returns:
            True if successful
        """
        if baseline_id not in self.baselines:
            self.logger.error(f"Baseline not found: {baseline_id}")
            return False

        baseline = self.baselines[baseline_id]
        metrics_dict = metrics_snapshot.to_dict()

        # Update measurement history
        if baseline_id not in self.measurement_history:
            self.measurement_history[baseline_id] = []
        self.measurement_history[baseline_id].append(metrics_snapshot)

        # Update baseline averages (simple moving average)
        baseline.measurement_count += 1
        for metric_name, value in metrics_dict.items():
            if metric_name not in baseline.metrics:
                baseline.metrics[metric_name] = BaselineMetric(
                    metric_name=metric_name,
                    baseline_value=value
                )

            metric = baseline.metrics[metric_name]
            # Moving average: (old_avg * count + new_value) / (count + 1)
            metric.baseline_value = (
                (metric.baseline_value * metric.measured_samples + value) /
                (metric.measured_samples + 1)
            )
            metric.measured_samples += 1

        baseline.updated_at = datetime.now(timezone.utc).isoformat()

        return True

    def get_baseline(
        self,
        baseline_id: str
    ) -> Optional[BaselineRecord]:
        """Retrieve baseline by ID

        Args:
            baseline_id: Baseline identifier

        Returns:
            BaselineRecord or None if not found
        """
        return self.baselines.get(baseline_id)

    def find_baseline(
        self,
        workflow_type: str,
        environment: str = "production",
        branch: str = "main"
    ) -> Optional[BaselineRecord]:
        """Find baseline by workflow type and environment

        Useful for regression detection when you know the workflow type
        but not the baseline ID.

        Args:
            workflow_type: Type of workflow
            environment: Deployment environment
            branch: Git branch

        Returns:
            BaselineRecord or None if not found
        """
        for baseline in self.baselines.values():
            if (baseline.workflow_type == workflow_type and
                baseline.environment == environment and
                baseline.branch == branch and
                baseline.is_active):
                return baseline
        return None

    def get_measurement_history(
        self,
        baseline_id: str
    ) -> List[MetricsSnapshot]:
        """Get measurement history for baseline

        Args:
            baseline_id: Baseline identifier

        Returns:
            List of MetricsSnapshot records
        """
        return self.measurement_history.get(baseline_id, [])

    def calculate_metrics_delta(
        self,
        baseline_id: str,
        current_metrics: Dict[str, float]
    ) -> Dict[str, float]:
        """Calculate delta between baseline and current metrics

        Returns percentage change for each metric.

        Args:
            baseline_id: Baseline to compare against
            current_metrics: Current measured metrics

        Returns:
            Dict of metric_name -> percentage_change
        """
        baseline = self.get_baseline(baseline_id)
        if not baseline:
            return {}

        deltas = {}
        for metric_name, current_value in current_metrics.items():
            if metric_name not in baseline.metrics:
                continue

            baseline_value = baseline.metrics[metric_name].baseline_value
            if baseline_value == 0:
                # Avoid division by zero
                delta = 100.0 if current_value > 0 else 0.0
            else:
                delta = ((current_value - baseline_value) / baseline_value) * 100

            deltas[metric_name] = delta

        return deltas

    def export_baselines(self) -> Dict:
        """Export all baselines to JSON-serializable format

        Returns:
            Dict containing all baselines and history
        """
        return {
            "baselines": {k: v.to_dict() for k, v in self.baselines.items()},
            "measurement_history": {
                k: [asdict(m) for m in v]
                for k, v in self.measurement_history.items()
            },
            "exported_at": datetime.now(timezone.utc).isoformat()
        }

    def import_baselines(self, data: Dict) -> bool:
        """Import baselines from exported format

        Args:
            data: Dict from export_baselines()

        Returns:
            True if successful
        """
        try:
            for baseline_id, baseline_dict in data.get("baselines", {}).items():
                baseline = BaselineRecord(
                    baseline_id=baseline_dict["baseline_id"],
                    workflow_type=baseline_dict["workflow_type"],
                    environment=baseline_dict.get("environment", "production"),
                    branch=baseline_dict.get("branch", "main"),
                    description=baseline_dict.get("description"),
                    created_at=baseline_dict.get("created_at"),
                    updated_at=baseline_dict.get("updated_at"),
                    is_active=baseline_dict.get("is_active", True),
                    measurement_count=baseline_dict.get("measurement_count", 0)
                )

                for metric_name, metric_dict in baseline_dict.get("metrics", {}).items():
                    baseline.metrics[metric_name] = BaselineMetric(**metric_dict)

                self.baselines[baseline_id] = baseline

            for baseline_id, history in data.get("measurement_history", {}).items():
                snapshots = [MetricsSnapshot(**h) for h in history]
                self.measurement_history[baseline_id] = snapshots

            self.logger.info("Successfully imported baselines")
            return True
        except Exception as e:
            self.logger.error(f"Failed to import baselines: {e}")
            return False

    def get_stats(self) -> Dict:
        """Get statistics about stored baselines

        Returns:
            Dict with counts and summary info
        """
        return {
            "total_baselines": len(self.baselines),
            "active_baselines": sum(1 for b in self.baselines.values() if b.is_active),
            "total_measurements": sum(len(h) for h in self.measurement_history.values()),
            "workflow_types": set(b.workflow_type for b in self.baselines.values()),
            "environments": set(b.environment for b in self.baselines.values()),
            "branches": set(b.branch for b in self.baselines.values())
        }


# Singleton instance for application use
_baseline_store: Optional[BaselineMetricsStore] = None


def get_baseline_store() -> BaselineMetricsStore:
    """Get or create singleton baseline metrics store

    Returns:
        BaselineMetricsStore instance
    """
    global _baseline_store
    if _baseline_store is None:
        _baseline_store = BaselineMetricsStore()
    return _baseline_store
