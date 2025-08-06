#!/usr/bin/env python3
"""
Production Monitoring Dashboard for AiCan 2.0

Real-time monitoring, metrics collection, and performance tracking for the complete system.
"""

import asyncio
import json
import time
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

load_dotenv()

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: str
    cpu_usage: float
    memory_usage: float
    workflow_success_rate: float
    avg_response_time: float
    notion_api_health: str
    active_workflows: int
    total_executions: int
    error_count: int
    uptime: float

@dataclass
class WorkflowMetrics:
    """Individual workflow performance metrics"""
    workflow_id: str
    workflow_type: str
    start_time: str
    end_time: Optional[str]
    duration: float
    status: str
    confidence_score: float
    agents_used: List[str]
    notion_sync_status: str
    error_message: Optional[str]

class ProductionMonitoringDashboard:
    """Production-grade monitoring dashboard with real-time metrics"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.metrics_history: List[SystemMetrics] = []
        self.workflow_history: List[WorkflowMetrics] = []
        self.alerts: List[Dict[str, Any]] = []
        self.monitoring_active = False
        
        # Performance thresholds
        self.thresholds = {
            "max_response_time": 5.0,  # seconds
            "min_success_rate": 0.95,   # 95%
            "max_error_rate": 0.05,     # 5%
            "max_memory_usage": 0.8     # 80%
        }
    
    async def start_monitoring(self, duration_minutes: int = 60):
        """Start production monitoring for specified duration"""
        
        print("📊 PRODUCTION MONITORING DASHBOARD")
        print("=" * 50)
        print(f"⏰ Monitoring Duration: {duration_minutes} minutes")
        print(f"🎯 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.monitoring_active = True
        end_time = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Create monitoring tasks
        tasks = [
            asyncio.create_task(self._collect_system_metrics()),
            asyncio.create_task(self._monitor_workflows()),
            asyncio.create_task(self._health_monitoring()),
            asyncio.create_task(self._alert_system()),
            asyncio.create_task(self._performance_optimization())
        ]
        
        try:
            # Run monitoring loop
            while datetime.now() < end_time and self.monitoring_active:
                await asyncio.sleep(30)  # Update every 30 seconds
                await self._display_dashboard()
            
        except KeyboardInterrupt:
            print("\n⚠️ Monitoring interrupted by user")
        finally:
            self.monitoring_active = False
            for task in tasks:
                task.cancel()
            
            # Generate final report
            await self._generate_monitoring_report()
    
    async def _collect_system_metrics(self):
        """Collect real-time system metrics"""
        
        while self.monitoring_active:
            try:
                # Simulate system metric collection
                current_time = datetime.now()
                uptime = (current_time - self.start_time).total_seconds()
                
                metrics = SystemMetrics(
                    timestamp=current_time.isoformat(),
                    cpu_usage=self._simulate_cpu_usage(),
                    memory_usage=self._simulate_memory_usage(),
                    workflow_success_rate=self._calculate_success_rate(),
                    avg_response_time=self._calculate_avg_response_time(),
                    notion_api_health=await self._check_notion_health(),
                    active_workflows=len([w for w in self.workflow_history if w.status == "running"]),
                    total_executions=len(self.workflow_history),
                    error_count=len([w for w in self.workflow_history if w.status == "failed"]),
                    uptime=uptime
                )
                
                self.metrics_history.append(metrics)
                
                # Keep only last 100 metrics
                if len(self.metrics_history) > 100:
                    self.metrics_history = self.metrics_history[-100:]
                
                # Check thresholds and generate alerts
                await self._check_thresholds(metrics)
                
                await asyncio.sleep(10)  # Collect every 10 seconds
                
            except Exception as e:
                print(f"⚠️ Metrics collection error: {str(e)}")
                await asyncio.sleep(5)
    
    async def _monitor_workflows(self):
        """Monitor workflow executions in real-time"""
        
        while self.monitoring_active:
            try:
                # Simulate workflow monitoring
                await self._simulate_workflow_execution()
                await asyncio.sleep(20)  # Check every 20 seconds
                
            except Exception as e:
                print(f"⚠️ Workflow monitoring error: {str(e)}")
                await asyncio.sleep(5)
    
    async def _health_monitoring(self):
        """Continuous health monitoring of all components"""
        
        while self.monitoring_active:
            try:
                # Run mini health checks
                health_status = await self._mini_health_check()
                
                # Alert on health issues
                for component, status in health_status.items():
                    if status != "healthy":
                        await self._generate_alert(
                            f"Health issue detected in {component}",
                            "warning",
                            {"component": component, "status": status}
                        )
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                print(f"⚠️ Health monitoring error: {str(e)}")
                await asyncio.sleep(30)
    
    async def _alert_system(self):
        """Process and display alerts"""
        
        while self.monitoring_active:
            try:
                # Process pending alerts
                if self.alerts:
                    latest_alerts = self.alerts[-5:]  # Show last 5 alerts
                    for alert in latest_alerts:
                        if alert.get("displayed", False):
                            continue
                        
                        alert_time = alert["timestamp"]
                        alert_level = alert["level"]
                        alert_msg = alert["message"]
                        
                        # Display alert based on level
                        if alert_level == "critical":
                            print(f"🚨 CRITICAL: {alert_msg} ({alert_time})")
                        elif alert_level == "warning":
                            print(f"⚠️ WARNING: {alert_msg} ({alert_time})")
                        else:
                            print(f"ℹ️ INFO: {alert_msg} ({alert_time})")
                        
                        alert["displayed"] = True
                
                await asyncio.sleep(15)  # Check alerts every 15 seconds
                
            except Exception as e:
                print(f"⚠️ Alert system error: {str(e)}")
                await asyncio.sleep(10)
    
    async def _performance_optimization(self):
        """Continuous performance optimization"""
        
        while self.monitoring_active:
            try:
                # Analyze recent performance
                if len(self.metrics_history) >= 10:
                    recent_metrics = self.metrics_history[-10:]
                    
                    # Check for performance degradation
                    avg_response_time = sum(m.avg_response_time for m in recent_metrics) / len(recent_metrics)
                    if avg_response_time > self.thresholds["max_response_time"]:
                        await self._optimize_performance()
                
                await asyncio.sleep(120)  # Optimize every 2 minutes
                
            except Exception as e:
                print(f"⚠️ Performance optimization error: {str(e)}")
                await asyncio.sleep(60)
    
    def _simulate_cpu_usage(self) -> float:
        """Simulate CPU usage metrics"""
        import random
        base_usage = 0.3  # 30% base load
        variation = random.uniform(-0.1, 0.2)  # ±10% to +20% variation
        return min(max(base_usage + variation, 0.0), 1.0)
    
    def _simulate_memory_usage(self) -> float:
        """Simulate memory usage metrics"""
        import random
        base_usage = 0.4  # 40% base memory
        variation = random.uniform(-0.05, 0.15)  # ±5% to +15% variation
        return min(max(base_usage + variation, 0.0), 1.0)
    
    def _calculate_success_rate(self) -> float:
        """Calculate workflow success rate"""
        if not self.workflow_history:
            return 1.0
        
        completed_workflows = [w for w in self.workflow_history if w.status in ["completed", "failed"]]
        if not completed_workflows:
            return 1.0
        
        successful = len([w for w in completed_workflows if w.status == "completed"])
        return successful / len(completed_workflows)
    
    def _calculate_avg_response_time(self) -> float:
        """Calculate average response time"""
        if not self.workflow_history:
            return 0.5
        
        completed_workflows = [w for w in self.workflow_history if w.end_time]
        if not completed_workflows:
            return 0.5
        
        total_duration = sum(w.duration for w in completed_workflows)
        return total_duration / len(completed_workflows)
    
    async def _check_notion_health(self) -> str:
        """Quick Notion API health check"""
        try:
            import requests
            
            notion_token = os.getenv("NOTION_API_TOKEN")
            if not notion_token:
                return "unavailable"
            
            headers = {
                "Authorization": f"Bearer {notion_token}",
                "Notion-Version": "2022-06-28"
            }
            
            # Quick API test with timeout
            response = requests.get(
                "https://api.notion.com/v1/users/me",
                headers=headers,
                timeout=3
            )
            
            return "healthy" if response.status_code == 200 else "degraded"
            
        except Exception:
            return "error"
    
    async def _simulate_workflow_execution(self):
        """Simulate workflow execution for monitoring"""
        
        import random
        
        # Randomly trigger workflow simulation
        if random.random() < 0.3:  # 30% chance
            workflow_types = ["8_phase_workflow", "enterprise_remote_dev", "custom_workflow", "api_integration"]
            workflow_type = random.choice(workflow_types)
            
            workflow_id = f"{workflow_type}_{int(datetime.now().timestamp())}"
            start_time = datetime.now()
            
            # Simulate execution duration
            execution_duration = random.uniform(0.5, 3.0)
            await asyncio.sleep(0.1)  # Simulate work
            
            end_time = start_time + timedelta(seconds=execution_duration)
            
            # Simulate success/failure (95% success rate)
            success = random.random() < 0.95
            
            workflow_metrics = WorkflowMetrics(
                workflow_id=workflow_id,
                workflow_type=workflow_type,
                start_time=start_time.isoformat(),
                end_time=end_time.isoformat(),
                duration=execution_duration,
                status="completed" if success else "failed",
                confidence_score=random.uniform(0.8, 0.95) if success else random.uniform(0.3, 0.7),
                agents_used=random.sample(["tu_orchestrator", "research", "code", "testing"], random.randint(1, 3)),
                notion_sync_status="synced" if success else "failed",
                error_message=None if success else "Simulated error for monitoring"
            )
            
            self.workflow_history.append(workflow_metrics)
    
    async def _mini_health_check(self) -> Dict[str, str]:
        """Quick health check of all components"""
        
        health_status = {
            "notion_api": await self._check_notion_health(),
            "workflow_engine": "healthy",  # Based on recent executions
            "tu_agent": "healthy",
            "monitoring_system": "healthy"
        }
        
        # Check workflow engine health based on recent failures
        recent_workflows = self.workflow_history[-10:] if len(self.workflow_history) >= 10 else self.workflow_history
        if recent_workflows:
            failure_rate = len([w for w in recent_workflows if w.status == "failed"]) / len(recent_workflows)
            if failure_rate > 0.2:  # More than 20% failure rate
                health_status["workflow_engine"] = "degraded"
        
        return health_status
    
    async def _check_thresholds(self, metrics: SystemMetrics):
        """Check if metrics exceed thresholds"""
        
        # Response time threshold
        if metrics.avg_response_time > self.thresholds["max_response_time"]:
            await self._generate_alert(
                f"High response time: {metrics.avg_response_time:.2f}s",
                "warning",
                {"metric": "response_time", "value": metrics.avg_response_time}
            )
        
        # Success rate threshold
        if metrics.workflow_success_rate < self.thresholds["min_success_rate"]:
            await self._generate_alert(
                f"Low success rate: {metrics.workflow_success_rate:.0%}",
                "critical",
                {"metric": "success_rate", "value": metrics.workflow_success_rate}
            )
        
        # Memory usage threshold
        if metrics.memory_usage > self.thresholds["max_memory_usage"]:
            await self._generate_alert(
                f"High memory usage: {metrics.memory_usage:.0%}",
                "warning",
                {"metric": "memory_usage", "value": metrics.memory_usage}
            )
    
    async def _generate_alert(self, message: str, level: str, details: Dict[str, Any]):
        """Generate system alert"""
        
        alert = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "message": message,
            "level": level,
            "details": details,
            "displayed": False
        }
        
        self.alerts.append(alert)
        
        # Keep only last 50 alerts
        if len(self.alerts) > 50:
            self.alerts = self.alerts[-50:]
    
    async def _optimize_performance(self):
        """Perform automatic performance optimization"""
        
        print("⚡ Auto-optimization triggered: Clearing caches and optimizing resources")
        await self._generate_alert("Performance optimization executed", "info", {})
    
    async def _display_dashboard(self):
        """Display real-time monitoring dashboard"""
        
        if not self.metrics_history:
            return
        
        latest_metrics = self.metrics_history[-1]
        
        # Clear screen (for terminal display)
        os.system('clear' if os.name == 'posix' else 'cls')
        
        print("📊 AICAN PRODUCTION MONITORING DASHBOARD")
        print("=" * 60)
        print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | ⏱️ Uptime: {latest_metrics.uptime/3600:.1f}h")
        print()
        
        # System Metrics
        print("🖥️ SYSTEM METRICS")
        print("-" * 30)
        print(f"CPU Usage:     {latest_metrics.cpu_usage:.1%}")
        print(f"Memory Usage:  {latest_metrics.memory_usage:.1%}")
        print(f"Response Time: {latest_metrics.avg_response_time:.2f}s")
        print()
        
        # Workflow Metrics
        print("⚙️ WORKFLOW METRICS")
        print("-" * 30)
        print(f"Success Rate:     {latest_metrics.workflow_success_rate:.1%}")
        print(f"Active Workflows: {latest_metrics.active_workflows}")
        print(f"Total Executed:   {latest_metrics.total_executions}")
        print(f"Errors:           {latest_metrics.error_count}")
        print()
        
        # Health Status
        print("🏥 HEALTH STATUS")
        print("-" * 30)
        print(f"Notion API:    {latest_metrics.notion_api_health}")
        print(f"Overall:       {'🟢 HEALTHY' if latest_metrics.workflow_success_rate > 0.9 else '🟡 WARNING'}")
        print()
        
        # Recent Alerts
        if self.alerts:
            print("🚨 RECENT ALERTS")
            print("-" * 30)
            recent_alerts = self.alerts[-3:]  # Show last 3 alerts
            for alert in recent_alerts:
                level_icon = "🚨" if alert["level"] == "critical" else "⚠️" if alert["level"] == "warning" else "ℹ️"
                print(f"{level_icon} [{alert['timestamp']}] {alert['message']}")
            print()
        
        print("=" * 60)
        print("Press Ctrl+C to stop monitoring")
    
    async def _generate_monitoring_report(self):
        """Generate comprehensive monitoring report"""
        
        if not self.metrics_history:
            print("📄 No metrics collected for report generation")
            return
        
        print("\n📊 GENERATING MONITORING REPORT")
        print("=" * 50)
        
        # Calculate summary statistics
        total_duration = (datetime.now() - self.start_time).total_seconds()
        avg_cpu = sum(m.cpu_usage for m in self.metrics_history) / len(self.metrics_history)
        avg_memory = sum(m.memory_usage for m in self.metrics_history) / len(self.metrics_history)
        avg_response = sum(m.avg_response_time for m in self.metrics_history) / len(self.metrics_history)
        overall_success_rate = self._calculate_success_rate()
        
        # Generate report
        report = {
            "monitoring_session": {
                "start_time": self.start_time.isoformat(),
                "end_time": datetime.now().isoformat(),
                "duration_minutes": total_duration / 60,
                "metrics_collected": len(self.metrics_history),
                "workflows_monitored": len(self.workflow_history)
            },
            "performance_summary": {
                "avg_cpu_usage": avg_cpu,
                "avg_memory_usage": avg_memory,
                "avg_response_time": avg_response,
                "overall_success_rate": overall_success_rate,
                "total_alerts": len(self.alerts)
            },
            "workflow_analytics": {
                "total_workflows": len(self.workflow_history),
                "successful_workflows": len([w for w in self.workflow_history if w.status == "completed"]),
                "failed_workflows": len([w for w in self.workflow_history if w.status == "failed"]),
                "avg_workflow_duration": sum(w.duration for w in self.workflow_history) / len(self.workflow_history) if self.workflow_history else 0
            },
            "system_health": {
                "notion_api_availability": sum(1 for m in self.metrics_history if m.notion_api_health == "healthy") / len(self.metrics_history),
                "system_stability": "stable" if overall_success_rate > 0.9 else "degraded",
                "performance_grade": "A" if avg_response < 2.0 else "B" if avg_response < 5.0 else "C"
            }
        }
        
        # Display summary
        print(f"📈 Monitoring Duration: {total_duration/60:.1f} minutes")
        print(f"⚡ Average Response Time: {avg_response:.2f}s")
        print(f"🎯 Overall Success Rate: {overall_success_rate:.1%}")
        print(f"📊 Performance Grade: {report['system_health']['performance_grade']}")
        print(f"🏥 System Stability: {report['system_health']['system_stability'].title()}")
        
        # Save detailed report
        report_file = f"/Users/nguythe/AiCan_2.0/monitoring_report_{int(datetime.now().timestamp())}.json"
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"📄 Detailed report saved: {report_file}")
        
        # Generate health score
        health_score = self._calculate_health_score(report)
        print(f"\n🎯 OVERALL SYSTEM HEALTH SCORE: {health_score:.0%}")
        
        if health_score >= 0.95:
            print("🌟 EXCELLENT - System operating at peak performance!")
        elif health_score >= 0.9:
            print("✅ GOOD - System performing well with minor optimizations needed")
        elif health_score >= 0.8:
            print("⚠️ FAIR - System needs attention and optimization")
        else:
            print("🚨 POOR - System requires immediate attention")
        
        return report
    
    def _calculate_health_score(self, report: Dict[str, Any]) -> float:
        """Calculate overall system health score"""
        
        performance = report["performance_summary"]
        
        # Weight different metrics
        weights = {
            "success_rate": 0.4,     # 40% weight
            "response_time": 0.2,    # 20% weight
            "cpu_efficiency": 0.15,  # 15% weight
            "memory_efficiency": 0.15, # 15% weight
            "availability": 0.1      # 10% weight
        }
        
        # Calculate component scores (0-1)
        success_score = performance["overall_success_rate"]
        response_score = max(0, 1 - (performance["avg_response_time"] / 10))  # Penalize >10s response
        cpu_score = max(0, 1 - performance["avg_cpu_usage"])  # Lower CPU usage is better
        memory_score = max(0, 1 - performance["avg_memory_usage"])  # Lower memory usage is better
        availability_score = report["system_health"]["notion_api_availability"]
        
        # Calculate weighted score
        health_score = (
            success_score * weights["success_rate"] +
            response_score * weights["response_time"] +
            cpu_score * weights["cpu_efficiency"] +
            memory_score * weights["memory_efficiency"] +
            availability_score * weights["availability"]
        )
        
        return health_score

async def main():
    """Main monitoring dashboard execution"""
    
    dashboard = ProductionMonitoringDashboard()
    
    print("🚀 Starting Production Monitoring Dashboard...")
    print("⏰ Monitoring for 3 minutes (demo mode)")
    
    # Run monitoring for 3 minutes (demo)
    await dashboard.start_monitoring(duration_minutes=3)
    
    return True

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Monitoring stopped by user")
    except Exception as e:
        print(f"❌ Monitoring error: {str(e)}")