"""
MetricCollector Tool (H67): Production-Grade Metric Collection.

Implements Prometheus-style exporters for Four Golden Signals (Google SRE):
1. Latency: P95 response times for H59/H62/H63 operations
2. Traffic: Requests per second for each agent
3. Errors: Failure rates and budget breaches
4. Saturation: Resource utilization (budget %, CPU, memory)

Architecture Pattern: Prometheus Exporter + Google Cloud Monitoring
Reference:
- Prometheus: https://prometheus.io/docs/instrumenting/writing_exporters/
- Google SRE: https://sre.google/sre-book/monitoring-distributed-systems/

Key Design Decisions (KIO):
- KEEP: Four Golden Signals, real metric collection, time-series storage
- INTEGRATE: SLO/SLI validation, multi-agent federation, burn rate alerting
- OMIT: External dependencies (Prometheus server), distributed tracing (v1)
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
import statistics


@dataclass
class MetricSample:
    """Single metric observation with timestamp."""
    name: str
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    unit: str = ""  # e.g., "ms", "usd", "percent"


@dataclass
class GoldenSignal:
    """Google SRE Golden Signal metric."""
    signal_type: str  # "latency", "traffic", "errors", "saturation"
    value: float
    unit: str
    p95_threshold: Optional[float] = None  # For latency
    error_budget: Optional[float] = None  # For errors/saturation
    status: str = "healthy"  # "healthy", "warning", "critical"


class MetricCollector:
    """
    Production-grade metric collector for H67 monitoring.

    Collects real metrics from deployed agents:
    - H59 (Product Agent): Offer generation latency, cost, success rate
    - H63 (Cost Monitoring): Budget utilization, breaches, alerts
    - H62 (Pruner): Redundancy %, savings, refactor success rate

    Implements Prometheus exporter pattern with in-memory time-series storage.
    """

    def __init__(self, storage_path: str = "agents/monitoring_agent/storage"):
        """
        Initialize MetricCollector.

        Args:
            storage_path: Directory for persisting metrics
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # Time-series storage (in-memory for v1, migrate to Redis/TimescaleDB in v2)
        self.metrics: List[MetricSample] = []

        # Retention policy: 30 days
        self.retention_seconds = 30 * 24 * 3600

        # Load historical metrics
        self._load_historical_metrics()

        print("[H67 MetricCollector] Initialized")
        print(f"  Storage: {self.storage_path}")
        print(f"  Retention: {self.retention_seconds / 86400:.0f} days")
        print(f"  Historical samples: {len(self.metrics)}")

    def _load_historical_metrics(self):
        """Load historical metrics from persistent storage."""
        metrics_file = self.storage_path / "metrics.jsonl"

        if not metrics_file.exists():
            return

        try:
            with open(metrics_file, "r") as f:
                for line in f:
                    data = json.loads(line)
                    self.metrics.append(MetricSample(
                        name=data["name"],
                        value=data["value"],
                        labels=data.get("labels", {}),
                        timestamp=data["timestamp"],
                        unit=data.get("unit", "")
                    ))

            # Clean expired metrics
            self._cleanup_expired_metrics()

        except Exception as e:
            print(f"[H67 MetricCollector] Warning: Failed to load historical metrics: {e}")

    def _save_metrics(self):
        """Persist metrics to storage."""
        metrics_file = self.storage_path / "metrics.jsonl"

        try:
            with open(metrics_file, "w") as f:
                for metric in self.metrics:
                    data = {
                        "name": metric.name,
                        "value": metric.value,
                        "labels": metric.labels,
                        "timestamp": metric.timestamp,
                        "unit": metric.unit
                    }
                    f.write(json.dumps(data) + "\n")
        except Exception as e:
            print(f"[H67 MetricCollector] Error saving metrics: {e}")

    def _cleanup_expired_metrics(self):
        """Remove metrics older than retention period."""
        cutoff_time = time.time() - self.retention_seconds
        original_count = len(self.metrics)

        self.metrics = [m for m in self.metrics if m.timestamp >= cutoff_time]

        removed = original_count - len(self.metrics)
        if removed > 0:
            print(f"[H67 MetricCollector] Cleaned up {removed} expired metrics")

    def record_metric(self, name: str, value: float, labels: Dict[str, str] = None, unit: str = ""):
        """
        Record a metric observation (Prometheus pattern).

        Args:
            name: Metric name (e.g., "h59_offer_generation_latency_ms")
            value: Metric value
            labels: Dimensional labels (e.g., {"tier": "pro", "status": "success"})
            unit: Unit of measurement
        """
        metric = MetricSample(
            name=name,
            value=value,
            labels=labels or {},
            unit=unit
        )

        self.metrics.append(metric)

        # Periodic cleanup and persistence
        if len(self.metrics) % 100 == 0:
            self._cleanup_expired_metrics()
            self._save_metrics()

    def query_metrics(
        self,
        name: str,
        labels: Dict[str, str] = None,
        window_seconds: int = 3600
    ) -> List[MetricSample]:
        """
        Query metrics by name and labels within time window.

        Args:
            name: Metric name to query
            labels: Label filters (exact match)
            window_seconds: Time window to query (default: 1 hour)

        Returns:
            List of matching MetricSample objects
        """
        cutoff_time = time.time() - window_seconds

        results = []
        for metric in self.metrics:
            if metric.timestamp < cutoff_time:
                continue

            if metric.name != name:
                continue

            # Check label matching
            if labels:
                if not all(metric.labels.get(k) == v for k, v in labels.items()):
                    continue

            results.append(metric)

        return results

    def calculate_percentile(self, name: str, percentile: float = 95.0, window_seconds: int = 3600) -> Optional[float]:
        """
        Calculate percentile for a metric (e.g., P95 latency).

        Args:
            name: Metric name
            percentile: Percentile to calculate (0-100)
            window_seconds: Time window

        Returns:
            Percentile value or None if insufficient data
        """
        samples = self.query_metrics(name, window_seconds=window_seconds)

        if not samples:
            return None

        values = [s.value for s in samples]

        if len(values) < 30:  # Require at least 30 samples for statistical significance
            return None

        return statistics.quantiles(values, n=100)[int(percentile) - 1]

    def collect_golden_signals(self) -> Dict[str, GoldenSignal]:
        """
        Collect Four Golden Signals (Google SRE) from all agents.

        Returns:
            Dict of signal_name → GoldenSignal
        """
        signals = {}

        # Signal 1: LATENCY (P95 response time)
        h59_latency_p95 = self.calculate_percentile("h59_offer_generation_latency_ms", percentile=95, window_seconds=3600)

        if h59_latency_p95 is not None:
            signals["h59_latency"] = GoldenSignal(
                signal_type="latency",
                value=h59_latency_p95,
                unit="ms",
                p95_threshold=10000,  # 10s SLO from H59 spec
                status="healthy" if h59_latency_p95 < 10000 else "critical"
            )

        # Signal 2: TRAFFIC (requests per hour)
        h59_traffic = len(self.query_metrics("h59_offer_generation_latency_ms", window_seconds=3600))

        signals["h59_traffic"] = GoldenSignal(
            signal_type="traffic",
            value=h59_traffic,
            unit="requests/hour",
            status="healthy"
        )

        # Signal 3: ERRORS (error rate)
        h59_total = len(self.query_metrics("h59_offer_generation_latency_ms", window_seconds=3600))
        h59_errors = len(self.query_metrics("h59_offer_generation_errors", window_seconds=3600))

        if h59_total > 0:
            error_rate = (h59_errors / h59_total) * 100
            signals["h59_errors"] = GoldenSignal(
                signal_type="errors",
                value=error_rate,
                unit="percent",
                error_budget=2.0,  # 2% max error rate from H59 spec
                status="healthy" if error_rate < 2.0 else "warning"
            )

        # Signal 4: SATURATION (budget utilization)
        h63_budget_samples = self.query_metrics("h63_budget_utilization_percent", window_seconds=3600)

        if h63_budget_samples:
            latest_utilization = h63_budget_samples[-1].value
            signals["h63_saturation"] = GoldenSignal(
                signal_type="saturation",
                value=latest_utilization,
                unit="percent",
                error_budget=80.0,  # 80% warning threshold from H63 spec
                status="healthy" if latest_utilization < 80 else "warning"
            )

        return signals

    def collect_agent_health_metrics(self) -> Dict[str, Any]:
        """
        Collect comprehensive health metrics for all agents.

        Returns:
            Dict with per-agent health status and metrics
        """
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "agents": {}
        }

        # H59 Product Agent Metrics
        h59_metrics = self._collect_h59_metrics()
        if h59_metrics:
            metrics["agents"]["h59_product_agent"] = h59_metrics

        # H63 Cost Monitoring Agent Metrics
        h63_metrics = self._collect_h63_metrics()
        if h63_metrics:
            metrics["agents"]["h63_cost_monitoring"] = h63_metrics

        # H62 Pruner Agent Metrics
        h62_metrics = self._collect_h62_metrics()
        if h62_metrics:
            metrics["agents"]["h62_codebase_pruner"] = h62_metrics

        return metrics

    def _collect_h59_metrics(self) -> Dict[str, Any]:
        """Collect H59 Product Agent specific metrics."""
        # Query recent H59 metrics (last 24 hours)
        latency_samples = self.query_metrics("h59_offer_generation_latency_ms", window_seconds=86400)
        cost_samples = self.query_metrics("h59_offer_generation_cost_usd", window_seconds=86400)

        if not latency_samples:
            return None

        latencies = [s.value for s in latency_samples]
        costs = [s.value for s in cost_samples] if cost_samples else []

        return {
            "total_offers_generated_24h": len(latency_samples),
            "avg_latency_ms": statistics.mean(latencies) if latencies else 0,
            "p95_latency_ms": self.calculate_percentile("h59_offer_generation_latency_ms", percentile=95, window_seconds=86400) or 0,
            "p99_latency_ms": self.calculate_percentile("h59_offer_generation_latency_ms", percentile=99, window_seconds=86400) or 0,
            "avg_cost_usd": statistics.mean(costs) if costs else 0,
            "total_cost_24h_usd": sum(costs) if costs else 0,
            "slo_compliance_percent": (sum(1 for l in latencies if l < 10000) / len(latencies) * 100) if latencies else 100,
            "status": "healthy" if all(l < 10000 for l in latencies[-10:]) else "degraded"
        }

    def _collect_h63_metrics(self) -> Dict[str, Any]:
        """Collect H63 Cost Monitoring Agent metrics."""
        utilization_samples = self.query_metrics("h63_budget_utilization_percent", window_seconds=86400)
        breach_samples = self.query_metrics("h63_budget_breaches", window_seconds=604800)  # 7 days

        if not utilization_samples:
            return None

        current_utilization = utilization_samples[-1].value
        total_breaches_7d = len(breach_samples)

        return {
            "current_budget_utilization_percent": current_utilization,
            "budget_breaches_7d": total_breaches_7d,
            "status": "COMPLIANT" if current_utilization < 80 else "WARNING" if current_utilization < 100 else "BREACHED"
        }

    def _collect_h62_metrics(self) -> Dict[str, Any]:
        """Collect H62 Pruner Agent metrics."""
        redundancy_samples = self.query_metrics("h62_redundancy_percent", window_seconds=86400)
        savings_samples = self.query_metrics("h62_ci_cost_savings_usd", window_seconds=2592000)  # 30 days

        if not redundancy_samples:
            return None

        current_redundancy = redundancy_samples[-1].value
        total_savings_30d = sum(s.value for s in savings_samples)

        return {
            "current_redundancy_percent": current_redundancy,
            "total_savings_30d_usd": total_savings_30d,
            "avg_savings_per_run_usd": total_savings_30d / len(savings_samples) if savings_samples else 0,
            "status": "optimal" if current_redundancy < 5.0 else "actionable"
        }

    def export_prometheus_format(self) -> str:
        """
        Export metrics in Prometheus text format for /metrics endpoint.

        Returns:
            Prometheus-formatted metrics string
        """
        output = []
        output.append("# HELP aican_h67_monitoring_version H67 Monitoring Agent version")
        output.append("# TYPE aican_h67_monitoring_version gauge")
        output.append("aican_h67_monitoring_version{version=\"1.0.0\"} 1")
        output.append("")

        # Golden Signals
        signals = self.collect_golden_signals()

        for signal_name, signal in signals.items():
            metric_name = f"aican_{signal_name}_{signal.signal_type}"
            output.append(f"# HELP {metric_name} {signal.signal_type.capitalize()} metric for {signal_name}")
            output.append(f"# TYPE {metric_name} gauge")
            output.append(f'{metric_name}{{unit="{signal.unit}",status="{signal.status}"}} {signal.value}')
            output.append("")

        # Total metrics collected
        output.append("# HELP aican_h67_total_metrics_collected Total metrics in storage")
        output.append("# TYPE aican_h67_total_metrics_collected counter")
        output.append(f"aican_h67_total_metrics_collected {len(self.metrics)}")

        return "\n".join(output)


if __name__ == "__main__":
    """Self-test: Verify metric collection and querying works."""
    print("\n" + "=" * 70)
    print("MetricCollector Self-Test")
    print("=" * 70)

    collector = MetricCollector()

    # Test metric recording
    print("\n[Test] Recording sample metrics...")
    for i in range(50):
        collector.record_metric("h59_offer_generation_latency_ms", 5000 + (i * 100), {"tier": "pro"}, "ms")
        collector.record_metric("h59_offer_generation_cost_usd", 0.05 + (i * 0.001), {"tier": "pro"}, "usd")

    collector.record_metric("h63_budget_utilization_percent", 35.0, {}, "percent")
    collector.record_metric("h62_redundancy_percent", 4.2, {}, "percent")

    print(f"  Recorded {len(collector.metrics)} metrics")

    # Test querying
    print("\n[Test] Querying metrics...")
    h59_latencies = collector.query_metrics("h59_offer_generation_latency_ms", window_seconds=3600)
    print(f"  Found {len(h59_latencies)} H59 latency samples")

    # Test percentile calculation
    print("\n[Test] Calculating P95 latency...")
    p95 = collector.calculate_percentile("h59_offer_generation_latency_ms", percentile=95)
    print(f"  P95 latency: {p95:.2f}ms" if p95 else "  Insufficient data for P95")

    # Test Golden Signals
    print("\n[Test] Collecting Golden Signals...")
    signals = collector.collect_golden_signals()
    for name, signal in signals.items():
        print(f"  {name}: {signal.value:.2f} {signal.unit} (status: {signal.status})")

    # Test Prometheus export
    print("\n[Test] Exporting Prometheus format...")
    prometheus_output = collector.export_prometheus_format()
    print(f"  Generated {len(prometheus_output.splitlines())} lines of Prometheus metrics")

    print("\n✅ [MetricCollector Self-Test Complete]")
