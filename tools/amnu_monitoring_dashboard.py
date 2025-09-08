#!/usr/bin/env python3
"""
AMNU Monitoring Dashboard

Real-time monitoring and validation system for the AMNU unified orchestrator.
Provides health checks, performance metrics, and operational insights.
"""

import asyncio
import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

from amnu_unified_orchestrator import AmmuUnifiedOrchestrator, AmmuWorkflowConfig


@dataclass
class HealthCheck:
    """Health check result"""

    component: str
    status: str  # healthy, degraded, failed
    response_time: float
    timestamp: datetime
    details: Dict[str, Any] = None


@dataclass
class PerformanceMetrics:
    """Performance metrics snapshot"""

    timestamp: datetime
    cpu_usage: float
    memory_usage: float
    active_workflows: int
    avg_response_time: float
    success_rate: float
    throughput: float  # workflows/minute


class AmmuMonitoringDashboard:
    """Real-time monitoring dashboard for AMNU system"""

    def __init__(self, amnu_orchestrator: AmmuUnifiedOrchestrator):
        self.amnu = amnu_orchestrator
        self.monitoring_active = False
        self.health_checks: List[HealthCheck] = []
        self.performance_history: List[PerformanceMetrics] = []
        self.alerts: List[Dict[str, Any]] = []

        # Monitoring configuration
        self.check_interval = 30  # seconds
        self.retention_hours = 24
        self.alert_thresholds = {
            "response_time": 5.0,  # seconds
            "success_rate": 0.9,  # 90%
            "error_rate": 0.1,  # 10%
        }

        # Data directory
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/amnu/monitoring")
        self.data_dir.mkdir(parents=True, exist_ok=True)

    async def start_monitoring(self):
        """Start continuous monitoring"""
        self.monitoring_active = True
        print("🔍 AMNU Monitoring Dashboard Started")
        print("=" * 50)

        while self.monitoring_active:
            try:
                # Perform health checks
                await self._perform_health_checks()

                # Collect performance metrics
                await self._collect_performance_metrics()

                # Check for alerts
                await self._check_alerts()

                # Display dashboard
                await self._display_dashboard()

                # Save monitoring data
                await self._save_monitoring_data()

                # Clean old data
                await self._cleanup_old_data()

                await asyncio.sleep(self.check_interval)

            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                await asyncio.sleep(5)

    async def _perform_health_checks(self):
        """Perform health checks on all components"""
        components = [
            "workflow_engine",
            "n8n_agent",
            "supervisor_agent",
            "self_healing",
        ]

        for component in components:
            start_time = time.time()

            try:
                # Basic health check - in production this would be more sophisticated
                await asyncio.sleep(0.1)  # Simulate check

                response_time = time.time() - start_time
                status = "healthy" if response_time < 1.0 else "degraded"

                health_check = HealthCheck(
                    component=component,
                    status=status,
                    response_time=response_time,
                    timestamp=datetime.now(),
                    details={"last_check": datetime.now().isoformat()},
                )

            except Exception as e:
                health_check = HealthCheck(
                    component=component,
                    status="failed",
                    response_time=time.time() - start_time,
                    timestamp=datetime.now(),
                    details={"error": str(e)},
                )

            self.health_checks.append(health_check)

    async def _collect_performance_metrics(self):
        """Collect current performance metrics"""
        system_status = await self.amnu.get_system_status()

        # Simulate system metrics - in production, use actual system monitoring
        metrics = PerformanceMetrics(
            timestamp=datetime.now(),
            cpu_usage=45.2,  # Mock data
            memory_usage=62.8,  # Mock data
            active_workflows=system_status["active_workflows"],
            avg_response_time=system_status["metrics"]["avg_execution_time"],
            success_rate=self._calculate_success_rate(system_status["metrics"]),
            throughput=self._calculate_throughput(),
        )

        self.performance_history.append(metrics)

    def _calculate_success_rate(self, metrics: Dict[str, Any]) -> float:
        """Calculate success rate"""
        total = metrics.get("workflows_executed", 0)
        successful = metrics.get("successful_executions", 0)
        return successful / max(total, 1)

    def _calculate_throughput(self) -> float:
        """Calculate workflows per minute"""
        if len(self.performance_history) < 2:
            return 0.0

        # Calculate based on recent history
        recent_metrics = self.performance_history[-5:]  # Last 5 data points
        time_span = (
            recent_metrics[-1].timestamp - recent_metrics[0].timestamp
        ).total_seconds() / 60

        if time_span > 0:
            return len(recent_metrics) / time_span
        return 0.0

    async def _check_alerts(self):
        """Check for alert conditions"""
        if not self.performance_history:
            return

        latest_metrics = self.performance_history[-1]

        # Check response time
        if latest_metrics.avg_response_time > self.alert_thresholds["response_time"]:
            self.alerts.append(
                {
                    "type": "performance",
                    "severity": "warning",
                    "message": f"High response time: {latest_metrics.avg_response_time:.2f}s",
                    "timestamp": datetime.now(),
                    "threshold": self.alert_thresholds["response_time"],
                }
            )

        # Check success rate
        if latest_metrics.success_rate < self.alert_thresholds["success_rate"]:
            self.alerts.append(
                {
                    "type": "reliability",
                    "severity": "critical",
                    "message": f"Low success rate: {latest_metrics.success_rate:.1%}",
                    "timestamp": datetime.now(),
                    "threshold": self.alert_thresholds["success_rate"],
                }
            )

        # Check component health
        failed_components = [
            hc.component for hc in self.health_checks[-4:] if hc.status == "failed"
        ]

        if failed_components:
            self.alerts.append(
                {
                    "type": "health",
                    "severity": "critical",
                    "message": f"Failed components: {', '.join(failed_components)}",
                    "timestamp": datetime.now(),
                    "components": failed_components,
                }
            )

    async def _display_dashboard(self):
        """Display real-time dashboard"""
        # Clear screen (simple version)
        print("\n" * 2)
        print("🖥️  AMNU Monitoring Dashboard - Live View")
        print("=" * 60)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # System Overview
        system_status = await self.amnu.get_system_status()
        print(f"\n📊 System Overview:")
        print(f"   Active Workflows: {system_status['active_workflows']}")
        print(f"   Total Executions: {system_status['metrics']['workflows_executed']}")
        print(
            f"   Success Rate: {self._calculate_success_rate(system_status['metrics']):.1%}"
        )

        # Component Health
        print(f"\n💡 Component Health:")
        recent_health = {}
        for hc in self.health_checks[-4:]:  # Last check for each component
            recent_health[hc.component] = hc

        for component, health in recent_health.items():
            status_icon = (
                "✅"
                if health.status == "healthy"
                else "⚠️"
                if health.status == "degraded"
                else "❌"
            )
            print(
                f"   {status_icon} {component}: {health.status} ({health.response_time:.3f}s)"
            )

        # Performance Metrics
        if self.performance_history:
            latest = self.performance_history[-1]
            print(f"\n⚡ Performance Metrics:")
            print(f"   CPU Usage: {latest.cpu_usage:.1f}%")
            print(f"   Memory Usage: {latest.memory_usage:.1f}%")
            print(f"   Avg Response Time: {latest.avg_response_time:.2f}s")
            print(f"   Throughput: {latest.throughput:.1f} workflows/min")

        # Recent Alerts
        recent_alerts = [
            a
            for a in self.alerts
            if (datetime.now() - a["timestamp"]).total_seconds() < 300
        ]  # Last 5 minutes

        if recent_alerts:
            print(f"\n🚨 Recent Alerts ({len(recent_alerts)}):")
            for alert in recent_alerts[-3:]:  # Show last 3 alerts
                severity_icon = "🔴" if alert["severity"] == "critical" else "🟡"
                print(f"   {severity_icon} {alert['message']}")
        else:
            print(f"\n✅ No Recent Alerts")

        # Workflow Status
        recent_executions = system_status.get("recent_executions", [])
        if recent_executions:
            print(f"\n📈 Recent Workflow Executions:")
            for execution in recent_executions[-3:]:
                status_icon = "✅" if execution["success"] else "❌"
                components = (
                    ", ".join(execution["components_used"])
                    if execution["components_used"]
                    else "none"
                )
                print(
                    f"   {status_icon} {execution['workflow_id']}: {execution['execution_time']:.2f}s ({components})"
                )

    async def _save_monitoring_data(self):
        """Save monitoring data to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save health checks
        health_file = self.data_dir / f"health_checks_{timestamp}.json"
        with open(health_file, "w") as f:
            json.dump(
                [asdict(hc) for hc in self.health_checks[-4:]], f, indent=2, default=str
            )

        # Save performance metrics
        if self.performance_history:
            metrics_file = self.data_dir / f"performance_metrics_{timestamp}.json"
            with open(metrics_file, "w") as f:
                json.dump(
                    [asdict(pm) for pm in self.performance_history[-10:]],
                    f,
                    indent=2,
                    default=str,
                )

        # Save alerts
        if self.alerts:
            alerts_file = self.data_dir / f"alerts_{timestamp}.json"
            with open(alerts_file, "w") as f:
                json.dump(self.alerts[-20:], f, indent=2, default=str)

    async def _cleanup_old_data(self):
        """Clean up old monitoring data"""
        cutoff_time = datetime.now() - timedelta(hours=self.retention_hours)

        # Clean health checks
        self.health_checks = [
            hc for hc in self.health_checks if hc.timestamp > cutoff_time
        ]

        # Clean performance history
        self.performance_history = [
            pm for pm in self.performance_history if pm.timestamp > cutoff_time
        ]

        # Clean alerts
        self.alerts = [
            alert for alert in self.alerts if alert["timestamp"] > cutoff_time
        ]

    async def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring report"""
        system_status = await self.amnu.get_system_status()

        # Component health summary
        health_summary = {}
        for hc in self.health_checks[-4:]:  # Latest check for each component
            health_summary[hc.component] = {
                "status": hc.status,
                "response_time": hc.response_time,
                "last_check": hc.timestamp.isoformat(),
            }

        # Performance summary
        performance_summary = {}
        if self.performance_history:
            latest = self.performance_history[-1]
            performance_summary = {
                "cpu_usage": latest.cpu_usage,
                "memory_usage": latest.memory_usage,
                "avg_response_time": latest.avg_response_time,
                "success_rate": latest.success_rate,
                "throughput": latest.throughput,
            }

        # Alert summary
        alert_summary = {
            "total_alerts": len(self.alerts),
            "critical_alerts": len(
                [a for a in self.alerts if a["severity"] == "critical"]
            ),
            "recent_alerts": len(
                [
                    a
                    for a in self.alerts
                    if (datetime.now() - a["timestamp"]).total_seconds() < 3600
                ]
            ),
        }

        report = {
            "timestamp": datetime.now().isoformat(),
            "system_status": system_status,
            "component_health": health_summary,
            "performance_metrics": performance_summary,
            "alert_summary": alert_summary,
            "monitoring_duration": len(self.performance_history)
            * self.check_interval
            / 60,  # minutes
            "data_retention_hours": self.retention_hours,
        }

        # Save report
        report_file = (
            self.data_dir
            / f"monitoring_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2, default=str)

        return report

    def stop_monitoring(self):
        """Stop monitoring"""
        self.monitoring_active = False
        print("\n🛑 AMNU Monitoring Dashboard Stopped")


async def demo_monitoring():
    """Demo the AMNU monitoring dashboard"""
    print("🔍 AMNU Monitoring Dashboard Demo")
    print("=" * 40)

    # Initialize AMNU orchestrator
    amnu = AmmuUnifiedOrchestrator()
    await amnu.initialize()

    # Create some sample workflows for monitoring
    sample_configs = [
        AmmuWorkflowConfig(
            id="monitoring_test_1",
            name="Test Workflow 1",
            description="First test workflow for monitoring",
            components=["workflow_engine", "langgraph"],
            tu_approval_required=False,
        ),
        AmmuWorkflowConfig(
            id="monitoring_test_2",
            name="Test Workflow 2",
            description="Second test workflow with n8n",
            components=["n8n", "self_healing"],
            tu_approval_required=False,
        ),
    ]

    # Create and execute workflows
    for config in sample_configs:
        workflow_id = await amnu.create_workflow(config)
        await amnu.execute_workflow(workflow_id, {"demo": True})

    # Initialize monitoring dashboard
    dashboard = AmmuMonitoringDashboard(amnu)

    # Run monitoring for a short demo period
    print("\n⏱️  Running monitoring demo for 30 seconds...")

    async def demo_monitoring_task():
        monitoring_task = asyncio.create_task(dashboard.start_monitoring())
        await asyncio.sleep(30)  # Run for 30 seconds
        dashboard.stop_monitoring()
        monitoring_task.cancel()

        try:
            await monitoring_task
        except asyncio.CancelledError:
            pass

    await demo_monitoring_task()

    # Generate and display final report
    print("\n📋 Generating Final Monitoring Report...")
    report = await dashboard.generate_report()

    print(f"\n📊 Monitoring Summary:")
    print(f"   Monitoring Duration: {report['monitoring_duration']:.1f} minutes")
    print(f"   Components Monitored: {len(report['component_health'])}")
    print(f"   Total Alerts: {report['alert_summary']['total_alerts']}")
    print(
        f"   System Health: {'✅ Healthy' if all(h['status'] == 'healthy' for h in report['component_health'].values()) else '⚠️ Issues Detected'}"
    )

    print(f"\n✨ AMNU Monitoring Demo Complete!")


if __name__ == "__main__":
    asyncio.run(demo_monitoring())
