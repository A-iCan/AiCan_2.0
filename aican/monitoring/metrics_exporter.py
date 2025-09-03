"""
Prometheus Metrics Exporter for AiCan 2.0
Provides comprehensive metrics export for monitoring and observability
"""

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Callable, Union, Set
import threading
import json
from collections import defaultdict, deque

# Optional Prometheus integration
try:
    from prometheus_client import (
        Counter,
        Histogram,
        Gauge,
        Info,
        CollectorRegistry,
        generate_latest,
    )

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

    # Mock classes for when prometheus_client is not available
    class Counter:
        def __init__(self, *args, **kwargs):
            pass

        def inc(self, *args, **kwargs):
            pass

        def labels(self, *args, **kwargs):
            return self

    class Histogram:
        def __init__(self, *args, **kwargs):
            pass

        def observe(self, *args, **kwargs):
            pass

        def labels(self, *args, **kwargs):
            return self

    class Gauge:
        def __init__(self, *args, **kwargs):
            pass

        def set(self, *args, **kwargs):
            pass

        def inc(self, *args, **kwargs):
            pass

        def dec(self, *args, **kwargs):
            pass

        def labels(self, *args, **kwargs):
            return self

    class Info:
        def __init__(self, *args, **kwargs):
            pass

        def info(self, *args, **kwargs):
            pass

    class CollectorRegistry:
        def __init__(self):
            pass

    def generate_latest(registry):
        return ""


class MetricType(Enum):
    """Metric types"""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    INFO = "info"


@dataclass
class MetricDefinition:
    """Definition of a metric"""

    name: str
    description: str
    metric_type: MetricType
    labels: List[str] = field(default_factory=list)
    buckets: Optional[List[float]] = None  # For histograms


@dataclass
class MetricValue:
    """Metric value with metadata"""

    name: str
    value: Union[int, float, str]
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class BaseMetricsCollector(ABC):
    """Base metrics collector interface"""

    @abstractmethod
    def collect_metrics(self) -> List[MetricValue]:
        """Collect metrics from source"""
        pass

    @abstractmethod
    def get_metric_definitions(self) -> List[MetricDefinition]:
        """Get metric definitions"""
        pass


class WorkflowMetricsCollector(BaseMetricsCollector):
    """Collects workflow execution metrics"""

    def __init__(self, workflow_executor=None):
        self.workflow_executor = workflow_executor
        self.logger = logging.getLogger(__name__)

    def collect_metrics(self) -> List[MetricValue]:
        """Collect workflow metrics"""
        metrics = []

        if not self.workflow_executor:
            return metrics

        try:
            # Get performance metrics
            perf_metrics = self.workflow_executor.get_performance_metrics()

            # Total workflows executed
            metrics.append(
                MetricValue(
                    name="aican_workflows_total",
                    value=perf_metrics.get("total_workflows", 0),
                )
            )

            # Successful workflows
            metrics.append(
                MetricValue(
                    name="aican_workflows_successful_total",
                    value=perf_metrics.get("successful_workflows", 0),
                )
            )

            # Average execution time
            metrics.append(
                MetricValue(
                    name="aican_workflow_execution_time_seconds",
                    value=perf_metrics.get("average_execution_time", 0.0),
                )
            )

            # Strategy-specific metrics
            strategy_metrics = perf_metrics.get("strategy_performance", {})
            for strategy, stats in strategy_metrics.items():
                metrics.extend(
                    [
                        MetricValue(
                            name="aican_workflow_strategy_executions_total",
                            value=stats.get("executions", 0),
                            labels={"strategy": strategy},
                        ),
                        MetricValue(
                            name="aican_workflow_strategy_successes_total",
                            value=stats.get("successes", 0),
                            labels={"strategy": strategy},
                        ),
                        MetricValue(
                            name="aican_workflow_strategy_avg_time_seconds",
                            value=stats.get("avg_time", 0.0),
                            labels={"strategy": strategy},
                        ),
                    ]
                )

        except Exception as e:
            self.logger.error(f"Failed to collect workflow metrics: {e}")

        return metrics

    def get_metric_definitions(self) -> List[MetricDefinition]:
        """Get workflow metric definitions"""
        return [
            MetricDefinition(
                name="aican_workflows_total",
                description="Total number of workflows executed",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_workflows_successful_total",
                description="Total number of successful workflows",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_workflow_execution_time_seconds",
                description="Average workflow execution time in seconds",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_workflow_strategy_executions_total",
                description="Total executions per strategy",
                metric_type=MetricType.COUNTER,
                labels=["strategy"],
            ),
            MetricDefinition(
                name="aican_workflow_strategy_successes_total",
                description="Total successes per strategy",
                metric_type=MetricType.COUNTER,
                labels=["strategy"],
            ),
            MetricDefinition(
                name="aican_workflow_strategy_avg_time_seconds",
                description="Average execution time per strategy",
                metric_type=MetricType.GAUGE,
                labels=["strategy"],
            ),
        ]


class AgentMetricsCollector(BaseMetricsCollector):
    """Collects agent-related metrics"""

    def __init__(self, tu_agent_supervisor=None, agent_registry=None):
        self.tu_agent_supervisor = tu_agent_supervisor
        self.agent_registry = agent_registry
        self.logger = logging.getLogger(__name__)

    def collect_metrics(self) -> List[MetricValue]:
        """Collect agent metrics"""
        metrics = []

        # Tu Agent metrics
        if self.tu_agent_supervisor:
            try:
                approval_metrics = self.tu_agent_supervisor.get_approval_metrics()

                metrics.extend(
                    [
                        MetricValue(
                            name="aican_agent_approval_requests_total",
                            value=approval_metrics["metrics"]["total_requests"],
                        ),
                        MetricValue(
                            name="aican_agent_approvals_total",
                            value=approval_metrics["metrics"]["approved_requests"],
                        ),
                        MetricValue(
                            name="aican_agent_rejections_total",
                            value=approval_metrics["metrics"]["rejected_requests"],
                        ),
                        MetricValue(
                            name="aican_agent_escalations_total",
                            value=approval_metrics["metrics"]["escalated_requests"],
                        ),
                        MetricValue(
                            name="aican_agent_approval_response_time_seconds",
                            value=approval_metrics["metrics"]["average_response_time"],
                        ),
                        MetricValue(
                            name="aican_agent_pending_requests",
                            value=approval_metrics["pending_requests"],
                        ),
                        MetricValue(
                            name="aican_agent_active_sessions",
                            value=approval_metrics["active_sessions"],
                        ),
                    ]
                )

            except Exception as e:
                self.logger.error(f"Failed to collect Tu Agent metrics: {e}")

        # Agent registry metrics
        if self.agent_registry:
            try:
                from aican.agents.registry import AGENT_REGISTRY

                metrics.append(
                    MetricValue(
                        name="aican_available_agent_types", value=len(AGENT_REGISTRY)
                    )
                )
            except Exception as e:
                self.logger.error(f"Failed to collect agent registry metrics: {e}")

        return metrics

    def get_metric_definitions(self) -> List[MetricDefinition]:
        """Get agent metric definitions"""
        return [
            MetricDefinition(
                name="aican_agent_approval_requests_total",
                description="Total approval requests to Tu Agent",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_agent_approvals_total",
                description="Total approvals by Tu Agent",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_agent_rejections_total",
                description="Total rejections by Tu Agent",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_agent_escalations_total",
                description="Total escalations by Tu Agent",
                metric_type=MetricType.COUNTER,
            ),
            MetricDefinition(
                name="aican_agent_approval_response_time_seconds",
                description="Average approval response time",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_agent_pending_requests",
                description="Number of pending approval requests",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_agent_active_sessions",
                description="Number of active agent sessions",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_available_agent_types",
                description="Number of available agent types",
                metric_type=MetricType.GAUGE,
            ),
        ]


class CircuitBreakerMetricsCollector(BaseMetricsCollector):
    """Collects circuit breaker metrics"""

    def __init__(self, circuit_breaker_manager=None):
        self.circuit_breaker_manager = circuit_breaker_manager
        self.logger = logging.getLogger(__name__)

    def collect_metrics(self) -> List[MetricValue]:
        """Collect circuit breaker metrics"""
        metrics = []

        if not self.circuit_breaker_manager:
            return metrics

        try:
            all_status = self.circuit_breaker_manager.get_all_status()

            for breaker_name, status in all_status.items():
                # Circuit breaker state (encoded as number: CLOSED=0, HALF_OPEN=1, OPEN=2)
                state_value = {"closed": 0, "half_open": 1, "open": 2}.get(
                    status["state"], 0
                )

                metrics.extend(
                    [
                        MetricValue(
                            name="aican_circuit_breaker_state",
                            value=state_value,
                            labels={"breaker": breaker_name},
                        ),
                        MetricValue(
                            name="aican_circuit_breaker_failure_count",
                            value=status["failure_count"],
                            labels={"breaker": breaker_name},
                        ),
                        MetricValue(
                            name="aican_circuit_breaker_success_count",
                            value=status["success_count"],
                            labels={"breaker": breaker_name},
                        ),
                    ]
                )

                # Add metrics data if available
                if "metrics" in status:
                    breaker_metrics = status["metrics"]
                    metrics.extend(
                        [
                            MetricValue(
                                name="aican_circuit_breaker_total_calls",
                                value=breaker_metrics.get("total_calls", 0),
                                labels={"breaker": breaker_name},
                            ),
                            MetricValue(
                                name="aican_circuit_breaker_failure_rate",
                                value=breaker_metrics.get("failure_rate", 0.0),
                                labels={"breaker": breaker_name},
                            ),
                            MetricValue(
                                name="aican_circuit_breaker_avg_response_time_seconds",
                                value=breaker_metrics.get("avg_response_time", 0.0),
                                labels={"breaker": breaker_name},
                            ),
                        ]
                    )

        except Exception as e:
            self.logger.error(f"Failed to collect circuit breaker metrics: {e}")

        return metrics

    def get_metric_definitions(self) -> List[MetricDefinition]:
        """Get circuit breaker metric definitions"""
        return [
            MetricDefinition(
                name="aican_circuit_breaker_state",
                description="Circuit breaker state (0=closed, 1=half_open, 2=open)",
                metric_type=MetricType.GAUGE,
                labels=["breaker"],
            ),
            MetricDefinition(
                name="aican_circuit_breaker_failure_count",
                description="Circuit breaker failure count",
                metric_type=MetricType.GAUGE,
                labels=["breaker"],
            ),
            MetricDefinition(
                name="aican_circuit_breaker_success_count",
                description="Circuit breaker success count",
                metric_type=MetricType.GAUGE,
                labels=["breaker"],
            ),
            MetricDefinition(
                name="aican_circuit_breaker_total_calls",
                description="Total calls through circuit breaker",
                metric_type=MetricType.COUNTER,
                labels=["breaker"],
            ),
            MetricDefinition(
                name="aican_circuit_breaker_failure_rate",
                description="Circuit breaker failure rate",
                metric_type=MetricType.GAUGE,
                labels=["breaker"],
            ),
            MetricDefinition(
                name="aican_circuit_breaker_avg_response_time_seconds",
                description="Average response time through circuit breaker",
                metric_type=MetricType.GAUGE,
                labels=["breaker"],
            ),
        ]


class SystemHealthMetricsCollector(BaseMetricsCollector):
    """Collects system health metrics"""

    def __init__(self, orchestrator=None):
        self.orchestrator = orchestrator
        self.logger = logging.getLogger(__name__)
        self.start_time = time.time()

    def collect_metrics(self) -> List[MetricValue]:
        """Collect system health metrics"""
        metrics = []

        # System uptime
        uptime = time.time() - self.start_time
        metrics.append(MetricValue(name="aican_system_uptime_seconds", value=uptime))

        # Orchestrator status
        if self.orchestrator:
            try:
                status = self.orchestrator.get_status()
                metrics.extend(
                    [
                        MetricValue(
                            name="aican_orchestrator_initialized",
                            value=1 if status.get("initialized", False) else 0,
                        ),
                        MetricValue(
                            name="aican_orchestrator_uptime_seconds",
                            value=status.get("uptime_seconds", 0),
                        ),
                    ]
                )

                # Available strategies
                strategies = self.orchestrator.get_available_strategies()
                metrics.append(
                    MetricValue(
                        name="aican_available_strategies", value=len(strategies)
                    )
                )

            except Exception as e:
                self.logger.error(f"Failed to collect orchestrator metrics: {e}")

        return metrics

    def get_metric_definitions(self) -> List[MetricDefinition]:
        """Get system health metric definitions"""
        return [
            MetricDefinition(
                name="aican_system_uptime_seconds",
                description="System uptime in seconds",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_orchestrator_initialized",
                description="Whether orchestrator is initialized (1=yes, 0=no)",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_orchestrator_uptime_seconds",
                description="Orchestrator uptime in seconds",
                metric_type=MetricType.GAUGE,
            ),
            MetricDefinition(
                name="aican_available_strategies",
                description="Number of available execution strategies",
                metric_type=MetricType.GAUGE,
            ),
        ]


class PrometheusMetricsExporter:
    """Prometheus metrics exporter"""

    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        self.collectors: List[BaseMetricsCollector] = []
        self.prometheus_metrics: Dict[str, Union[Counter, Gauge, Histogram, Info]] = {}
        self.logger = logging.getLogger(__name__)
        self.lock = threading.RLock()

        if not PROMETHEUS_AVAILABLE:
            self.logger.warning(
                "Prometheus client not available, metrics will not be exported"
            )

    async def initialize(self) -> None:
        """Initialize the Prometheus metrics exporter"""
        try:
            # Initialize registry if needed
            if not hasattr(self.registry, "_collector_to_names"):
                self.logger.debug("Prometheus registry initialized")

            # Log initialization status
            self.logger.info(
                f"Prometheus metrics exporter initialized with {len(self.collectors)} collectors"
            )

            if not PROMETHEUS_AVAILABLE:
                self.logger.warning(
                    "Prometheus client not available - running in mock mode"
                )

        except Exception as e:
            self.logger.error(f"Failed to initialize Prometheus metrics exporter: {e}")
            raise

    def add_collector(self, collector: BaseMetricsCollector):
        """Add metrics collector"""
        self.collectors.append(collector)

        # Initialize Prometheus metrics
        self._initialize_prometheus_metrics(collector)

        self.logger.info(f"Added metrics collector: {collector.__class__.__name__}")

    def _initialize_prometheus_metrics(self, collector: BaseMetricsCollector):
        """Initialize Prometheus metrics for collector"""
        if not PROMETHEUS_AVAILABLE:
            return

        with self.lock:
            for metric_def in collector.get_metric_definitions():
                if metric_def.name not in self.prometheus_metrics:

                    if metric_def.metric_type == MetricType.COUNTER:
                        self.prometheus_metrics[metric_def.name] = Counter(
                            metric_def.name,
                            metric_def.description,
                            labelnames=metric_def.labels,
                            registry=self.registry,
                        )

                    elif metric_def.metric_type == MetricType.GAUGE:
                        self.prometheus_metrics[metric_def.name] = Gauge(
                            metric_def.name,
                            metric_def.description,
                            labelnames=metric_def.labels,
                            registry=self.registry,
                        )

                    elif metric_def.metric_type == MetricType.HISTOGRAM:
                        self.prometheus_metrics[metric_def.name] = Histogram(
                            metric_def.name,
                            metric_def.description,
                            labelnames=metric_def.labels,
                            buckets=metric_def.buckets,
                            registry=self.registry,
                        )

                    elif metric_def.metric_type == MetricType.INFO:
                        self.prometheus_metrics[metric_def.name] = Info(
                            metric_def.name,
                            metric_def.description,
                            registry=self.registry,
                        )

    def update_metrics(self):
        """Update all Prometheus metrics"""
        if not PROMETHEUS_AVAILABLE:
            return

        with self.lock:
            for collector in self.collectors:
                try:
                    metric_values = collector.collect_metrics()

                    for metric_value in metric_values:
                        prometheus_metric = self.prometheus_metrics.get(
                            metric_value.name
                        )

                        if prometheus_metric:
                            if metric_value.labels:
                                labeled_metric = prometheus_metric.labels(
                                    **metric_value.labels
                                )
                            else:
                                labeled_metric = prometheus_metric

                            # Update based on metric type
                            if isinstance(prometheus_metric, (Counter, Gauge)):
                                if hasattr(labeled_metric, "set"):
                                    labeled_metric.set(metric_value.value)
                                else:
                                    # For counters, we need to track the delta
                                    # This is a simplified approach
                                    labeled_metric._value._value = metric_value.value

                            elif isinstance(prometheus_metric, Histogram):
                                labeled_metric.observe(metric_value.value)

                            elif isinstance(prometheus_metric, Info):
                                if isinstance(metric_value.value, dict):
                                    labeled_metric.info(metric_value.value)

                except Exception as e:
                    self.logger.error(
                        f"Failed to update metrics from {collector.__class__.__name__}: {e}"
                    )

    def get_metrics_output(self) -> str:
        """Get metrics in Prometheus format"""
        if not PROMETHEUS_AVAILABLE:
            return "# Prometheus client not available\n"

        self.update_metrics()
        return generate_latest(self.registry).decode("utf-8")

    def get_metrics_json(self) -> Dict[str, Any]:
        """Get metrics in JSON format"""
        metrics_data = {}

        for collector in self.collectors:
            try:
                metric_values = collector.collect_metrics()
                collector_name = collector.__class__.__name__

                metrics_data[collector_name] = []
                for metric_value in metric_values:
                    metrics_data[collector_name].append(
                        {
                            "name": metric_value.name,
                            "value": metric_value.value,
                            "labels": metric_value.labels,
                            "timestamp": metric_value.timestamp.isoformat(),
                        }
                    )

            except Exception as e:
                self.logger.error(
                    f"Failed to collect JSON metrics from {collector.__class__.__name__}: {e}"
                )

        return metrics_data


# Global metrics exporter instance
metrics_exporter = PrometheusMetricsExporter()


# Convenience functions
def initialize_metrics_system(
    orchestrator=None,
    tu_agent_supervisor=None,
    circuit_breaker_manager=None,
    workflow_executor=None,
):
    """Initialize metrics system with system components"""

    # Add workflow metrics collector
    if workflow_executor:
        metrics_exporter.add_collector(WorkflowMetricsCollector(workflow_executor))

    # Add agent metrics collector
    if tu_agent_supervisor:
        metrics_exporter.add_collector(AgentMetricsCollector(tu_agent_supervisor))

    # Add circuit breaker metrics collector
    if circuit_breaker_manager:
        metrics_exporter.add_collector(
            CircuitBreakerMetricsCollector(circuit_breaker_manager)
        )

    # Add system health metrics collector
    if orchestrator:
        metrics_exporter.add_collector(SystemHealthMetricsCollector(orchestrator))

    logging.getLogger(__name__).info("Metrics system initialized")


def get_prometheus_metrics() -> str:
    """Get metrics in Prometheus format"""
    return metrics_exporter.get_metrics_output()


def get_metrics_json() -> Dict[str, Any]:
    """Get metrics in JSON format"""
    return metrics_exporter.get_metrics_json()


# Alias for compatibility
MetricsExporter = PrometheusMetricsExporter
