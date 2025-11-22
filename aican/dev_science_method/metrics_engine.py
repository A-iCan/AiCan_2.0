"""
Metrics Engine - Golden Signals and RED Metrics

Implements comprehensive metrics collection based on Google SRE best practices.

RED Signals (Request-based):
- Rate: Requests per second
- Errors: Errors per second
- Duration: Latency distribution

Golden Signals (System-level):
- Latency: Response time (P50, P95, P99)
- Traffic: Request volume
- Errors: Error rate
- Saturation: Resource utilization

Custom Metrics:
- Cost per operation
- Token usage
- Quality scores
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime
import statistics


@dataclass
class GoldenSignals:
    """Golden Signals from Google SRE"""
    # Latency (milliseconds)
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0

    # Traffic (requests per second)
    requests_per_second: float = 0.0

    # Errors
    error_rate: float = 0.0  # percentage
    error_count: int = 0
    success_rate: float = 100.0  # percentage (100 - error_rate)

    # Saturation
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    disk_percent: float = 0.0

    # Timestamp
    measured_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary"""
        return {
            "latency": {
                "p50_ms": self.latency_p50_ms,
                "p95_ms": self.latency_p95_ms,
                "p99_ms": self.latency_p99_ms
            },
            "traffic": {
                "requests_per_second": self.requests_per_second
            },
            "errors": {
                "rate": self.error_rate,
                "count": self.error_count
            },
            "saturation": {
                "cpu": self.cpu_percent,
                "memory": self.memory_percent,
                "disk": self.disk_percent
            },
            "timestamp": self.measured_at.isoformat()
        }


class MetricsCollector:
    """
    Comprehensive metrics collection system

    Collects:
    - Response latencies (with percentiles)
    - Success/failure rates
    - Resource utilization
    - Custom business metrics
    """

    def __init__(self, window_size: int = 100):
        """
        Initialize metrics collector

        Args:
            window_size: Number of samples to keep for percentile calculation
        """
        self.window_size = window_size
        self.latencies: List[float] = []
        self.errors: int = 0
        self.total_requests: int = 0
        self.custom_metrics: Dict[str, List[float]] = {}
        self.created_at = datetime.now()

    def record_request(
        self,
        latency_ms: float,
        success: bool = True,
        **custom_metrics
    ) -> None:
        """
        Record a request

        Args:
            latency_ms: Request latency in milliseconds
            success: Whether request succeeded
            **custom_metrics: Additional metrics (cost, tokens, etc.)
        """
        # Record latency
        self.latencies.append(latency_ms)
        if len(self.latencies) > self.window_size:
            self.latencies.pop(0)

        # Record error
        if not success:
            self.errors += 1

        self.total_requests += 1

        # Record custom metrics
        for metric_name, value in custom_metrics.items():
            if metric_name not in self.custom_metrics:
                self.custom_metrics[metric_name] = []

            self.custom_metrics[metric_name].append(value)
            if len(self.custom_metrics[metric_name]) > self.window_size:
                self.custom_metrics[metric_name].pop(0)

    def get_latency_percentile(self, percentile: float) -> float:
        """
        Get latency at given percentile

        Args:
            percentile: Percentile (0-100)

        Returns:
            Latency in milliseconds
        """
        if not self.latencies:
            return 0.0

        sorted_latencies = sorted(self.latencies)
        index = int((percentile / 100) * len(sorted_latencies))
        index = min(index, len(sorted_latencies) - 1)
        return sorted_latencies[index]

    def get_golden_signals(self) -> GoldenSignals:
        """
        Get current golden signals

        Returns:
            GoldenSignals object
        """
        signals = GoldenSignals()

        # Latency
        signals.latency_p50_ms = self.get_latency_percentile(50)
        signals.latency_p95_ms = self.get_latency_percentile(95)
        signals.latency_p99_ms = self.get_latency_percentile(99)

        # Error rate
        if self.total_requests > 0:
            signals.error_rate = (self.errors / self.total_requests) * 100
            signals.success_rate = 100.0 - signals.error_rate
        signals.error_count = self.errors

        # Requests per second (approximate)
        elapsed = (datetime.now() - self.created_at).total_seconds()
        if elapsed > 0:
            signals.requests_per_second = self.total_requests / elapsed

        signals.measured_at = datetime.now()

        return signals

    def get_custom_metric_stats(self, metric_name: str) -> Dict[str, float]:
        """
        Get statistics for a custom metric

        Args:
            metric_name: Name of custom metric

        Returns:
            Dict with mean, median, p95, p99
        """
        if metric_name not in self.custom_metrics or not self.custom_metrics[metric_name]:
            return {
                "mean": 0.0,
                "median": 0.0,
                "p95": 0.0,
                "p99": 0.0
            }

        values = self.custom_metrics[metric_name]
        sorted_values = sorted(values)

        return {
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "p95": sorted_values[int(0.95 * len(sorted_values))],
            "p99": sorted_values[int(0.99 * len(sorted_values))] if len(sorted_values) > 1 else sorted_values[0]
        }

    def get_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive metrics summary

        Returns:
            Dictionary with all metrics
        """
        golden = self.get_golden_signals()

        summary = {
            "golden_signals": golden.to_dict(),
            "custom_metrics": {}
        }

        # Add custom metric stats
        for metric_name in self.custom_metrics.keys():
            summary["custom_metrics"][metric_name] = self.get_custom_metric_stats(metric_name)

        return summary

    def reset(self) -> None:
        """Reset all metrics"""
        self.latencies.clear()
        self.errors = 0
        self.total_requests = 0
        self.custom_metrics.clear()
        self.created_at = datetime.now()


class MetricsAggregator:
    """Aggregate metrics from multiple collectors"""

    def __init__(self):
        """Initialize aggregator"""
        self.collectors: Dict[str, MetricsCollector] = {}

    def add_collector(self, name: str, collector: MetricsCollector) -> None:
        """Add a collector"""
        self.collectors[name] = collector

    def get_aggregate_signals(self) -> Dict[str, Any]:
        """
        Get aggregated golden signals from all collectors

        Returns:
            Aggregated metrics
        """
        if not self.collectors:
            return {}

        all_signals = []
        for collector in self.collectors.values():
            all_signals.append(collector.get_golden_signals())

        if not all_signals:
            return {}

        # Aggregate
        aggregate = {
            "latency_p95_ms": statistics.mean([s.latency_p95_ms for s in all_signals]),
            "error_rate": statistics.mean([s.error_rate for s in all_signals]),
            "requests_per_second": sum([s.requests_per_second for s in all_signals]),
            "samples": len(all_signals)
        }

        return aggregate
