"""
Metrics Collection Framework

Implements real-time metrics collection for experiments following:
- Prometheus/OpenTelemetry metric types
- AWS CloudWatch metric patterns
- Google Cloud Monitoring best practices
- Datadog metric conventions
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import ADSM_CONFIG


class MetricType(str, Enum):
    """Metric types following Prometheus conventions."""

    COUNTER = "counter"  # Monotonically increasing (e.g., total requests)
    GAUGE = "gauge"  # Can go up or down (e.g., temperature, latency)
    HISTOGRAM = "histogram"  # Distribution of values (e.g., request durations)
    SUMMARY = "summary"  # Like histogram but with quantiles


@dataclass
class Metric:
    """
    A single metric data point.

    Follows OpenTelemetry/Prometheus conventions.
    """

    name: str  # Metric name (e.g., "api_latency_ms")
    value: float  # Metric value
    metric_type: MetricType  # Type of metric
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    tags: Dict[str, Any] = field(default_factory=dict)  # Labels/dimensions
    unit: str = ""  # Unit of measurement (ms, bytes, count, etc.)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "value": self.value,
            "metric_type": self.metric_type.value if isinstance(self.metric_type, MetricType) else self.metric_type,
            "timestamp": self.timestamp,
            "tags": self.tags,
            "unit": self.unit,
        }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), separators=(",", ":"))


class MetricsCollector:
    """
    Collector for experiment metrics.

    Provides:
    - Real-time metric recording
    - Automatic flushing to storage
    - Tag-based filtering
    - Aggregation functions
    """

    def __init__(self, config: Optional["ADSMConfig"] = None):
        """
        Initialize metrics collector.

        Args:
            config: Optional configuration (uses global if not provided)
        """
        self.config = config or ADSM_CONFIG
        self.metrics: List[Metric] = []
        self.flush_counter = 0

    def record(self, metric: Metric):
        """
        Record a metric.

        Args:
            metric: Metric to record
        """
        self.metrics.append(metric)

        # Auto-flush if enabled
        if self.config.enable_real_time_metrics:
            self.flush_counter += 1
            if self.flush_counter >= 100:  # Flush every 100 metrics
                self.flush()

    def record_simple(
        self,
        name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        tags: Optional[Dict[str, Any]] = None,
        unit: str = "",
    ):
        """
        Record a metric with simple interface.

        Args:
            name: Metric name
            value: Metric value
            metric_type: Type of metric
            tags: Optional tags
            unit: Unit of measurement
        """
        metric = Metric(
            name=name,
            value=value,
            metric_type=metric_type,
            tags=tags or {},
            unit=unit,
        )
        self.record(metric)

    def get_metrics(
        self,
        name_filter: Optional[str] = None,
        tag_filter: Optional[Dict[str, Any]] = None,
    ) -> List[Metric]:
        """
        Get metrics with optional filtering.

        Args:
            name_filter: Filter by metric name
            tag_filter: Filter by tags

        Returns:
            List of matching metrics
        """
        filtered = self.metrics

        if name_filter:
            filtered = [m for m in filtered if m.name == name_filter]

        if tag_filter:
            filtered = [
                m
                for m in filtered
                if all(m.tags.get(k) == v for k, v in tag_filter.items())
            ]

        return filtered

    def aggregate(
        self,
        name: str,
        aggregation: str = "mean",  # mean | sum | min | max | count | p95 | p99
        tag_filter: Optional[Dict[str, Any]] = None,
    ) -> float:
        """
        Aggregate metrics by name.

        Args:
            name: Metric name to aggregate
            aggregation: Aggregation function
            tag_filter: Optional tag filter

        Returns:
            Aggregated value
        """
        metrics = self.get_metrics(name_filter=name, tag_filter=tag_filter)

        if not metrics:
            return 0.0

        values = [m.value for m in metrics]

        if aggregation == "mean":
            return sum(values) / len(values)
        elif aggregation == "sum":
            return sum(values)
        elif aggregation == "min":
            return min(values)
        elif aggregation == "max":
            return max(values)
        elif aggregation == "count":
            return float(len(values))
        elif aggregation == "p95":
            import numpy as np
            return float(np.percentile(values, 95))
        elif aggregation == "p99":
            import numpy as np
            return float(np.percentile(values, 99))
        else:
            raise ValueError(f"Unsupported aggregation: {aggregation}")

    def flush(self):
        """
        Flush metrics to storage.

        Writes all buffered metrics to JSONL file and clears buffer.
        """
        if not self.metrics:
            return

        log_path = self.config.metrics_log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)

        with open(log_path, "a") as f:
            for metric in self.metrics:
                f.write(metric.to_json() + "\n")

        # Clear buffer
        self.metrics.clear()
        self.flush_counter = 0

    def get_summary(self, experiment_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get summary statistics for all metrics.

        Args:
            experiment_id: Optional filter by experiment ID

        Returns:
            Dictionary of summary statistics
        """
        tag_filter = {"experiment_id": experiment_id} if experiment_id else None

        # Get unique metric names
        metric_names = set(m.name for m in self.get_metrics(tag_filter=tag_filter))

        summary = {}

        for name in metric_names:
            summary[name] = {
                "count": self.aggregate(name, "count", tag_filter),
                "mean": self.aggregate(name, "mean", tag_filter),
                "min": self.aggregate(name, "min", tag_filter),
                "max": self.aggregate(name, "max", tag_filter),
                "p95": self.aggregate(name, "p95", tag_filter),
                "p99": self.aggregate(name, "p99", tag_filter),
            }

        return summary

    def __del__(self):
        """Flush metrics on deletion."""
        self.flush()
