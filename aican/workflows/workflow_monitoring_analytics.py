#!/usr/bin/env python3
"""
Workflow Monitoring and Analytics System for AiCan 2.0

This module provides comprehensive monitoring, analytics, and reporting
capabilities for the workflow system.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from aican.monitoring.dashboard import MonitoringDashboard
from aican.monitoring.metrics_exporter import MetricsExporter
from aican.workflows.event_driven_workflow import WorkflowEvent, WorkflowEventType

# Configure logging
logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics collected"""

    COUNTER = auto()  # Monotonically increasing value
    GAUGE = auto()  # Point-in-time value
    HISTOGRAM = auto()  # Distribution of values
    SUMMARY = auto()  # Statistical summary


class AlertSeverity(Enum):
    """Alert severity levels"""

    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CRITICAL = auto()


@dataclass
class Metric:
    """Metric data point"""

    name: str
    value: float
    timestamp: datetime = field(default_factory=datetime.now)
    metric_type: MetricType = MetricType.GAUGE
    labels: Dict[str, str] = field(default_factory=dict)
    unit: str = ""


@dataclass
class Alert:
    """Alert definition"""

    alert_id: str
    name: str
    condition: str
    threshold: float
    severity: AlertSeverity = AlertSeverity.WARNING
    duration: timedelta = timedelta(minutes=5)
    cooldown: timedelta = timedelta(minutes=15)
    actions: List[str] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)
    active: bool = True
    last_triggered: Optional[datetime] = None


@dataclass
class WorkflowMetrics:
    """Metrics for a specific workflow"""

    workflow_id: str
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None

    # Counters
    tasks_created: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    tasks_retried: int = 0

    # Timing metrics
    phase_durations: Dict[str, float] = field(default_factory=dict)
    task_durations: List[float] = field(default_factory=list)

    # Resource metrics
    cpu_usage: List[float] = field(default_factory=list)
    memory_usage: List[float] = field(default_factory=list)

    # Tool metrics
    tool_executions: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    tool_failures: Dict[str, int] = field(default_factory=lambda: defaultdict(int))

    # Agent metrics
    agent_assignments: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    agent_performance: Dict[str, List[float]] = field(
        default_factory=lambda: defaultdict(list)
    )

    # Error tracking
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[Dict[str, Any]] = field(default_factory=list)


class WorkflowMonitoringAnalytics:
    """Comprehensive monitoring and analytics for workflows"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # Metrics storage
        self._workflow_metrics: Dict[str, WorkflowMetrics] = {}
        self._global_metrics: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=10000)
        )

        # Alerts
        self._alerts: Dict[str, Alert] = {}
        self._active_alerts: Dict[str, Dict[str, Any]] = {}

        # Analytics
        self._analytics_cache: Dict[str, Any] = {}
        self._analytics_cache_ttl = 300  # 5 minutes

        # Real-time monitoring
        self._monitoring_tasks: Dict[str, asyncio.Task] = {}
        self._monitoring_interval = 5  # seconds

        # Exporters
        self.metrics_exporter = MetricsExporter()
        self.dashboard = None

        # Statistics
        self._stats = {
            "total_workflows_monitored": 0,
            "active_workflows": 0,
            "total_metrics_collected": 0,
            "alerts_triggered": 0,
            "alerts_resolved": 0,
        }

        # Initialize default alerts
        self._initialize_default_alerts()

    def _initialize_default_alerts(self) -> None:
        """Initialize default alert rules"""
        default_alerts = [
            Alert(
                alert_id="high_error_rate",
                name="High Error Rate",
                condition="error_rate > threshold",
                threshold=0.1,
                severity=AlertSeverity.WARNING,
                actions=["notify", "log"],
            ),
            Alert(
                alert_id="task_duration_high",
                name="Task Duration High",
                condition="avg_task_duration > threshold",
                threshold=300,  # 5 minutes
                severity=AlertSeverity.WARNING,
                actions=["notify", "investigate"],
            ),
            Alert(
                alert_id="resource_exhaustion",
                name="Resource Exhaustion",
                condition="cpu_usage > threshold or memory_usage > threshold",
                threshold=90,
                severity=AlertSeverity.ERROR,
                actions=["notify", "scale", "throttle"],
            ),
            Alert(
                alert_id="workflow_stalled",
                name="Workflow Stalled",
                condition="time_since_last_task > threshold",
                threshold=600,  # 10 minutes
                severity=AlertSeverity.ERROR,
                actions=["notify", "investigate", "restart"],
            ),
            Alert(
                alert_id="critical_failure",
                name="Critical Failure",
                condition="consecutive_failures > threshold",
                threshold=5,
                severity=AlertSeverity.CRITICAL,
                actions=["notify", "escalate", "stop"],
            ),
        ]

        for alert in default_alerts:
            self._alerts[alert.alert_id] = alert

    async def start_monitoring(self, workflow_id: str) -> None:
        """Start monitoring a workflow"""
        if workflow_id in self._workflow_metrics:
            logger.warning(f"Workflow {workflow_id} already being monitored")
            return

        # Initialize metrics
        self._workflow_metrics[workflow_id] = WorkflowMetrics(workflow_id=workflow_id)
        self._stats["total_workflows_monitored"] += 1
        self._stats["active_workflows"] += 1

        # Start monitoring task
        self._monitoring_tasks[workflow_id] = asyncio.create_task(
            self._monitor_workflow(workflow_id)
        )

        logger.info(f"Started monitoring workflow {workflow_id}")

    async def stop_monitoring(self, workflow_id: str) -> None:
        """Stop monitoring a workflow"""
        if workflow_id not in self._workflow_metrics:
            return

        # Stop monitoring task
        if workflow_id in self._monitoring_tasks:
            self._monitoring_tasks[workflow_id].cancel()
            try:
                await self._monitoring_tasks[workflow_id]
            except asyncio.CancelledError:
                pass
            del self._monitoring_tasks[workflow_id]

        # Finalize metrics
        metrics = self._workflow_metrics[workflow_id]
        metrics.end_time = datetime.now()

        # Generate final report
        await self._generate_workflow_report(workflow_id)

        self._stats["active_workflows"] -= 1
        logger.info(f"Stopped monitoring workflow {workflow_id}")

    async def _monitor_workflow(self, workflow_id: str) -> None:
        """Continuous monitoring loop for a workflow"""
        while workflow_id in self._workflow_metrics:
            try:
                # Collect metrics
                await self._collect_workflow_metrics(workflow_id)

                # Check alerts
                await self._check_alerts(workflow_id)

                # Export metrics
                await self._export_metrics(workflow_id)

                # Update analytics
                self._update_analytics(workflow_id)

                await asyncio.sleep(self._monitoring_interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitoring error for workflow {workflow_id}: {e}")
                await asyncio.sleep(self._monitoring_interval * 2)

    async def _collect_workflow_metrics(self, workflow_id: str) -> None:
        """Collect metrics for a workflow"""
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return

        # Collect system metrics
        import psutil

        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)
        metrics.cpu_usage.append(cpu_percent)
        self._record_metric(
            Metric(
                name="workflow_cpu_usage",
                value=cpu_percent,
                metric_type=MetricType.GAUGE,
                labels={"workflow_id": workflow_id},
                unit="percent",
            )
        )

        # Memory usage
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        metrics.memory_usage.append(memory_percent)
        self._record_metric(
            Metric(
                name="workflow_memory_usage",
                value=memory_percent,
                metric_type=MetricType.GAUGE,
                labels={"workflow_id": workflow_id},
                unit="percent",
            )
        )

        # Task metrics
        self._record_metric(
            Metric(
                name="workflow_tasks_completed",
                value=metrics.tasks_completed,
                metric_type=MetricType.COUNTER,
                labels={"workflow_id": workflow_id},
            )
        )

        self._record_metric(
            Metric(
                name="workflow_tasks_failed",
                value=metrics.tasks_failed,
                metric_type=MetricType.COUNTER,
                labels={"workflow_id": workflow_id},
            )
        )

        # Calculate derived metrics
        if metrics.tasks_created > 0:
            completion_rate = metrics.tasks_completed / metrics.tasks_created
            self._record_metric(
                Metric(
                    name="workflow_completion_rate",
                    value=completion_rate,
                    metric_type=MetricType.GAUGE,
                    labels={"workflow_id": workflow_id},
                    unit="ratio",
                )
            )

        self._stats["total_metrics_collected"] += 5

    async def _check_alerts(self, workflow_id: str) -> None:
        """Check alert conditions for a workflow"""
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return

        for alert_id, alert in self._alerts.items():
            if not alert.active:
                continue

            # Check if alert is in cooldown
            if alert.last_triggered:
                if datetime.now() - alert.last_triggered < alert.cooldown:
                    continue

            # Evaluate alert condition
            triggered = self._evaluate_alert_condition(alert, metrics)

            if triggered:
                await self._trigger_alert(workflow_id, alert, metrics)

    def _evaluate_alert_condition(self, alert: Alert, metrics: WorkflowMetrics) -> bool:
        """Evaluate if alert condition is met"""
        try:
            # Calculate metrics for evaluation
            context = {
                "error_rate": metrics.tasks_failed / max(1, metrics.tasks_created),
                "avg_task_duration": (
                    statistics.mean(metrics.task_durations)
                    if metrics.task_durations
                    else 0
                ),
                "cpu_usage": metrics.cpu_usage[-1] if metrics.cpu_usage else 0,
                "memory_usage": metrics.memory_usage[-1] if metrics.memory_usage else 0,
                "time_since_last_task": (
                    datetime.now() - metrics.start_time
                ).total_seconds(),
                "consecutive_failures": self._count_consecutive_failures(metrics),
                "threshold": alert.threshold,
            }

            # Evaluate condition (simplified evaluation)
            if alert.alert_id == "high_error_rate":
                return context["error_rate"] > alert.threshold
            elif alert.alert_id == "task_duration_high":
                return context["avg_task_duration"] > alert.threshold
            elif alert.alert_id == "resource_exhaustion":
                return (
                    context["cpu_usage"] > alert.threshold
                    or context["memory_usage"] > alert.threshold
                )
            elif alert.alert_id == "workflow_stalled":
                return context["time_since_last_task"] > alert.threshold
            elif alert.alert_id == "critical_failure":
                return context["consecutive_failures"] > alert.threshold

            return False

        except Exception as e:
            logger.error(f"Error evaluating alert condition: {e}")
            return False

    async def _trigger_alert(
        self, workflow_id: str, alert: Alert, metrics: WorkflowMetrics
    ) -> None:
        """Trigger an alert"""
        alert_key = f"{workflow_id}:{alert.alert_id}"

        # Check if alert is already active
        if alert_key in self._active_alerts:
            return

        # Create alert instance
        alert_instance = {
            "alert_id": alert.alert_id,
            "workflow_id": workflow_id,
            "triggered_at": datetime.now(),
            "severity": alert.severity,
            "message": self._generate_alert_message(alert, metrics),
            "context": {
                "error_rate": metrics.tasks_failed / max(1, metrics.tasks_created),
                "tasks_completed": metrics.tasks_completed,
                "tasks_failed": metrics.tasks_failed,
            },
        }

        self._active_alerts[alert_key] = alert_instance
        alert.last_triggered = datetime.now()
        self._stats["alerts_triggered"] += 1

        # Execute alert actions
        for action in alert.actions:
            await self._execute_alert_action(action, alert_instance)

        logger.warning(f"Alert triggered: {alert.name} for workflow {workflow_id}")

    async def _execute_alert_action(
        self, action: str, alert_instance: Dict[str, Any]
    ) -> None:
        """Execute alert action"""
        if action == "notify":
            # Send notification
            logger.warning(f"ALERT: {alert_instance['message']}")
        elif action == "log":
            # Log alert details
            logger.error(f"Alert details: {json.dumps(alert_instance, default=str)}")
        elif action == "escalate":
            # Escalate to Tu Agent
            logger.critical(
                f"Escalating alert to Tu Agent: {alert_instance['alert_id']}"
            )
        elif action == "investigate":
            # Trigger investigation
            logger.info(
                f"Triggering investigation for alert: {alert_instance['alert_id']}"
            )
        elif action == "scale":
            # Trigger scaling
            logger.info(
                f"Triggering resource scaling for alert: {alert_instance['alert_id']}"
            )
        elif action == "throttle":
            # Throttle workflow
            logger.info(
                f"Throttling workflow due to alert: {alert_instance['alert_id']}"
            )
        elif action == "restart":
            # Restart workflow
            logger.info(
                f"Restarting workflow due to alert: {alert_instance['alert_id']}"
            )
        elif action == "stop":
            # Stop workflow
            logger.critical(
                f"Stopping workflow due to alert: {alert_instance['alert_id']}"
            )

    def _count_consecutive_failures(self, metrics: WorkflowMetrics) -> int:
        """Count consecutive task failures"""
        # This would track actual consecutive failures
        # For now, return a simple count
        return min(metrics.tasks_failed, 10)

    def _generate_alert_message(self, alert: Alert, metrics: WorkflowMetrics) -> str:
        """Generate alert message"""
        error_rate = metrics.tasks_failed / max(1, metrics.tasks_created)

        messages = {
            "high_error_rate": f"High error rate detected: {error_rate:.1%} (threshold: {alert.threshold:.1%})",
            "task_duration_high": f"Task duration exceeds threshold: {statistics.mean(metrics.task_durations):.1f}s",
            "resource_exhaustion": f"Resource usage critical: CPU {metrics.cpu_usage[-1]:.1f}%, Memory {metrics.memory_usage[-1]:.1f}%",
            "workflow_stalled": f"Workflow appears stalled - no progress for {alert.threshold}s",
            "critical_failure": f"Critical failure detected - {metrics.tasks_failed} consecutive failures",
        }

        return messages.get(alert.alert_id, f"Alert {alert.name} triggered")

    async def _export_metrics(self, workflow_id: str) -> None:
        """Export metrics for external consumption"""
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return

        # Prepare metrics for export
        export_data = {
            "workflow_id": workflow_id,
            "timestamp": datetime.now().isoformat(),
            "metrics": {
                "tasks": {
                    "created": metrics.tasks_created,
                    "completed": metrics.tasks_completed,
                    "failed": metrics.tasks_failed,
                    "retried": metrics.tasks_retried,
                },
                "performance": {
                    "avg_task_duration": (
                        statistics.mean(metrics.task_durations)
                        if metrics.task_durations
                        else 0
                    ),
                    "completion_rate": metrics.tasks_completed
                    / max(1, metrics.tasks_created),
                },
                "resources": {
                    "cpu_usage_avg": (
                        statistics.mean(metrics.cpu_usage) if metrics.cpu_usage else 0
                    ),
                    "memory_usage_avg": (
                        statistics.mean(metrics.memory_usage)
                        if metrics.memory_usage
                        else 0
                    ),
                },
            },
        }

        # Export through metrics exporter
        await self.metrics_exporter.export_metrics(export_data)

    def _update_analytics(self, workflow_id: str) -> None:
        """Update analytics cache"""
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return

        # Update workflow-specific analytics
        analytics = self._calculate_workflow_analytics(metrics)
        self._analytics_cache[f"workflow_{workflow_id}"] = {
            "data": analytics,
            "timestamp": datetime.now(),
        }

        # Update global analytics
        self._update_global_analytics()

    def _calculate_workflow_analytics(self, metrics: WorkflowMetrics) -> Dict[str, Any]:
        """Calculate analytics for a workflow"""
        duration = (metrics.end_time or datetime.now()) - metrics.start_time

        analytics = {
            "duration_seconds": duration.total_seconds(),
            "throughput": metrics.tasks_completed / max(1, duration.total_seconds()),
            "error_rate": metrics.tasks_failed / max(1, metrics.tasks_created),
            "retry_rate": metrics.tasks_retried / max(1, metrics.tasks_created),
            "efficiency_score": self._calculate_efficiency_score(metrics),
            "performance_grade": self._calculate_performance_grade(metrics),
        }

        # Phase analytics
        if metrics.phase_durations:
            analytics["phase_breakdown"] = {
                phase: duration / duration.total_seconds()
                for phase, duration in metrics.phase_durations.items()
            }

        # Tool analytics
        if metrics.tool_executions:
            total_executions = sum(metrics.tool_executions.values())
            analytics["tool_usage"] = {
                tool: count / total_executions
                for tool, count in metrics.tool_executions.items()
            }

        return analytics

    def _calculate_efficiency_score(self, metrics: WorkflowMetrics) -> float:
        """Calculate workflow efficiency score (0-100)"""
        score = 100.0

        # Deduct for failures
        error_rate = metrics.tasks_failed / max(1, metrics.tasks_created)
        score -= error_rate * 30  # Up to -30 for 100% error rate

        # Deduct for retries
        retry_rate = metrics.tasks_retried / max(1, metrics.tasks_created)
        score -= retry_rate * 20  # Up to -20 for high retry rate

        # Deduct for resource usage
        if metrics.cpu_usage:
            avg_cpu = statistics.mean(metrics.cpu_usage)
            if avg_cpu > 80:
                score -= (avg_cpu - 80) * 0.5  # -0.5 per % over 80%

        return max(0, min(100, score))

    def _calculate_performance_grade(self, metrics: WorkflowMetrics) -> str:
        """Calculate performance grade"""
        efficiency = self._calculate_efficiency_score(metrics)

        if efficiency >= 95:
            return "A+"
        elif efficiency >= 90:
            return "A"
        elif efficiency >= 85:
            return "B+"
        elif efficiency >= 80:
            return "B"
        elif efficiency >= 75:
            return "C+"
        elif efficiency >= 70:
            return "C"
        elif efficiency >= 60:
            return "D"
        else:
            return "F"

    def _update_global_analytics(self) -> None:
        """Update global analytics across all workflows"""
        all_metrics = list(self._workflow_metrics.values())

        if not all_metrics:
            return

        global_analytics = {
            "total_workflows": len(all_metrics),
            "active_workflows": sum(1 for m in all_metrics if m.end_time is None),
            "average_duration": statistics.mean(
                (m.end_time or datetime.now()) - m.start_time for m in all_metrics
            ).total_seconds(),
            "overall_success_rate": sum(m.tasks_completed for m in all_metrics)
            / max(1, sum(m.tasks_created for m in all_metrics)),
            "resource_utilization": {
                "cpu": statistics.mean(
                    statistics.mean(m.cpu_usage) if m.cpu_usage else 0
                    for m in all_metrics
                ),
                "memory": statistics.mean(
                    statistics.mean(m.memory_usage) if m.memory_usage else 0
                    for m in all_metrics
                ),
            },
        }

        self._analytics_cache["global"] = {
            "data": global_analytics,
            "timestamp": datetime.now(),
        }

    def _record_metric(self, metric: Metric) -> None:
        """Record a metric"""
        key = f"{metric.name}:{json.dumps(metric.labels, sort_keys=True)}"
        self._global_metrics[key].append(
            {
                "value": metric.value,
                "timestamp": metric.timestamp,
                "type": metric.metric_type.name,
            }
        )

    async def _generate_workflow_report(self, workflow_id: str) -> Dict[str, Any]:
        """Generate comprehensive workflow report"""
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return {}

        analytics = self._calculate_workflow_analytics(metrics)

        report = {
            "workflow_id": workflow_id,
            "summary": {
                "start_time": metrics.start_time.isoformat(),
                "end_time": metrics.end_time.isoformat() if metrics.end_time else None,
                "duration": analytics["duration_seconds"],
                "status": "completed" if metrics.end_time else "active",
                "performance_grade": analytics["performance_grade"],
                "efficiency_score": analytics["efficiency_score"],
            },
            "metrics": {
                "tasks": {
                    "total": metrics.tasks_created,
                    "completed": metrics.tasks_completed,
                    "failed": metrics.tasks_failed,
                    "retried": metrics.tasks_retried,
                    "success_rate": f"{analytics['error_rate']:.1%}",
                },
                "performance": {
                    "throughput": f"{analytics['throughput']:.2f} tasks/second",
                    "average_task_duration": (
                        f"{statistics.mean(metrics.task_durations):.2f}s"
                        if metrics.task_durations
                        else "N/A"
                    ),
                    "total_duration": f"{analytics['duration_seconds']:.2f}s",
                },
                "resources": {
                    "cpu_usage": {
                        "average": (
                            f"{statistics.mean(metrics.cpu_usage):.1f}%"
                            if metrics.cpu_usage
                            else "N/A"
                        ),
                        "peak": (
                            f"{max(metrics.cpu_usage):.1f}%"
                            if metrics.cpu_usage
                            else "N/A"
                        ),
                    },
                    "memory_usage": {
                        "average": (
                            f"{statistics.mean(metrics.memory_usage):.1f}%"
                            if metrics.memory_usage
                            else "N/A"
                        ),
                        "peak": (
                            f"{max(metrics.memory_usage):.1f}%"
                            if metrics.memory_usage
                            else "N/A"
                        ),
                    },
                },
            },
            "analytics": analytics,
            "alerts": self._get_workflow_alerts(workflow_id),
            "recommendations": self._generate_recommendations(metrics, analytics),
        }

        # Store report
        report_path = Path(f"workflow_reports/{workflow_id}_report.json")
        report_path.parent.mkdir(exist_ok=True)

        with open(report_path, "w") as f:
            json.dump(report, f, indent=2, default=str)

        logger.info(f"Generated report for workflow {workflow_id}: {report_path}")

        return report

    def _get_workflow_alerts(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Get alerts for a workflow"""
        workflow_alerts = []

        for alert_key, alert_instance in self._active_alerts.items():
            if alert_instance["workflow_id"] == workflow_id:
                workflow_alerts.append(
                    {
                        "alert_id": alert_instance["alert_id"],
                        "severity": alert_instance["severity"].name,
                        "triggered_at": alert_instance["triggered_at"].isoformat(),
                        "message": alert_instance["message"],
                    }
                )

        return workflow_alerts

    def _generate_recommendations(
        self, metrics: WorkflowMetrics, analytics: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on metrics and analytics"""
        recommendations = []

        # Performance recommendations
        if analytics["error_rate"] > 0.1:
            recommendations.append(
                "High error rate detected - investigate failing tasks and implement better error handling"
            )

        if analytics["retry_rate"] > 0.2:
            recommendations.append(
                "High retry rate - consider adjusting retry policies or fixing root causes"
            )

        # Resource recommendations
        if metrics.cpu_usage and statistics.mean(metrics.cpu_usage) > 80:
            recommendations.append(
                "High CPU usage - consider optimizing CPU-intensive operations or scaling resources"
            )

        if metrics.memory_usage and statistics.mean(metrics.memory_usage) > 80:
            recommendations.append(
                "High memory usage - optimize memory consumption or increase available memory"
            )

        # Efficiency recommendations
        if analytics["efficiency_score"] < 80:
            recommendations.append(
                "Low efficiency score - review workflow design for optimization opportunities"
            )

        # Tool usage recommendations
        if metrics.tool_failures:
            failing_tools = sorted(
                metrics.tool_failures.items(), key=lambda x: x[1], reverse=True
            )[:3]
            for tool, failures in failing_tools:
                if failures > 5:
                    recommendations.append(
                        f"Tool '{tool}' has high failure rate - investigate and fix issues"
                    )

        return recommendations

    async def handle_workflow_event(self, event: WorkflowEvent) -> None:
        """Handle workflow events for monitoring"""
        workflow_id = event.workflow_id

        if not workflow_id:
            return

        # Start monitoring if needed
        if event.event_type == WorkflowEventType.WORKFLOW_STARTED:
            await self.start_monitoring(workflow_id)

        # Update metrics based on event
        metrics = self._workflow_metrics.get(workflow_id)
        if not metrics:
            return

        # Task events
        if event.event_type == WorkflowEventType.TASK_CREATED:
            metrics.tasks_created += 1
        elif event.event_type == WorkflowEventType.TASK_COMPLETED:
            metrics.tasks_completed += 1
            if "duration" in event.payload:
                metrics.task_durations.append(event.payload["duration"])
        elif event.event_type == WorkflowEventType.TASK_FAILED:
            metrics.tasks_failed += 1
            metrics.errors.append(
                {
                    "timestamp": event.timestamp,
                    "task_id": event.task_id,
                    "error": event.payload.get("error"),
                }
            )
        elif event.event_type == WorkflowEventType.TASK_RETRYING:
            metrics.tasks_retried += 1

        # Phase events
        elif event.event_type == WorkflowEventType.PHASE_COMPLETED:
            phase = event.payload.get("phase")
            duration = event.payload.get("duration")
            if phase and duration:
                metrics.phase_durations[phase] = duration

        # Tool events
        elif event.event_type == WorkflowEventType.TOOL_EXECUTION_COMPLETED:
            tool_id = event.tool_id
            if tool_id:
                metrics.tool_executions[tool_id] += 1
        elif event.event_type == WorkflowEventType.TOOL_EXECUTION_FAILED:
            tool_id = event.tool_id
            if tool_id:
                metrics.tool_failures[tool_id] += 1

        # Agent events
        elif event.event_type == WorkflowEventType.AGENT_ASSIGNED:
            agent_id = event.agent_id
            if agent_id:
                metrics.agent_assignments[agent_id] += 1
        elif event.event_type == WorkflowEventType.AGENT_TASK_COMPLETED:
            agent_id = event.agent_id
            duration = event.payload.get("duration")
            if agent_id and duration:
                metrics.agent_performance[agent_id].append(duration)

        # Workflow completion
        elif event.event_type == WorkflowEventType.WORKFLOW_COMPLETED:
            await self.stop_monitoring(workflow_id)
        elif event.event_type == WorkflowEventType.WORKFLOW_FAILED:
            await self.stop_monitoring(workflow_id)
        elif event.event_type == WorkflowEventType.WORKFLOW_CANCELLED:
            await self.stop_monitoring(workflow_id)

    def get_workflow_analytics(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get analytics for a specific workflow"""
        cache_key = f"workflow_{workflow_id}"
        cached = self._analytics_cache.get(cache_key)

        if cached:
            # Check cache TTL
            if (
                datetime.now() - cached["timestamp"]
            ).total_seconds() < self._analytics_cache_ttl:
                return cached["data"]

        # Recalculate if not cached or expired
        metrics = self._workflow_metrics.get(workflow_id)
        if metrics:
            analytics = self._calculate_workflow_analytics(metrics)
            self._analytics_cache[cache_key] = {
                "data": analytics,
                "timestamp": datetime.now(),
            }
            return analytics

        return None

    def get_global_analytics(self) -> Dict[str, Any]:
        """Get global analytics across all workflows"""
        cached = self._analytics_cache.get("global")

        if cached:
            # Check cache TTL
            if (
                datetime.now() - cached["timestamp"]
            ).total_seconds() < self._analytics_cache_ttl:
                return cached["data"]

        # Recalculate
        self._update_global_analytics()
        return self._analytics_cache.get("global", {}).get("data", {})

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get overall monitoring system status"""
        return {
            "status": "operational",
            "statistics": self._stats,
            "active_workflows": list(self._workflow_metrics.keys()),
            "active_alerts": len(self._active_alerts),
            "alert_summary": self._get_alert_summary(),
            "system_health": self._calculate_system_health(),
        }

    def _get_alert_summary(self) -> Dict[str, int]:
        """Get summary of active alerts by severity"""
        summary = {severity.name: 0 for severity in AlertSeverity}

        for alert_instance in self._active_alerts.values():
            severity = alert_instance["severity"].name
            summary[severity] += 1

        return summary

    def _calculate_system_health(self) -> str:
        """Calculate overall system health"""
        # Based on active alerts
        critical_alerts = sum(
            1
            for a in self._active_alerts.values()
            if a["severity"] == AlertSeverity.CRITICAL
        )
        error_alerts = sum(
            1
            for a in self._active_alerts.values()
            if a["severity"] == AlertSeverity.ERROR
        )

        if critical_alerts > 0:
            return "critical"
        elif error_alerts > 2:
            return "degraded"
        elif error_alerts > 0:
            return "warning"
        else:
            return "healthy"

    async def resolve_alert(self, workflow_id: str, alert_id: str) -> bool:
        """Manually resolve an alert"""
        alert_key = f"{workflow_id}:{alert_id}"

        if alert_key in self._active_alerts:
            del self._active_alerts[alert_key]
            self._stats["alerts_resolved"] += 1
            logger.info(f"Alert resolved: {alert_id} for workflow {workflow_id}")
            return True

        return False

    def configure_alert(self, alert: Alert) -> None:
        """Add or update an alert configuration"""
        self._alerts[alert.alert_id] = alert
        logger.info(f"Configured alert: {alert.name}")

    def disable_alert(self, alert_id: str) -> bool:
        """Disable an alert"""
        if alert_id in self._alerts:
            self._alerts[alert_id].active = False
            return True
        return False

    def enable_alert(self, alert_id: str) -> bool:
        """Enable an alert"""
        if alert_id in self._alerts:
            self._alerts[alert_id].active = True
            return True
        return False


async def demonstrate_monitoring_analytics():
    """Demonstrate monitoring and analytics system"""
    logger.info("📊 Starting Workflow Monitoring & Analytics Demo")

    # Create monitoring system
    monitor = WorkflowMonitoringAnalytics()

    # Simulate workflow execution
    workflow_id = "demo_workflow_123"

    try:
        # Start monitoring
        await monitor.start_monitoring(workflow_id)
        logger.info(f"Started monitoring workflow: {workflow_id}")

        # Simulate workflow events
        events = [
            WorkflowEvent(
                event_type=WorkflowEventType.WORKFLOW_STARTED,
                workflow_id=workflow_id,
                payload={},
            ),
            WorkflowEvent(
                event_type=WorkflowEventType.TASK_CREATED,
                workflow_id=workflow_id,
                payload={},
            ),
            WorkflowEvent(
                event_type=WorkflowEventType.TASK_COMPLETED,
                workflow_id=workflow_id,
                payload={"duration": 5.2},
            ),
            WorkflowEvent(
                event_type=WorkflowEventType.TASK_FAILED,
                workflow_id=workflow_id,
                payload={"error": "Simulated error"},
            ),
            WorkflowEvent(
                event_type=WorkflowEventType.TOOL_EXECUTION_COMPLETED,
                workflow_id=workflow_id,
                tool_id="DataTransformer",
                payload={},
            ),
        ]

        # Process events
        for event in events:
            await monitor.handle_workflow_event(event)
            await asyncio.sleep(0.5)

        # Wait for metrics collection
        await asyncio.sleep(6)

        # Get analytics
        analytics = monitor.get_workflow_analytics(workflow_id)
        if analytics:
            logger.info(f"Workflow Analytics:")
            logger.info(f"  Performance Grade: {analytics['performance_grade']}")
            logger.info(f"  Efficiency Score: {analytics['efficiency_score']:.1f}")
            logger.info(f"  Error Rate: {analytics['error_rate']:.1%}")

        # Get monitoring status
        status = monitor.get_monitoring_status()
        logger.info(f"\nMonitoring Status:")
        logger.info(f"  Active Workflows: {len(status['active_workflows'])}")
        logger.info(f"  Active Alerts: {status['active_alerts']}")
        logger.info(f"  System Health: {status['system_health']}")

        # Stop monitoring
        await monitor.stop_monitoring(workflow_id)
        logger.info(f"Stopped monitoring workflow: {workflow_id}")

        # Check if report was generated
        report_path = Path(f"workflow_reports/{workflow_id}_report.json")
        if report_path.exists():
            logger.info(f"✅ Report generated: {report_path}")

    except Exception as e:
        logger.error(f"Demo error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(demonstrate_monitoring_analytics())
