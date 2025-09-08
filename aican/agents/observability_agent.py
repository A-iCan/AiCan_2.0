#!/usr/bin/env python3
"""
ObservabilityAgent - Comprehensive Monitoring and Observability
Implements OpenTelemetry, Prometheus metrics, distributed tracing, and logging
"""

import asyncio
import json
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Dict, List, Optional, Protocol

import psutil

logger = logging.getLogger(__name__)


# SOLID: Interface Segregation
class IMetricsCollector(Protocol):
    """Interface for metrics collection"""

    async def collect_metrics(self) -> Dict[str, Any]:
        ...

    async def export_metrics(self, format: str) -> str:
        ...


class ITraceCollector(Protocol):
    """Interface for distributed tracing"""

    async def start_span(self, name: str) -> str:
        ...

    async def end_span(self, span_id: str) -> None:
        ...

    async def get_trace(self, trace_id: str) -> Dict[str, Any]:
        ...


class ILogAggregator(Protocol):
    """Interface for log aggregation"""

    async def collect_logs(self) -> List[Dict[str, Any]]:
        ...

    async def analyze_logs(self) -> Dict[str, Any]:
        ...


class IAlertManager(Protocol):
    """Interface for alerting"""

    async def check_thresholds(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        ...

    async def send_alert(self, alert: Dict[str, Any]) -> bool:
        ...


@dataclass
class Metric:
    """Individual metric data point"""

    name: str
    value: float
    timestamp: str
    labels: Dict[str, str] = field(default_factory=dict)
    unit: str = ""


@dataclass
class Span:
    """Distributed tracing span"""

    span_id: str
    trace_id: str
    name: str
    start_time: float
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    parent_id: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)


class SystemMetricsCollector:
    """Collects system and application metrics"""

    def __init__(self):
        self.metrics_history = deque(maxlen=1000)
        self.prometheus_registry = {}

    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics"""
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        network = psutil.net_io_counters()

        # Process metrics
        process = psutil.Process()
        process_memory = process.memory_info()

        metrics = {
            "timestamp": datetime.now(UTC).isoformat(),
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "network_bytes_sent": network.bytes_sent,
                "network_bytes_recv": network.bytes_recv,
            },
            "process": {
                "memory_rss_mb": process_memory.rss / (1024**2),
                "memory_vms_mb": process_memory.vms / (1024**2),
                "cpu_percent": process.cpu_percent(),
                "num_threads": process.num_threads(),
            },
            "application": {
                "active_agents": await self._count_active_agents(),
                "workflow_throughput": await self._calculate_throughput(),
                "error_rate": await self._calculate_error_rate(),
                "avg_response_time_ms": await self._calculate_avg_response_time(),
            },
        }

        # Store in history
        self.metrics_history.append(metrics)

        # Update Prometheus registry
        self._update_prometheus_registry(metrics)

        return metrics

    async def export_metrics(self, format: str = "prometheus") -> str:
        """Export metrics in specified format"""
        if format == "prometheus":
            return self._export_prometheus()
        elif format == "json":
            metrics = await self.collect_metrics()
            return json.dumps(metrics, indent=2)
        else:
            return f"Unsupported format: {format}"

    def _export_prometheus(self) -> str:
        """Export metrics in Prometheus format"""
        lines = []
        for metric_name, value in self.prometheus_registry.items():
            lines.append(f"# TYPE {metric_name} gauge")
            lines.append(f"{metric_name} {value}")
        return "\n".join(lines)

    def _update_prometheus_registry(self, metrics: Dict[str, Any]):
        """Update Prometheus registry with flat metrics"""
        # Flatten nested metrics
        self.prometheus_registry["cpu_percent"] = metrics["system"]["cpu_percent"]
        self.prometheus_registry["memory_percent"] = metrics["system"]["memory_percent"]
        self.prometheus_registry["disk_percent"] = metrics["system"]["disk_percent"]
        self.prometheus_registry["active_agents"] = metrics["application"][
            "active_agents"
        ]
        self.prometheus_registry["workflow_throughput"] = metrics["application"][
            "workflow_throughput"
        ]
        self.prometheus_registry["error_rate"] = metrics["application"]["error_rate"]
        self.prometheus_registry["avg_response_time_ms"] = metrics["application"][
            "avg_response_time_ms"
        ]

    async def _count_active_agents(self) -> int:
        """Count active agents"""
        # Check for Python processes with agent names
        count = 0
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                if proc.info["name"] == "python3" and proc.info["cmdline"]:
                    cmdline = " ".join(proc.info["cmdline"])
                    if "agent" in cmdline.lower():
                        count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return count

    async def _calculate_throughput(self) -> float:
        """Calculate workflow throughput"""
        # Simulated for now - would connect to actual workflow system
        return 125.5  # workflows per minute

    async def _calculate_error_rate(self) -> float:
        """Calculate error rate"""
        # Simulated - would analyze actual error logs
        return 0.002  # 0.2% error rate

    async def _calculate_avg_response_time(self) -> float:
        """Calculate average response time"""
        # Simulated - would analyze actual response times
        return 45.2  # milliseconds


class DistributedTracer:
    """Handles distributed tracing"""

    def __init__(self):
        self.spans: Dict[str, Span] = {}
        self.traces: Dict[str, List[str]] = {}  # trace_id -> span_ids

    async def start_span(self, name: str, parent_id: Optional[str] = None) -> str:
        """Start a new span"""
        import uuid

        span_id = str(uuid.uuid4())
        trace_id = str(uuid.uuid4()) if not parent_id else self._get_trace_id(parent_id)

        span = Span(
            span_id=span_id,
            trace_id=trace_id,
            name=name,
            start_time=time.time(),
            parent_id=parent_id,
        )

        self.spans[span_id] = span

        # Update trace mapping
        if trace_id not in self.traces:
            self.traces[trace_id] = []
        self.traces[trace_id].append(span_id)

        return span_id

    async def end_span(
        self, span_id: str, attributes: Optional[Dict[str, Any]] = None
    ) -> None:
        """End a span"""
        if span_id not in self.spans:
            return

        span = self.spans[span_id]
        span.end_time = time.time()
        span.duration_ms = (span.end_time - span.start_time) * 1000

        if attributes:
            span.attributes.update(attributes)

    async def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Get complete trace"""
        if trace_id not in self.traces:
            return {"error": "Trace not found"}

        span_ids = self.traces[trace_id]
        spans = [self.spans[sid] for sid in span_ids if sid in self.spans]

        # Calculate total duration
        if spans:
            start = min(s.start_time for s in spans)
            end = max(s.end_time or s.start_time for s in spans)
            total_duration_ms = (end - start) * 1000
        else:
            total_duration_ms = 0

        return {
            "trace_id": trace_id,
            "spans": [
                {
                    "span_id": s.span_id,
                    "name": s.name,
                    "duration_ms": s.duration_ms,
                    "parent_id": s.parent_id,
                    "attributes": s.attributes,
                }
                for s in spans
            ],
            "total_duration_ms": total_duration_ms,
            "span_count": len(spans),
        }

    def _get_trace_id(self, span_id: str) -> str:
        """Get trace ID for a span"""
        if span_id in self.spans:
            return self.spans[span_id].trace_id
        return str(uuid.uuid4())


class LogAggregator:
    """Aggregates and analyzes logs"""

    def __init__(self):
        self.log_buffer = deque(maxlen=10000)
        self.error_patterns = {
            "connection_error": r"connection.*error|failed.*connect",
            "timeout": r"timeout|timed out",
            "memory_error": r"memory.*error|out of memory",
            "permission_denied": r"permission.*denied|access.*denied",
        }

    async def collect_logs(self) -> List[Dict[str, Any]]:
        """Collect recent logs"""
        # In production, would tail actual log files
        # Simulated logs for demonstration
        logs = [
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": "INFO",
                "message": "Workflow completed successfully",
                "source": "workflow_manager",
            },
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": "WARNING",
                "message": "High memory usage detected",
                "source": "resource_monitor",
            },
        ]

        # Add to buffer
        self.log_buffer.extend(logs)

        return logs

    async def analyze_logs(self) -> Dict[str, Any]:
        """Analyze log patterns"""
        log_levels = {"ERROR": 0, "WARNING": 0, "INFO": 0, "DEBUG": 0}
        error_types = {pattern: 0 for pattern in self.error_patterns}

        for log in self.log_buffer:
            level = log.get("level", "INFO")
            log_levels[level] = log_levels.get(level, 0) + 1

            # Check for error patterns
            if level in ["ERROR", "WARNING"]:
                message = log.get("message", "").lower()
                for pattern_name, pattern in self.error_patterns.items():
                    import re

                    if re.search(pattern, message):
                        error_types[pattern_name] += 1

        total_logs = len(self.log_buffer)

        return {
            "total_logs": total_logs,
            "log_levels": log_levels,
            "error_types": error_types,
            "error_rate": (
                (log_levels["ERROR"] / total_logs * 100) if total_logs > 0 else 0
            ),
            "warning_rate": (
                (log_levels["WARNING"] / total_logs * 100) if total_logs > 0 else 0
            ),
        }


class AlertManager:
    """Manages alerts and notifications"""

    def __init__(self):
        self.alert_thresholds = {
            "cpu_percent": 90.0,
            "memory_percent": 85.0,
            "disk_percent": 90.0,
            "error_rate": 1.0,  # 1%
            "avg_response_time_ms": 1000.0,
        }
        self.active_alerts = []

    async def check_thresholds(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check metrics against thresholds"""
        alerts = []

        # Check system metrics
        system_metrics = metrics.get("system", {})
        if system_metrics.get("cpu_percent", 0) > self.alert_thresholds["cpu_percent"]:
            alerts.append(
                {
                    "severity": "warning",
                    "metric": "cpu_percent",
                    "value": system_metrics["cpu_percent"],
                    "threshold": self.alert_thresholds["cpu_percent"],
                    "message": f"High CPU usage: {system_metrics['cpu_percent']:.1f}%",
                }
            )

        if (
            system_metrics.get("memory_percent", 0)
            > self.alert_thresholds["memory_percent"]
        ):
            alerts.append(
                {
                    "severity": "critical",
                    "metric": "memory_percent",
                    "value": system_metrics["memory_percent"],
                    "threshold": self.alert_thresholds["memory_percent"],
                    "message": f"High memory usage: {system_metrics['memory_percent']:.1f}%",
                }
            )

        # Check application metrics
        app_metrics = metrics.get("application", {})
        if app_metrics.get("error_rate", 0) > self.alert_thresholds["error_rate"]:
            alerts.append(
                {
                    "severity": "critical",
                    "metric": "error_rate",
                    "value": app_metrics["error_rate"],
                    "threshold": self.alert_thresholds["error_rate"],
                    "message": f"High error rate: {app_metrics['error_rate']:.2%}",
                }
            )

        self.active_alerts = alerts
        return alerts

    async def send_alert(self, alert: Dict[str, Any]) -> bool:
        """Send alert notification"""
        # In production, would send to PagerDuty, Slack, etc.
        logger.warning(f"ALERT: {alert['message']}")
        return True


class ObservabilityAgent:
    """Main observability agent coordinating all monitoring"""

    def __init__(self):
        # Dependency injection
        self.metrics_collector: IMetricsCollector = SystemMetricsCollector()
        self.tracer: ITraceCollector = DistributedTracer()
        self.log_aggregator: ILogAggregator = LogAggregator()
        self.alert_manager: IAlertManager = AlertManager()

        self.monitoring_interval = 30  # seconds
        self.status = "initialized"

    async def start_monitoring(self) -> Dict[str, Any]:
        """Start comprehensive monitoring"""
        self.status = "active"

        # Collect initial metrics
        metrics = await self.metrics_collector.collect_metrics()

        # Start a trace
        trace_id = await self.tracer.start_span("monitoring_cycle")

        # Collect logs
        logs = await self.log_aggregator.collect_logs()
        log_analysis = await self.log_aggregator.analyze_logs()

        # Check for alerts
        alerts = await self.alert_manager.check_thresholds(metrics)

        # End trace
        await self.tracer.end_span(trace_id, {"metrics_collected": True})

        return {
            "status": "monitoring_active",
            "metrics": metrics,
            "log_analysis": log_analysis,
            "active_alerts": alerts,
            "trace_id": trace_id,
        }

    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for monitoring dashboard"""
        metrics = await self.metrics_collector.collect_metrics()
        log_analysis = await self.log_aggregator.analyze_logs()

        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "system_health": self._calculate_health_score(metrics),
            "metrics": metrics,
            "log_analysis": log_analysis,
            "active_alerts": self.alert_manager.active_alerts,
            "status": self.status,
        }

    async def export_metrics(self, format: str = "prometheus") -> str:
        """Export metrics in specified format"""
        return await self.metrics_collector.export_metrics(format)

    def _calculate_health_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall system health score"""
        score = 100.0

        # Deduct points for high resource usage
        system = metrics.get("system", {})
        if system.get("cpu_percent", 0) > 80:
            score -= 10
        if system.get("memory_percent", 0) > 80:
            score -= 15
        if system.get("disk_percent", 0) > 85:
            score -= 10

        # Deduct for application issues
        app = metrics.get("application", {})
        if app.get("error_rate", 0) > 0.01:  # >1% errors
            score -= 20
        if app.get("active_agents", 1) == 0:
            score -= 30

        return max(score, 0.0)

    async def continuous_monitoring_loop(self):
        """Run continuous monitoring"""
        while True:
            try:
                # Run monitoring cycle
                result = await self.start_monitoring()

                # Send alerts if needed
                for alert in result.get("active_alerts", []):
                    await self.alert_manager.send_alert(alert)

                # Wait for next cycle
                await asyncio.sleep(self.monitoring_interval)

            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(10)  # Retry after 10 seconds


# Factory method
def create_observability_agent() -> ObservabilityAgent:
    """Factory method to create observability agent"""
    return ObservabilityAgent()


async def main():
    """Main execution for testing"""
    agent = create_observability_agent()

    print("📊 Starting Observability Agent")
    print("=" * 60)

    # Start monitoring
    print("\n🔍 Starting Monitoring...")
    result = await agent.start_monitoring()

    print(f"✅ Monitoring Active")
    print(f"📈 System CPU: {result['metrics']['system']['cpu_percent']:.1f}%")
    print(f"💾 Memory Usage: {result['metrics']['system']['memory_percent']:.1f}%")
    print(f"🤖 Active Agents: {result['metrics']['application']['active_agents']}")

    # Get dashboard data
    print("\n📊 Dashboard Data:")
    dashboard = await agent.get_dashboard_data()
    print(f"🏥 System Health Score: {dashboard['system_health']:.0f}/100")

    # Export metrics
    print("\n📤 Prometheus Metrics:")
    prometheus_metrics = await agent.export_metrics("prometheus")
    print(
        prometheus_metrics[:500] + "..."
        if len(prometheus_metrics) > 500
        else prometheus_metrics
    )

    # Check for alerts
    if result.get("active_alerts"):
        print("\n⚠️ Active Alerts:")
        for alert in result["active_alerts"]:
            print(f"  - [{alert['severity'].upper()}] {alert['message']}")
    else:
        print("\n✅ No active alerts")


if __name__ == "__main__":
    asyncio.run(main())
