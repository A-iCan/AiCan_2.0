"""Hypothesis Metrics Monitoring Module

Provides real-time tracking and alerting for hypothesis validation metrics.

Components:
- hypothesis_metrics_monitor: Core metrics tracking and calculation
- dashboard_server: REST API and web dashboard for metrics visualization
"""

from .hypothesis_metrics_monitor import (
    HypothesisMetricsMonitor,
    HypothesisRecord,
    MetricsSnapshot,
)

__all__ = [
    "HypothesisMetricsMonitor",
    "HypothesisRecord",
    "MetricsSnapshot",
]
