#!/usr/bin/env python3
"""
Advanced OpenAI Integration Health Monitor
Provides comprehensive monitoring, alerting, and performance analytics
"""

import asyncio
import json
import logging
import os
import sys
import time
import traceback
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


# Load environment variables
def load_env():
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file, "r") as f:
            for line in f:
                if line.strip() and not line.startswith("#") and "=" in line:
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value


load_env()

from enhanced_openai_integration_agent import EnhancedOpenAIIntegrationAgent


@dataclass
class HealthMetrics:
    """Health metrics for monitoring"""

    timestamp: datetime
    api_response_time: float
    cache_hit_rate: float
    memory_usage: float
    cpu_usage: float
    active_requests: int
    error_rate: float
    total_requests: int
    cache_size: int
    disk_usage: float


@dataclass
class Alert:
    """Alert definition"""

    type: str
    severity: str  # critical, warning, info
    message: str
    timestamp: datetime
    resolved: bool = False


class AdvancedHealthMonitor:
    """Advanced health monitoring system for OpenAI integration"""

    def __init__(self, agent: EnhancedOpenAIIntegrationAgent):
        self.agent = agent
        self.logger = logging.getLogger(__name__)
        self.monitoring_dir = Path(__file__).parent / "monitoring"
        self.monitoring_dir.mkdir(exist_ok=True)

        # Monitoring configuration
        self.check_interval = 30  # seconds
        self.retention_days = 7
        self.alert_thresholds = {
            "response_time": 10.0,  # seconds
            "error_rate": 5.0,  # percentage
            "memory_usage": 80.0,  # percentage
            "cpu_usage": 90.0,  # percentage
            "cache_hit_rate": 30.0,  # minimum percentage
        }

        # Monitoring state
        self.metrics_history: List[HealthMetrics] = []
        self.active_alerts: List[Alert] = []
        self.is_monitoring = False

    async def start_monitoring(self):
        """Start continuous health monitoring"""
        self.is_monitoring = True
        self.logger.info("Starting advanced health monitoring")

        try:
            while self.is_monitoring:
                await self.collect_metrics()
                await self.check_alerts()
                await self.cleanup_old_data()
                await asyncio.sleep(self.check_interval)

        except Exception as e:
            self.logger.error(f"Monitoring error: {e}")
            await self.create_alert("critical", f"Monitoring system error: {e}")

    def stop_monitoring(self):
        """Stop health monitoring"""
        self.is_monitoring = False
        self.logger.info("Health monitoring stopped")

    async def collect_metrics(self) -> HealthMetrics:
        """Collect comprehensive health metrics"""
        try:
            # System metrics
            process = psutil.Process()
            memory_info = process.memory_info()
            cpu_percent = process.cpu_percent()

            # Disk usage
            disk_usage = psutil.disk_usage(self.monitoring_dir).percent

            # Test API response time
            start_time = time.time()
            try:
                await self.agent.generate_code("print('health check')", "python", use_cache=False)
                api_response_time = time.time() - start_time
            except Exception as e:
                api_response_time = -1  # Error indicator

            # Agent statistics
            stats = self.agent.get_performance_stats()

            # Calculate error rate
            total_requests = stats.get("requests_made", 0) + stats.get("errors", 0)
            error_rate = (
                (stats.get("errors", 0) / total_requests * 100) if total_requests > 0 else 0
            )

            # Calculate cache hit rate
            cache_hits = stats.get("cache_hits", 0)
            cache_misses = stats.get("cache_misses", 0)
            cache_hit_rate = (
                (cache_hits / (cache_hits + cache_misses) * 100)
                if (cache_hits + cache_misses) > 0
                else 0
            )

            metrics = HealthMetrics(
                timestamp=datetime.now(),
                api_response_time=api_response_time,
                cache_hit_rate=cache_hit_rate,
                memory_usage=(memory_info.rss / 1024 / 1024),  # MB
                cpu_usage=cpu_percent,
                active_requests=0,  # Would need request tracking
                error_rate=error_rate,
                total_requests=total_requests,
                cache_size=stats.get("cache_size", 0),
                disk_usage=disk_usage,
            )

            self.metrics_history.append(metrics)
            await self.save_metrics(metrics)

            return metrics

        except Exception as e:
            self.logger.error(f"Failed to collect metrics: {e}")
            # Return minimal metrics
            return HealthMetrics(
                timestamp=datetime.now(),
                api_response_time=-1,
                cache_hit_rate=0,
                memory_usage=0,
                cpu_usage=0,
                active_requests=0,
                error_rate=100,
                total_requests=0,
                cache_size=0,
                disk_usage=0,
            )

    async def check_alerts(self):
        """Check for alert conditions"""
        if not self.metrics_history:
            return

        latest_metrics = self.metrics_history[-1]

        # Check response time
        if latest_metrics.api_response_time > self.alert_thresholds["response_time"]:
            await self.create_alert(
                "warning", f"High API response time: {latest_metrics.api_response_time:.2f}s"
            )

        # Check error rate
        if latest_metrics.error_rate > self.alert_thresholds["error_rate"]:
            await self.create_alert(
                "critical", f"High error rate: {latest_metrics.error_rate:.1f}%"
            )

        # Check memory usage
        if latest_metrics.memory_usage > self.alert_thresholds["memory_usage"]:
            await self.create_alert(
                "warning", f"High memory usage: {latest_metrics.memory_usage:.1f} MB"
            )

        # Check CPU usage
        if latest_metrics.cpu_usage > self.alert_thresholds["cpu_usage"]:
            await self.create_alert("warning", f"High CPU usage: {latest_metrics.cpu_usage:.1f}%")

        # Check cache hit rate
        if (
            latest_metrics.cache_hit_rate < self.alert_thresholds["cache_hit_rate"]
            and latest_metrics.total_requests > 10
        ):
            await self.create_alert(
                "info", f"Low cache hit rate: {latest_metrics.cache_hit_rate:.1f}%"
            )

        # Check for API errors
        if latest_metrics.api_response_time == -1:
            await self.create_alert("critical", "OpenAI API connection failed")

    async def create_alert(self, severity: str, message: str):
        """Create new alert"""
        # Check if similar alert already exists
        for alert in self.active_alerts:
            if alert.message == message and not alert.resolved:
                return  # Don't create duplicate

        alert = Alert(type="system", severity=severity, message=message, timestamp=datetime.now())

        self.active_alerts.append(alert)
        self.logger.warning(f"ALERT [{severity.upper()}]: {message}")

        await self.save_alert(alert)

    async def save_metrics(self, metrics: HealthMetrics):
        """Save metrics to file"""
        try:
            date_str = metrics.timestamp.strftime("%Y-%m-%d")
            metrics_file = self.monitoring_dir / f"metrics_{date_str}.json"

            # Load existing metrics or create new list
            existing_metrics = []
            if metrics_file.exists():
                with open(metrics_file, "r") as f:
                    existing_metrics = json.load(f)

            # Add new metric (convert datetime to string)
            metric_data = asdict(metrics)
            metric_data["timestamp"] = metrics.timestamp.isoformat()
            existing_metrics.append(metric_data)

            # Save back to file
            with open(metrics_file, "w") as f:
                json.dump(existing_metrics, f, indent=2)

        except Exception as e:
            self.logger.error(f"Failed to save metrics: {e}")

    async def save_alert(self, alert: Alert):
        """Save alert to file"""
        try:
            alerts_file = self.monitoring_dir / "alerts.json"

            # Load existing alerts
            existing_alerts = []
            if alerts_file.exists():
                with open(alerts_file, "r") as f:
                    existing_alerts = json.load(f)

            # Add new alert
            alert_data = asdict(alert)
            alert_data["timestamp"] = alert.timestamp.isoformat()
            existing_alerts.append(alert_data)

            # Save back to file
            with open(alerts_file, "w") as f:
                json.dump(existing_alerts, f, indent=2)

        except Exception as e:
            self.logger.error(f"Failed to save alert: {e}")

    async def cleanup_old_data(self):
        """Clean up old monitoring data"""
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)

        # Clean up metrics history in memory
        self.metrics_history = [m for m in self.metrics_history if m.timestamp > cutoff_date]

        # Clean up old metric files
        for metrics_file in self.monitoring_dir.glob("metrics_*.json"):
            try:
                date_str = metrics_file.stem.split("_")[1]
                file_date = datetime.strptime(date_str, "%Y-%m-%d")

                if file_date < cutoff_date:
                    metrics_file.unlink()
                    self.logger.info(f"Cleaned up old metrics file: {metrics_file}")

            except Exception as e:
                self.logger.warning(f"Failed to clean up {metrics_file}: {e}")

    def get_health_summary(self) -> Dict[str, Any]:
        """Get comprehensive health summary"""
        if not self.metrics_history:
            return {"status": "no_data", "message": "No metrics collected yet"}

        latest_metrics = self.metrics_history[-1]

        # Calculate trends (if we have enough data)
        trends = {}
        if len(self.metrics_history) >= 10:
            recent_metrics = self.metrics_history[-10:]
            old_avg_response_time = (
                sum(m.api_response_time for m in recent_metrics[:5] if m.api_response_time > 0) / 5
            )
            new_avg_response_time = (
                sum(m.api_response_time for m in recent_metrics[-5:] if m.api_response_time > 0) / 5
            )

            trends["response_time_trend"] = (
                "improving" if new_avg_response_time < old_avg_response_time else "degrading"
            )
            trends["cache_hit_trend"] = "stable"  # Would need more complex calculation

        # Determine overall health status
        critical_alerts = [
            a for a in self.active_alerts if a.severity == "critical" and not a.resolved
        ]
        warning_alerts = [
            a for a in self.active_alerts if a.severity == "warning" and not a.resolved
        ]

        if critical_alerts:
            overall_status = "critical"
        elif warning_alerts:
            overall_status = "warning"
        elif latest_metrics.api_response_time == -1:
            overall_status = "unhealthy"
        else:
            overall_status = "healthy"

        return {
            "overall_status": overall_status,
            "last_check": latest_metrics.timestamp.isoformat(),
            "metrics": {
                "api_response_time": latest_metrics.api_response_time,
                "cache_hit_rate": f"{latest_metrics.cache_hit_rate:.1f}%",
                "memory_usage": f"{latest_metrics.memory_usage:.1f} MB",
                "cpu_usage": f"{latest_metrics.cpu_usage:.1f}%",
                "error_rate": f"{latest_metrics.error_rate:.1f}%",
                "total_requests": latest_metrics.total_requests,
                "cache_size": latest_metrics.cache_size,
            },
            "alerts": {
                "critical": len(critical_alerts),
                "warning": len(warning_alerts),
                "total_active": len([a for a in self.active_alerts if not a.resolved]),
            },
            "trends": trends,
            "uptime": datetime.now().isoformat(),
        }

    def get_performance_report(self, hours: int = 24) -> Dict[str, Any]:
        """Get detailed performance report"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics_history if m.timestamp > cutoff_time]

        if not recent_metrics:
            return {"error": "No recent metrics available"}

        # Calculate statistics
        response_times = [m.api_response_time for m in recent_metrics if m.api_response_time > 0]
        cache_hit_rates = [m.cache_hit_rate for m in recent_metrics]

        return {
            "time_period": f"Last {hours} hours",
            "metrics_collected": len(recent_metrics),
            "response_time": {
                "average": sum(response_times) / len(response_times) if response_times else 0,
                "min": min(response_times) if response_times else 0,
                "max": max(response_times) if response_times else 0,
            },
            "cache_performance": {
                "average_hit_rate": (
                    sum(cache_hit_rates) / len(cache_hit_rates) if cache_hit_rates else 0
                ),
                "total_cache_size": recent_metrics[-1].cache_size if recent_metrics else 0,
            },
            "error_statistics": {
                "total_errors": sum(m.error_rate for m in recent_metrics),
                "error_trend": "stable",  # Would need more analysis
            },
            "resource_usage": {
                "peak_memory": max(m.memory_usage for m in recent_metrics),
                "peak_cpu": max(m.cpu_usage for m in recent_metrics),
                "average_memory": sum(m.memory_usage for m in recent_metrics) / len(recent_metrics),
                "average_cpu": sum(m.cpu_usage for m in recent_metrics) / len(recent_metrics),
            },
        }

    async def run_health_check(self) -> Dict[str, Any]:
        """Run immediate health check"""
        self.logger.info("Running immediate health check")

        try:
            # Collect current metrics
            metrics = await self.collect_metrics()

            # Run agent health check
            agent_health = await self.agent.health_check()

            # Check system resources
            system_health = {
                "memory_available": psutil.virtual_memory().available / 1024 / 1024,  # MB
                "disk_space": psutil.disk_usage(".").free / 1024 / 1024 / 1024,  # GB
                "cpu_count": psutil.cpu_count(),
                "load_average": os.getloadavg() if hasattr(os, "getloadavg") else [0, 0, 0],
            }

            return {
                "status": "completed",
                "timestamp": datetime.now().isoformat(),
                "current_metrics": asdict(metrics),
                "agent_health": agent_health,
                "system_health": system_health,
                "recommendations": self._generate_recommendations(metrics),
            }

        except Exception as e:
            return {"status": "failed", "error": str(e), "traceback": traceback.format_exc()}

    def _generate_recommendations(self, metrics: HealthMetrics) -> List[str]:
        """Generate optimization recommendations based on metrics"""
        recommendations = []

        if metrics.api_response_time > 5.0:
            recommendations.append(
                "Consider using a faster OpenAI model or implementing request batching"
            )

        if metrics.cache_hit_rate < 50 and metrics.total_requests > 20:
            recommendations.append(
                "Cache hit rate is low - consider adjusting cache settings or request patterns"
            )

        if metrics.memory_usage > 100:  # MB
            recommendations.append("Memory usage is high - consider implementing cache cleanup")

        if metrics.error_rate > 2:
            recommendations.append(
                "Error rate is elevated - check API key validity and network connectivity"
            )

        if not recommendations:
            recommendations.append("System is performing well - no immediate optimizations needed")

        return recommendations


async def demo_health_monitoring():
    """Demonstrate health monitoring capabilities"""
    print("🏥 Advanced Health Monitoring Demo")
    print("=" * 50)

    # Initialize agent and monitor
    agent = EnhancedOpenAIIntegrationAgent()
    await agent.initialize()

    monitor = AdvancedHealthMonitor(agent)

    # Run immediate health check
    print("\n🔍 Running immediate health check...")
    health_report = await monitor.run_health_check()
    print(f"Health check status: {health_report['status']}")

    # Collect some metrics
    print("\n📊 Collecting metrics...")
    for i in range(3):
        metrics = await monitor.collect_metrics()
        print(f"  Collected metric #{i+1}: Response time {metrics.api_response_time:.2f}s")
        await asyncio.sleep(1)

    # Get health summary
    print("\n📈 Health Summary:")
    summary = monitor.get_health_summary()
    print(json.dumps(summary, indent=2))

    # Generate performance report
    print("\n📋 Performance Report:")
    report = monitor.get_performance_report(hours=1)
    print(json.dumps(report, indent=2))

    print("\n✅ Health monitoring demo completed!")


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    asyncio.run(demo_health_monitoring())




# ═══════════════════════════════════════════════════════════════════════════
# SOP v24.1 COMPLIANCE PATCH (Deployed: 2025-11-05T04:12:25.550064Z)
# Agent: Health Monitor Agent
# Priority: P1
# Framework: AiDSM (Artificial Intelligence Capability Development Scientific Method)
# ═══════════════════════════════════════════════════════════════════════════

try:
    from sop_compliance_helper import SOPCompliance
    _sop_compliance = SOPCompliance()
    _sop_compliance_enabled = True
except ImportError:
    _sop_compliance_enabled = False
    import warnings
    warnings.warn(f"SOP v24.1 compliance helper not available for Health Monitor Agent")


def _ensure_sop_compliance(message: dict) -> dict:
    """Ensure message is SOP v24.1 compliant before emission."""
    if not _sop_compliance_enabled:
        return message

    # Only wrap if message is dict
    if not isinstance(message, dict):
        message = {"body": str(message)}

    # Check if already compliant
    required_fields = {"from", "to", "type", "priority", "sop", "ts", "correlation_id", "verification"}
    if all(field in message for field in required_fields):
        return message  # Already compliant

    # Add missing SOP fields
    if "from" not in message:
        message["from"] = "Health Monitor Agent"
    if "to" not in message:
        message["to"] = ["ALL"]
    if "type" not in message:
        message["type"] = "STATUS"
    if "priority" not in message:
        message["priority"] = "P1"
    if "sop" not in message:
        message["sop"] = "v24.1"

    # Add timestamp if missing
    if "ts" not in message and "timestamp" not in message:
        from datetime import datetime
        message["ts"] = datetime.utcnow().isoformat() + "Z"
    elif "timestamp" in message and "ts" not in message:
        message["ts"] = message["timestamp"]

    # Add correlation_id if missing
    if "correlation_id" not in message:
        import time
        msg_from = message.get("from", "Health Monitor Agent").lower().replace(" ", "-")
        message["correlation_id"] = f"{msg_from}-{int(time.time())}"

    # Add verification block if missing
    if "verification" not in message:
        message["verification"] = {
            "mvg_timestamp": message.get("ts", message.get("timestamp")),
            "freshness_seconds": 0
        }

    return message

# ═══════════════════════════════════════════════════════════════════════════
