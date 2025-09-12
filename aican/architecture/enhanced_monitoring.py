#!/usr/bin/env python3
"""
Enhanced Monitoring and Observability System
Inspired by Google SRE, AWS CloudWatch, and other enterprise monitoring solutions

This module implements:
- Distributed tracing
- Metrics collection and aggregation
- Log aggregation and analysis
- Alerting and notification
- Health checks and service discovery
- Performance monitoring
- Error tracking and analysis
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

import aiohttp
import redis
from pydantic import BaseModel, Field


class MetricType(Enum):
    """Metric types"""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class AlertSeverity(Enum):
    """Alert severity levels"""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class HealthStatus(Enum):
    """Health status levels"""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class Metric:
    """Metric data structure"""

    name: str
    value: float
    type: MetricType
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class TraceSpan:
    """Distributed trace span"""

    span_id: str
    trace_id: str
    parent_span_id: Optional[str]
    operation_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: Optional[float] = None
    tags: Dict[str, str] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "ok"
    error_message: Optional[str] = None


@dataclass
class Alert:
    """Alert data structure"""

    id: str
    name: str
    severity: AlertSeverity
    message: str
    source: str
    timestamp: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthCheck:
    """Health check result"""

    service_name: str
    status: HealthStatus
    timestamp: datetime
    response_time_ms: float
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MetricsCollector(ABC):
    """Abstract metrics collector"""

    @abstractmethod
    async def record_metric(self, metric: Metric):
        """Record a metric"""
        pass

    @abstractmethod
    async def get_metrics(
        self, name: str, start_time: datetime, end_time: datetime
    ) -> List[Metric]:
        """Get metrics for a specific name and time range"""
        pass


class InMemoryMetricsCollector(MetricsCollector):
    """In-memory metrics collector"""

    def __init__(self):
        self.metrics = []
        self.max_metrics = 10000  # Limit memory usage

    async def record_metric(self, metric: Metric):
        """Record a metric"""
        self.metrics.append(metric)

        # Keep only recent metrics to prevent memory issues
        if len(self.metrics) > self.max_metrics:
            self.metrics = self.metrics[-self.max_metrics :]

    async def get_metrics(
        self, name: str, start_time: datetime, end_time: datetime
    ) -> List[Metric]:
        """Get metrics for a specific name and time range"""
        return [
            m
            for m in self.metrics
            if m.name == name and start_time <= m.timestamp <= end_time
        ]


class RedisMetricsCollector(MetricsCollector):
    """Redis-based metrics collector"""

    def __init__(self, redis_client: redis.Redis, ttl_seconds: int = 86400):
        self.redis_client = redis_client
        self.ttl_seconds = ttl_seconds

    async def record_metric(self, metric: Metric):
        """Record a metric in Redis"""
        key = f"metrics:{metric.name}:{int(metric.timestamp.timestamp())}"
        data = {
            "value": metric.value,
            "type": metric.type.value,
            "timestamp": metric.timestamp.isoformat(),
            "tags": metric.tags,
            "labels": metric.labels,
        }
        await self.redis_client.setex(key, self.ttl_seconds, json.dumps(data))

    async def get_metrics(
        self, name: str, start_time: datetime, end_time: datetime
    ) -> List[Metric]:
        """Get metrics from Redis"""
        pattern = f"metrics:{name}:*"
        keys = await self.redis_client.keys(pattern)
        metrics = []

        for key in keys:
            data = await self.redis_client.get(key)
            if data:
                metric_data = json.loads(data)
                timestamp = datetime.fromisoformat(metric_data["timestamp"])

                if start_time <= timestamp <= end_time:
                    metric = Metric(
                        name=name,
                        value=metric_data["value"],
                        type=MetricType(metric_data["type"]),
                        timestamp=timestamp,
                        tags=metric_data.get("tags", {}),
                        labels=metric_data.get("labels", {}),
                    )
                    metrics.append(metric)

        return sorted(metrics, key=lambda m: m.timestamp)


class TracingCollector:
    """Distributed tracing collector"""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self.spans = []
        self.active_spans = {}

    def start_span(
        self,
        operation_name: str,
        parent_span_id: str = None,
        tags: Dict[str, str] = None,
    ) -> str:
        """Start a new trace span"""
        span_id = str(uuid4())
        trace_id = parent_span_id or str(uuid4())

        span = TraceSpan(
            span_id=span_id,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            start_time=datetime.now(),
            tags=tags or {},
        )

        self.active_spans[span_id] = span
        return span_id

    def finish_span(self, span_id: str, status: str = "ok", error_message: str = None):
        """Finish a trace span"""
        if span_id in self.active_spans:
            span = self.active_spans[span_id]
            span.end_time = datetime.now()
            span.duration_ms = (span.end_time - span.start_time).total_seconds() * 1000
            span.status = status
            span.error_message = error_message

            self.spans.append(span)
            del self.active_spans[span_id]

    def add_span_log(self, span_id: str, message: str, level: str = "info", **kwargs):
        """Add log entry to span"""
        if span_id in self.active_spans:
            log_entry = {
                "message": message,
                "level": level,
                "timestamp": datetime.now().isoformat(),
                **kwargs,
            }
            self.active_spans[span_id].logs.append(log_entry)

    def get_trace(self, trace_id: str) -> List[TraceSpan]:
        """Get all spans for a trace"""
        return [span for span in self.spans if span.trace_id == trace_id]

    def get_spans_by_operation(self, operation_name: str) -> List[TraceSpan]:
        """Get spans by operation name"""
        return [span for span in self.spans if span.operation_name == operation_name]


class HealthChecker:
    """Health check system"""

    def __init__(self):
        self.health_checks = {}
        self.health_results = {}

    def register_health_check(self, name: str, check_func, interval_seconds: int = 30):
        """Register a health check"""
        self.health_checks[name] = {
            "function": check_func,
            "interval": interval_seconds,
            "last_check": None,
        }

    async def run_health_checks(self):
        """Run all registered health checks"""
        for name, check_info in self.health_checks.items():
            try:
                start_time = time.time()
                result = await check_info["function"]()
                response_time = (time.time() - start_time) * 1000

                if result is True:
                    status = HealthStatus.HEALTHY
                    error_message = None
                elif isinstance(result, dict):
                    status = HealthStatus(result.get("status", "unknown"))
                    error_message = result.get("error")
                else:
                    status = HealthStatus.UNHEALTHY
                    error_message = str(result)

                health_check = HealthCheck(
                    service_name=name,
                    status=status,
                    timestamp=datetime.now(),
                    response_time_ms=response_time,
                    error_message=error_message,
                )

                self.health_results[name] = health_check
                check_info["last_check"] = datetime.now()

            except Exception as e:
                health_check = HealthCheck(
                    service_name=name,
                    status=HealthStatus.UNHEALTHY,
                    timestamp=datetime.now(),
                    response_time_ms=0,
                    error_message=str(e),
                )
                self.health_results[name] = health_check

    def get_health_status(
        self, service_name: str = None
    ) -> Union[HealthCheck, Dict[str, HealthCheck]]:
        """Get health status for a service or all services"""
        if service_name:
            return self.health_results.get(service_name)
        return self.health_results.copy()

    async def start_health_monitoring(self):
        """Start continuous health monitoring"""
        while True:
            await self.run_health_checks()
            await asyncio.sleep(30)  # Check every 30 seconds


class AlertManager:
    """Alert management system"""

    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.alert_rules = []
        self.active_alerts = {}
        self.notification_channels = []

    def add_alert_rule(
        self,
        name: str,
        condition_func,
        severity: AlertSeverity,
        cooldown_seconds: int = 300,
    ):
        """Add an alert rule"""
        self.alert_rules.append(
            {
                "name": name,
                "condition": condition_func,
                "severity": severity,
                "cooldown": cooldown_seconds,
                "last_triggered": None,
                "active": False,
            }
        )

    def add_notification_channel(self, channel):
        """Add notification channel"""
        self.notification_channels.append(channel)

    async def check_alerts(self):
        """Check all alert rules"""
        for rule in self.alert_rules:
            try:
                if await rule["condition"]():
                    if not rule["active"]:
                        await self._trigger_alert(rule)
                else:
                    if rule["active"]:
                        await self._resolve_alert(rule)
            except Exception as e:
                logging.error(f"Error checking alert rule {rule['name']}: {e}")

    async def _trigger_alert(self, rule: Dict):
        """Trigger an alert"""
        now = datetime.now()

        # Check cooldown
        if rule["last_triggered"]:
            time_since_last = (now - rule["last_triggered"]).total_seconds()
            if time_since_last < rule["cooldown"]:
                return

        rule["active"] = True
        rule["last_triggered"] = now

        alert = Alert(
            id=str(uuid4()),
            name=rule["name"],
            severity=rule["severity"],
            message=f"Alert triggered: {rule['name']}",
            source="alert_manager",
            timestamp=now,
        )

        self.active_alerts[rule["name"]] = alert

        # Send notifications
        for channel in self.notification_channels:
            try:
                await channel.send_alert(alert)
            except Exception as e:
                logging.error(f"Error sending alert notification: {e}")

    async def _resolve_alert(self, rule: Dict):
        """Resolve an alert"""
        rule["active"] = False

        if rule["name"] in self.active_alerts:
            alert = self.active_alerts[rule["name"]]
            alert.resolved = True
            alert.resolved_at = datetime.now()

            # Send resolution notifications
            for channel in self.notification_channels:
                try:
                    await channel.send_alert_resolution(alert)
                except Exception as e:
                    logging.error(f"Error sending alert resolution: {e}")

    async def start_alert_monitoring(self):
        """Start continuous alert monitoring"""
        while True:
            await self.check_alerts()
            await asyncio.sleep(10)  # Check every 10 seconds


class NotificationChannel(ABC):
    """Abstract notification channel"""

    @abstractmethod
    async def send_alert(self, alert: Alert):
        """Send alert notification"""
        pass

    @abstractmethod
    async def send_alert_resolution(self, alert: Alert):
        """Send alert resolution notification"""
        pass


class SlackNotificationChannel(NotificationChannel):
    """Slack notification channel"""

    def __init__(self, webhook_url: str, channel: str = "#alerts"):
        self.webhook_url = webhook_url
        self.channel = channel

    async def send_alert(self, alert: Alert):
        """Send alert to Slack"""
        message = {
            "channel": self.channel,
            "text": f"🚨 *{alert.name}* - {alert.severity.value.upper()}",
            "attachments": [
                {
                    "color": self._get_color(alert.severity),
                    "fields": [
                        {"title": "Message", "value": alert.message, "short": False},
                        {"title": "Source", "value": alert.source, "short": True},
                        {
                            "title": "Time",
                            "value": alert.timestamp.isoformat(),
                            "short": True,
                        },
                    ],
                }
            ],
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(self.webhook_url, json=message) as response:
                if response.status != 200:
                    logging.error(f"Failed to send Slack alert: {response.status}")

    async def send_alert_resolution(self, alert: Alert):
        """Send alert resolution to Slack"""
        message = {
            "channel": self.channel,
            "text": f"✅ *{alert.name}* - RESOLVED",
            "attachments": [
                {
                    "color": "good",
                    "fields": [
                        {
                            "title": "Message",
                            "value": f"Alert resolved: {alert.message}",
                            "short": False,
                        },
                        {
                            "title": "Resolved At",
                            "value": alert.resolved_at.isoformat(),
                            "short": True,
                        },
                    ],
                }
            ],
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(self.webhook_url, json=message) as response:
                if response.status != 200:
                    logging.error(f"Failed to send Slack resolution: {response.status}")

    def _get_color(self, severity: AlertSeverity) -> str:
        """Get color for alert severity"""
        colors = {
            AlertSeverity.CRITICAL: "danger",
            AlertSeverity.HIGH: "warning",
            AlertSeverity.MEDIUM: "warning",
            AlertSeverity.LOW: "good",
            AlertSeverity.INFO: "good",
        }
        return colors.get(severity, "good")


class EmailNotificationChannel(NotificationChannel):
    """Email notification channel"""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        from_email: str,
        to_emails: List[str],
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.to_emails = to_emails

    async def send_alert(self, alert: Alert):
        """Send alert via email"""
        # Implementation would send email
        logging.info(f"Email alert sent: {alert.name}")

    async def send_alert_resolution(self, alert: Alert):
        """Send alert resolution via email"""
        # Implementation would send email
        logging.info(f"Email resolution sent: {alert.name}")


class PerformanceMonitor:
    """Performance monitoring system"""

    def __init__(
        self, metrics_collector: MetricsCollector, tracing_collector: TracingCollector
    ):
        self.metrics_collector = metrics_collector
        self.tracing_collector = tracing_collector
        self.performance_metrics = {}

    async def record_performance_metric(
        self,
        operation_name: str,
        duration_ms: float,
        success: bool = True,
        tags: Dict[str, str] = None,
    ):
        """Record performance metric"""
        tags = tags or {}
        tags.update({"operation": operation_name, "success": str(success)})

        # Record histogram for duration
        metric = Metric(
            name="operation_duration_ms",
            value=duration_ms,
            type=MetricType.HISTOGRAM,
            timestamp=datetime.now(),
            tags=tags,
        )
        await self.metrics_collector.record_metric(metric)

        # Record counter for success/failure
        counter_name = "operation_success" if success else "operation_failure"
        counter_metric = Metric(
            name=counter_name,
            value=1.0,
            type=MetricType.COUNTER,
            timestamp=datetime.now(),
            tags=tags,
        )
        await self.metrics_collector.record_metric(counter_metric)

    async def get_performance_summary(
        self, operation_name: str, start_time: datetime, end_time: datetime
    ) -> Dict[str, Any]:
        """Get performance summary for an operation"""
        duration_metrics = await self.metrics_collector.get_metrics(
            "operation_duration_ms", start_time, end_time
        )

        success_metrics = await self.metrics_collector.get_metrics(
            "operation_success", start_time, end_time
        )

        failure_metrics = await self.metrics_collector.get_metrics(
            "operation_failure", start_time, end_time
        )

        # Filter by operation
        duration_metrics = [
            m for m in duration_metrics if m.tags.get("operation") == operation_name
        ]
        success_metrics = [
            m for m in success_metrics if m.tags.get("operation") == operation_name
        ]
        failure_metrics = [
            m for m in failure_metrics if m.tags.get("operation") == operation_name
        ]

        if not duration_metrics:
            return {"error": "No metrics found for operation"}

        durations = [m.value for m in duration_metrics]
        total_operations = len(success_metrics) + len(failure_metrics)
        success_rate = (
            len(success_metrics) / total_operations if total_operations > 0 else 0
        )

        return {
            "operation": operation_name,
            "total_operations": total_operations,
            "success_rate": success_rate,
            "avg_duration_ms": sum(durations) / len(durations),
            "min_duration_ms": min(durations),
            "max_duration_ms": max(durations),
            "p95_duration_ms": self._percentile(durations, 95),
            "p99_duration_ms": self._percentile(durations, 99),
        }

    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile"""
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]


class EnhancedMonitoringSystem:
    """Enhanced monitoring system that combines all monitoring components"""

    def __init__(
        self,
        metrics_collector: MetricsCollector,
        tracing_collector: TracingCollector,
        health_checker: HealthChecker,
        alert_manager: AlertManager,
        performance_monitor: PerformanceMonitor,
    ):
        self.metrics_collector = metrics_collector
        self.tracing_collector = tracing_collector
        self.health_checker = health_checker
        self.alert_manager = alert_manager
        self.performance_monitor = performance_monitor
        self.monitoring_tasks = []

    async def start_monitoring(self):
        """Start all monitoring systems"""
        # Start health monitoring
        health_task = asyncio.create_task(self.health_checker.start_health_monitoring())
        self.monitoring_tasks.append(health_task)

        # Start alert monitoring
        alert_task = asyncio.create_task(self.alert_manager.start_alert_monitoring())
        self.monitoring_tasks.append(alert_task)

        logging.info("Enhanced monitoring system started")

    async def stop_monitoring(self):
        """Stop all monitoring systems"""
        for task in self.monitoring_tasks:
            task.cancel()

        self.monitoring_tasks.clear()
        logging.info("Enhanced monitoring system stopped")

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        health_status = self.health_checker.get_health_status()
        active_alerts = len(self.alert_manager.active_alerts)

        # Calculate overall health
        if not health_status:
            overall_health = HealthStatus.UNKNOWN
        elif all(h.status == HealthStatus.HEALTHY for h in health_status.values()):
            overall_health = HealthStatus.HEALTHY
        elif any(h.status == HealthStatus.UNHEALTHY for h in health_status.values()):
            overall_health = HealthStatus.UNHEALTHY
        else:
            overall_health = HealthStatus.DEGRADED

        return {
            "overall_health": overall_health.value,
            "services": {
                name: status.status.value for name, status in health_status.items()
            },
            "active_alerts": active_alerts,
            "timestamp": datetime.now().isoformat(),
        }


# ============================================================================
# FACTORY FUNCTIONS
# ============================================================================


def create_enhanced_monitoring_system(
    redis_url: str = None,
) -> EnhancedMonitoringSystem:
    """Create enhanced monitoring system"""

    # Create metrics collector
    if redis_url:
        redis_client = redis.from_url(redis_url)
        metrics_collector = RedisMetricsCollector(redis_client)
    else:
        metrics_collector = InMemoryMetricsCollector()

    # Create other components
    tracing_collector = TracingCollector("aican-workflow-engine")
    health_checker = HealthChecker()
    alert_manager = AlertManager(metrics_collector)
    performance_monitor = PerformanceMonitor(metrics_collector, tracing_collector)

    return EnhancedMonitoringSystem(
        metrics_collector=metrics_collector,
        tracing_collector=tracing_collector,
        health_checker=health_checker,
        alert_manager=alert_manager,
        performance_monitor=performance_monitor,
    )


# ============================================================================
# USAGE EXAMPLE
# ============================================================================


async def main():
    """Example usage of enhanced monitoring system"""

    # Create monitoring system
    monitoring = create_enhanced_monitoring_system()

    # Add health checks
    async def database_health_check():
        # Simulate database health check
        await asyncio.sleep(0.1)
        return True

    async def redis_health_check():
        # Simulate Redis health check
        await asyncio.sleep(0.05)
        return True

    monitoring.health_checker.register_health_check("database", database_health_check)
    monitoring.health_checker.register_health_check("redis", redis_health_check)

    # Add alert rules
    async def high_error_rate_alert():
        # Simulate checking error rate
        return False  # No alert

    monitoring.alert_manager.add_alert_rule(
        "high_error_rate", high_error_rate_alert, AlertSeverity.HIGH
    )

    # Add notification channels
    slack_channel = SlackNotificationChannel("https://hooks.slack.com/...", "#alerts")
    monitoring.alert_manager.add_notification_channel(slack_channel)

    # Start monitoring
    await monitoring.start_monitoring()

    # Record some metrics
    await monitoring.metrics_collector.record_metric(
        Metric(
            name="requests_total",
            value=1.0,
            type=MetricType.COUNTER,
            timestamp=datetime.now(),
            tags={"method": "GET", "endpoint": "/api/workflows"},
        )
    )

    # Create a trace
    span_id = monitoring.tracing_collector.start_span("process_workflow")
    await asyncio.sleep(0.1)  # Simulate work
    monitoring.tracing_collector.finish_span(span_id)

    # Record performance metric
    await monitoring.performance_monitor.record_performance_metric(
        "process_workflow", 100.0, success=True
    )

    # Get system status
    status = monitoring.get_system_status()
    print(f"System status: {json.dumps(status, indent=2)}")

    # Keep running for a while
    await asyncio.sleep(10)

    # Stop monitoring
    await monitoring.stop_monitoring()


if __name__ == "__main__":
    asyncio.run(main())
