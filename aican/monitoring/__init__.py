"""
AiCan 2.0 Monitoring Module
Provides comprehensive metrics export and monitoring capabilities
"""

from .metrics_exporter import (
    PrometheusMetricsExporter,
    WorkflowMetricsCollector,
    AgentMetricsCollector,
    CircuitBreakerMetricsCollector,
    SystemHealthMetricsCollector,
    MetricType,
    MetricDefinition,
    MetricValue,
    metrics_exporter,
    initialize_metrics_system,
    get_prometheus_metrics,
    get_metrics_json,
)

from .intelligent_health_scorer import IntelligentHealthScorer

# Keep existing dashboard if it exists
try:
    from .dashboard import MonitoringDashboard

    dashboard_available = True
except ImportError:
    dashboard_available = False

__all__ = [
    "PrometheusMetricsExporter",
    "WorkflowMetricsCollector",
    "AgentMetricsCollector",
    "CircuitBreakerMetricsCollector",
    "SystemHealthMetricsCollector",
    "MetricType",
    "MetricDefinition",
    "MetricValue",
    "metrics_exporter",
    "initialize_metrics_system",
    "get_prometheus_metrics",
    "get_metrics_json",
    "IntelligentHealthScorer",
]

if dashboard_available:
    __all__.append("MonitoringDashboard")
