"""Metrics Engine - Golden Signals (RED) + Custom Metrics

Tracks and aggregates:
- Request rate
- Error rate
- Duration
- Plus custom metrics per experiment
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Any, Optional
import statistics


@dataclass
class GoldenSignals:
    """RED (Request, Error, Duration) metrics"""
    timestamp: str
    request_count: int = 0
    error_count: int = 0
    error_rate: float = 0.0  # 0-1
    avg_duration_ms: float = 0.0
    p95_duration_ms: float = 0.0
    p99_duration_ms: float = 0.0


class MetricsCollector:
    """Collects and aggregates metrics from experiments"""

    def __init__(self):
        self.metrics: Dict[str, Dict[str, Any]] = {}
        self.golden_signals: List[GoldenSignals] = []

    def record_metric(
        self,
        experiment_id: str,
        metric_name: str,
        metric_value: float,
        tags: Dict[str, str] = None
    ):
        """Record a single metric"""
        if experiment_id not in self.metrics:
            self.metrics[experiment_id] = {}

        self.metrics[experiment_id][metric_name] = {
            "value": metric_value,
            "timestamp": datetime.utcnow().isoformat(),
            "tags": tags or {}
        }

    def record_golden_signals(
        self,
        requests: int,
        errors: int,
        durations_ms: List[float]
    ):
        """Record RED metrics"""

        if not durations_ms:
            return

        error_rate = errors / requests if requests > 0 else 0
        avg_duration = statistics.mean(durations_ms)
        p95_duration = self._percentile(durations_ms, 95)
        p99_duration = self._percentile(durations_ms, 99)

        signals = GoldenSignals(
            timestamp=datetime.utcnow().isoformat(),
            request_count=requests,
            error_count=errors,
            error_rate=error_rate,
            avg_duration_ms=avg_duration,
            p95_duration_ms=p95_duration,
            p99_duration_ms=p99_duration
        )

        self.golden_signals.append(signals)

    @staticmethod
    def _percentile(values: List[float], percentile: int) -> float:
        """Calculate percentile of values"""
        if not values:
            return 0
        sorted_vals = sorted(values)
        index = int((percentile / 100) * len(sorted_vals))
        return sorted_vals[min(index, len(sorted_vals) - 1)]

    def get_metrics_for_experiment(self, experiment_id: str) -> Dict[str, Any]:
        """Get all metrics for an experiment"""
        return self.metrics.get(experiment_id, {})

    def get_aggregated_metrics(
        self,
        experiment_ids: List[str]
    ) -> Dict[str, Any]:
        """Aggregate metrics across multiple experiments"""

        all_metrics = {}
        for exp_id in experiment_ids:
            if exp_id in self.metrics:
                for metric_name, metric_data in self.metrics[exp_id].items():
                    if metric_name not in all_metrics:
                        all_metrics[metric_name] = []
                    all_metrics[metric_name].append(metric_data["value"])

        # Calculate aggregates
        aggregates = {}
        for metric_name, values in all_metrics.items():
            aggregates[metric_name] = {
                "count": len(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "stdev": statistics.stdev(values) if len(values) > 1 else 0,
                "min": min(values),
                "max": max(values)
            }

        return aggregates

    def get_golden_signals_summary(self) -> Dict[str, Any]:
        """Get summary of RED metrics"""
        if not self.golden_signals:
            return {}

        latest = self.golden_signals[-1]

        return {
            "timestamp": latest.timestamp,
            "request_count": latest.request_count,
            "error_count": latest.error_count,
            "error_rate": latest.error_rate,
            "avg_duration_ms": latest.avg_duration_ms,
            "p95_duration_ms": latest.p95_duration_ms,
            "p99_duration_ms": latest.p99_duration_ms,
            "health": "healthy" if latest.error_rate < 0.01 else "degraded"
        }

    def export_metrics(self) -> Dict[str, Any]:
        """Export all collected metrics"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_experiments_tracked": len(self.metrics),
            "golden_signals_samples": len(self.golden_signals),
            "metrics": self.metrics,
            "golden_signals": [
                {
                    "timestamp": gs.timestamp,
                    "request_count": gs.request_count,
                    "error_count": gs.error_count,
                    "error_rate": gs.error_rate,
                    "avg_duration_ms": gs.avg_duration_ms,
                    "p95_duration_ms": gs.p95_duration_ms,
                    "p99_duration_ms": gs.p99_duration_ms
                }
                for gs in self.golden_signals
            ]
        }
