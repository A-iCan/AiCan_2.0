"""
Monitoring and Logging System for [A]iCan Notion Automations
Implements real-time monitoring, alerting, and performance tracking
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import asyncio
import logging
import json
from collections import defaultdict, deque
import statistics

from database_schema import AutomationLog


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Monitoring Interfaces
class IMonitor(ABC):
    """Interface for monitoring components"""
    
    @abstractmethod
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect current metrics"""
        pass
    
    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Check component health"""
        pass


class IAlert(ABC):
    """Interface for alerting systems"""
    
    @abstractmethod
    async def send_alert(self, severity: str, message: str, 
                        data: Dict[str, Any]) -> bool:
        """Send an alert"""
        pass


class IMetricStore(ABC):
    """Interface for metric storage"""
    
    @abstractmethod
    async def store_metric(self, metric_name: str, value: Any, 
                          timestamp: datetime) -> bool:
        """Store a metric value"""
        pass
    
    @abstractmethod
    async def get_metrics(self, metric_name: str, 
                         start_time: datetime, 
                         end_time: datetime) -> List[Dict[str, Any]]:
        """Retrieve metrics for a time range"""
        pass


# Monitoring Components
class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class MetricPoint:
    """Single metric data point"""
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class HealthStatus:
    """Health status of a component"""
    component: str
    healthy: bool
    message: str
    metrics: Dict[str, Any]
    timestamp: datetime


class PerformanceMonitor(IMonitor):
    """Monitor automation performance metrics"""
    
    def __init__(self, window_size: int = 100):
        self.execution_times: deque = deque(maxlen=window_size)
        self.success_count = 0
        self.failure_count = 0
        self.last_reset = datetime.now()
    
    def record_execution(self, duration_ms: float, success: bool):
        """Record an automation execution"""
        self.execution_times.append(duration_ms)
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1
    
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect performance metrics"""
        total_executions = self.success_count + self.failure_count
        
        if total_executions == 0:
            success_rate = 0.0
        else:
            success_rate = (self.success_count / total_executions) * 100
        
        if self.execution_times:
            avg_duration = statistics.mean(self.execution_times)
            # Need at least 2 data points for quantiles
            if len(self.execution_times) >= 2:
                p95_duration = statistics.quantiles(self.execution_times, n=20)[18]  # 95th percentile
            else:
                p95_duration = self.execution_times[0] if self.execution_times else 0.0
            max_duration = max(self.execution_times)
            min_duration = min(self.execution_times)
        else:
            avg_duration = p95_duration = max_duration = min_duration = 0.0
        
        uptime_seconds = (datetime.now() - self.last_reset).total_seconds()
        
        return {
            "total_executions": total_executions,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": round(success_rate, 2),
            "avg_duration_ms": round(avg_duration, 2),
            "p95_duration_ms": round(p95_duration, 2),
            "max_duration_ms": round(max_duration, 2),
            "min_duration_ms": round(min_duration, 2),
            "uptime_seconds": round(uptime_seconds, 2)
        }
    
    async def check_health(self) -> Dict[str, Any]:
        """Check performance health"""
        metrics = await self.collect_metrics()
        
        # Handle case where no executions have occurred yet
        total_executions = metrics["total_executions"]
        
        if total_executions == 0:
            # System is healthy if no executions yet (fresh start)
            is_healthy = True
            message = "No executions yet - monitoring initialized"
        else:
            # Define health thresholds for active systems
            is_healthy = (
                metrics["success_rate"] >= 95.0 and
                metrics["avg_duration_ms"] < 5000 and
                metrics["p95_duration_ms"] < 10000
            )
            
            if is_healthy:
                message = "Performance within acceptable thresholds"
            else:
                issues = []
                if metrics["success_rate"] < 95.0:
                    issues.append(f"Low success rate: {metrics['success_rate']}%")
                if metrics["avg_duration_ms"] >= 5000:
                    issues.append(f"High average duration: {metrics['avg_duration_ms']}ms")
                if metrics["p95_duration_ms"] >= 10000:
                    issues.append(f"High P95 duration: {metrics['p95_duration_ms']}ms")
                message = "; ".join(issues)
        
        return HealthStatus(
            component="PerformanceMonitor",
            healthy=is_healthy,
            message=message,
            metrics=metrics,
            timestamp=datetime.now()
        ).__dict__


class ResourceMonitor(IMonitor):
    """Monitor system resource usage"""
    
    def __init__(self):
        self.memory_usage: deque = deque(maxlen=60)  # Last 60 samples
        self.cpu_usage: deque = deque(maxlen=60)
        self.api_calls: defaultdict = defaultdict(int)
        self.last_reset = datetime.now()
    
    def record_resource_usage(self, memory_mb: float, cpu_percent: float):
        """Record resource usage"""
        self.memory_usage.append(memory_mb)
        self.cpu_usage.append(cpu_percent)
    
    def record_api_call(self, api_name: str):
        """Record an API call"""
        self.api_calls[api_name] += 1
    
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect resource metrics"""
        import psutil
        
        # Get current system metrics
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        cpu_percent = process.cpu_percent(interval=0.1)
        
        self.record_resource_usage(memory_mb, cpu_percent)
        
        return {
            "current_memory_mb": round(memory_mb, 2),
            "avg_memory_mb": round(statistics.mean(self.memory_usage), 2) if self.memory_usage else 0,
            "max_memory_mb": round(max(self.memory_usage), 2) if self.memory_usage else 0,
            "current_cpu_percent": round(cpu_percent, 2),
            "avg_cpu_percent": round(statistics.mean(self.cpu_usage), 2) if self.cpu_usage else 0,
            "max_cpu_percent": round(max(self.cpu_usage), 2) if self.cpu_usage else 0,
            "api_calls": dict(self.api_calls),
            "total_api_calls": sum(self.api_calls.values())
        }
    
    async def check_health(self) -> Dict[str, Any]:
        """Check resource health"""
        metrics = await self.collect_metrics()
        
        # Define health thresholds
        is_healthy = (
            metrics["avg_memory_mb"] < 500 and
            metrics["avg_cpu_percent"] < 80 and
            metrics["total_api_calls"] < 10000  # Per period
        )
        
        if is_healthy:
            message = "Resource usage within limits"
        else:
            issues = []
            if metrics["avg_memory_mb"] >= 500:
                issues.append(f"High memory usage: {metrics['avg_memory_mb']}MB")
            if metrics["avg_cpu_percent"] >= 80:
                issues.append(f"High CPU usage: {metrics['avg_cpu_percent']}%")
            if metrics["total_api_calls"] >= 10000:
                issues.append(f"High API call volume: {metrics['total_api_calls']}")
            message = "; ".join(issues)
        
        return HealthStatus(
            component="ResourceMonitor",
            healthy=is_healthy,
            message=message,
            metrics=metrics,
            timestamp=datetime.now()
        ).__dict__


class AutomationMonitor(IMonitor):
    """Monitor individual automation health"""
    
    def __init__(self):
        self.automation_stats: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "executions": 0,
                "successes": 0,
                "failures": 0,
                "total_duration_ms": 0,
                "last_execution": None,
                "error_messages": []
            }
        )
    
    def record_automation(self, name: str, success: bool, 
                         duration_ms: float, error: Optional[str] = None):
        """Record automation execution"""
        stats = self.automation_stats[name]
        stats["executions"] += 1
        
        if success:
            stats["successes"] += 1
        else:
            stats["failures"] += 1
            if error:
                stats["error_messages"].append({
                    "error": error,
                    "timestamp": datetime.now().isoformat()
                })
                # Keep only last 10 errors
                stats["error_messages"] = stats["error_messages"][-10:]
        
        stats["total_duration_ms"] += duration_ms
        stats["last_execution"] = datetime.now().isoformat()
    
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect automation metrics"""
        metrics = {}
        
        for name, stats in self.automation_stats.items():
            if stats["executions"] > 0:
                success_rate = (stats["successes"] / stats["executions"]) * 100
                avg_duration = stats["total_duration_ms"] / stats["executions"]
            else:
                success_rate = 0.0
                avg_duration = 0.0
            
            metrics[name] = {
                "executions": stats["executions"],
                "success_rate": round(success_rate, 2),
                "avg_duration_ms": round(avg_duration, 2),
                "last_execution": stats["last_execution"],
                "recent_errors": len(stats["error_messages"])
            }
        
        return metrics
    
    async def check_health(self) -> Dict[str, Any]:
        """Check automation health"""
        metrics = await self.collect_metrics()
        unhealthy_automations = []
        
        for name, stats in metrics.items():
            # Check for unhealthy automations
            if stats["success_rate"] < 90.0:
                unhealthy_automations.append(f"{name} (success rate: {stats['success_rate']}%)")
            elif stats["recent_errors"] >= 5:
                unhealthy_automations.append(f"{name} ({stats['recent_errors']} recent errors)")
        
        is_healthy = len(unhealthy_automations) == 0
        
        if is_healthy:
            message = f"All {len(metrics)} automations healthy"
        else:
            message = f"Unhealthy automations: {', '.join(unhealthy_automations)}"
        
        return HealthStatus(
            component="AutomationMonitor",
            healthy=is_healthy,
            message=message,
            metrics={"automations": metrics, "unhealthy_count": len(unhealthy_automations)},
            timestamp=datetime.now()
        ).__dict__


# Alert System
class AlertManager:
    """Manages system alerts"""
    
    def __init__(self, slack_client: Any = None, email_client: Any = None):
        self.slack_client = slack_client
        self.email_client = email_client
        self.alert_history: deque = deque(maxlen=100)
        self.alert_cooldowns: Dict[str, datetime] = {}
    
    async def send_alert(self, severity: AlertSeverity, title: str, 
                        message: str, data: Dict[str, Any]) -> bool:
        """Send an alert through configured channels"""
        # Check cooldown (prevent alert spam)
        alert_key = f"{severity.value}:{title}"
        if alert_key in self.alert_cooldowns:
            if datetime.now() < self.alert_cooldowns[alert_key]:
                logger.debug(f"Alert '{title}' still in cooldown")
                return False
        
        # Record alert
        alert_record = {
            "severity": severity.value,
            "title": title,
            "message": message,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        self.alert_history.append(alert_record)
        
        # Set cooldown (5 minutes for warnings, 15 for errors, 30 for critical)
        cooldown_minutes = {
            AlertSeverity.INFO: 1,
            AlertSeverity.WARNING: 5,
            AlertSeverity.ERROR: 15,
            AlertSeverity.CRITICAL: 30
        }
        self.alert_cooldowns[alert_key] = datetime.now() + timedelta(
            minutes=cooldown_minutes[severity]
        )
        
        # Send to configured channels
        sent = False
        
        if self.slack_client and severity in [AlertSeverity.ERROR, AlertSeverity.CRITICAL]:
            await self._send_slack_alert(severity, title, message, data)
            sent = True
        
        if self.email_client and severity == AlertSeverity.CRITICAL:
            await self._send_email_alert(severity, title, message, data)
            sent = True
        
        logger.info(f"Alert sent - Severity: {severity.value}, Title: {title}")
        return sent
    
    async def _send_slack_alert(self, severity: AlertSeverity, title: str, 
                               message: str, data: Dict[str, Any]):
        """Send Slack alert"""
        emoji_map = {
            AlertSeverity.INFO: "ℹ️",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.ERROR: "🔴",
            AlertSeverity.CRITICAL: "🚨"
        }
        
        slack_message = f"{emoji_map[severity]} *{title}*\n{message}"
        
        if data:
            slack_message += "\n\n*Details:*\n```" + json.dumps(data, indent=2)[:500] + "```"
        
        await self.slack_client.send_message(
            channel="#automation-alerts",
            text=slack_message
        )
    
    async def _send_email_alert(self, severity: AlertSeverity, title: str, 
                               message: str, data: Dict[str, Any]):
        """Send email alert"""
        html_content = f"""
        <html>
            <body>
                <h2 style="color: red;">CRITICAL ALERT: {title}</h2>
                <p>{message}</p>
                <h3>Details:</h3>
                <pre>{json.dumps(data, indent=2)}</pre>
                <p><small>Generated at {datetime.now().isoformat()}</small></p>
            </body>
        </html>
        """
        
        await self.email_client.send_email(
            to="admin@company.com",
            subject=f"[CRITICAL] Notion Automation Alert: {title}",
            html=html_content,
            text=f"{title}\n\n{message}\n\nDetails:\n{json.dumps(data, indent=2)}"
        )


# Metric Storage
class InMemoryMetricStore(IMetricStore):
    """In-memory metric storage (for demo/testing)"""
    
    def __init__(self, max_points_per_metric: int = 10000):
        self.metrics: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=max_points_per_metric)
        )
    
    async def store_metric(self, metric_name: str, value: Any, 
                          timestamp: datetime) -> bool:
        """Store a metric value"""
        self.metrics[metric_name].append({
            "value": value,
            "timestamp": timestamp.isoformat()
        })
        return True
    
    async def get_metrics(self, metric_name: str, 
                         start_time: datetime, 
                         end_time: datetime) -> List[Dict[str, Any]]:
        """Retrieve metrics for a time range"""
        if metric_name not in self.metrics:
            return []
        
        results = []
        for point in self.metrics[metric_name]:
            point_time = datetime.fromisoformat(point["timestamp"])
            if start_time <= point_time <= end_time:
                results.append(point)
        
        return results


# Main Monitoring System
class MonitoringSystem:
    """Central monitoring system for Notion automations"""
    
    def __init__(self, notion_client: Any, alert_manager: AlertManager,
                 metric_store: IMetricStore):
        self.notion_client = notion_client
        self.alert_manager = alert_manager
        self.metric_store = metric_store
        
        # Initialize monitors
        self.performance_monitor = PerformanceMonitor()
        self.resource_monitor = ResourceMonitor()
        self.automation_monitor = AutomationMonitor()
        
        self.running = False
        self.monitoring_task = None
    
    async def record_automation_execution(self, name: str, duration_ms: float, 
                                         success: bool, error: Optional[str] = None):
        """Record an automation execution"""
        # Update monitors
        self.performance_monitor.record_execution(duration_ms, success)
        self.automation_monitor.record_automation(name, success, duration_ms, error)
        self.resource_monitor.record_api_call("notion")
        
        # Store metrics
        await self.metric_store.store_metric(
            f"automation.{name}.duration",
            duration_ms,
            datetime.now()
        )
        await self.metric_store.store_metric(
            f"automation.{name}.success",
            1 if success else 0,
            datetime.now()
        )
        
        # Check for alerts
        if not success:
            await self.alert_manager.send_alert(
                AlertSeverity.WARNING,
                f"Automation Failed: {name}",
                f"Automation '{name}' failed with error: {error}",
                {"automation": name, "error": error}
            )
        
        if duration_ms > 10000:  # Alert if execution takes > 10 seconds
            await self.alert_manager.send_alert(
                AlertSeverity.WARNING,
                f"Slow Automation: {name}",
                f"Automation '{name}' took {duration_ms}ms to execute",
                {"automation": name, "duration_ms": duration_ms}
            )
    
    async def run_health_checks(self) -> Dict[str, Any]:
        """Run all health checks"""
        health_results = {
            "timestamp": datetime.now().isoformat(),
            "overall_health": True,
            "components": {}
        }
        
        # Check each monitor
        for monitor_name, monitor in [
            ("performance", self.performance_monitor),
            ("resources", self.resource_monitor),
            ("automations", self.automation_monitor)
        ]:
            health = await monitor.check_health()
            health_results["components"][monitor_name] = health
            
            if not health["healthy"]:
                health_results["overall_health"] = False
                
                # Send alert for unhealthy component
                await self.alert_manager.send_alert(
                    AlertSeverity.ERROR,
                    f"Unhealthy Component: {monitor_name}",
                    health["message"],
                    health["metrics"]
                )
        
        return health_results
    
    async def get_dashboard_metrics(self) -> Dict[str, Any]:
        """Get metrics for dashboard display"""
        performance_metrics = await self.performance_monitor.collect_metrics()
        resource_metrics = await self.resource_monitor.collect_metrics()
        automation_metrics = await self.automation_monitor.collect_metrics()
        
        # Get recent alerts
        recent_alerts = list(self.alert_manager.alert_history)[-10:]
        
        return {
            "timestamp": datetime.now().isoformat(),
            "performance": performance_metrics,
            "resources": resource_metrics,
            "automations": automation_metrics,
            "recent_alerts": recent_alerts
        }
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Collect metrics every minute
                await asyncio.sleep(60)
                
                # Run health checks
                health_results = await self.run_health_checks()
                
                # Store health status
                await self.metric_store.store_metric(
                    "system.health",
                    1 if health_results["overall_health"] else 0,
                    datetime.now()
                )
                
                # Log to Notion
                await self._log_to_notion(health_results)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {str(e)}")
                await self.alert_manager.send_alert(
                    AlertSeverity.CRITICAL,
                    "Monitoring System Error",
                    f"Monitoring loop encountered an error: {str(e)}",
                    {"error": str(e)}
                )
    
    async def _log_to_notion(self, health_results: Dict[str, Any]):
        """Log monitoring data to Notion"""
        try:
            log_entry = AutomationLog(
                id=f"monitor_{datetime.now().timestamp()}",
                automation_name="System Health Check",
                trigger_type="scheduled",
                action_type="health_check",
                status="healthy" if health_results["overall_health"] else "unhealthy",
                error_message=None if health_results["overall_health"] else "System unhealthy",
                affected_entities=[],
                execution_time_ms=0,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            await self.notion_client.create_page(
                database_id="automation_logs_db",
                properties=log_entry.to_notion_properties()
            )
        except Exception as e:
            logger.error(f"Failed to log to Notion: {str(e)}")
    
    async def start(self):
        """Start the monitoring system"""
        self.running = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Monitoring system started")
    
    async def stop(self):
        """Stop the monitoring system"""
        self.running = False
        if self.monitoring_task:
            await self.monitoring_task
        logger.info("Monitoring system stopped")