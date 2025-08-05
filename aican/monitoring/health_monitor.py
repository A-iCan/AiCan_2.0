"""
Agent Health Monitoring System

This module provides comprehensive health monitoring for all agents in the AiCan 2.0 system,
including performance metrics, resource utilization, and alerting capabilities.
"""

import asyncio
import json
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Set
from enum import Enum
from pathlib import Path
import uuid

from aican.utils.logger import get_logger


class HealthStatus(Enum):
    """Health status levels"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class MetricType(Enum):
    """Types of metrics collected"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMING = "timing"


class Alert:
    """Health monitoring alert"""
    
    def __init__(
        self,
        alert_id: str,
        agent_id: str,
        severity: str,
        title: str,
        description: str,
        metric_name: str,
        threshold: float,
        current_value: float,
        created_at: datetime = None
    ):
        self.alert_id = alert_id
        self.agent_id = agent_id
        self.severity = severity
        self.title = title
        self.description = description
        self.metric_name = metric_name
        self.threshold = threshold
        self.current_value = current_value
        self.created_at = created_at or datetime.utcnow()
        self.acknowledged = False
        self.resolved = False
        self.resolved_at = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to dictionary"""
        return {
            "alert_id": self.alert_id,
            "agent_id": self.agent_id,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "metric_name": self.metric_name,
            "threshold": self.threshold,
            "current_value": self.current_value,
            "created_at": self.created_at.isoformat(),
            "acknowledged": self.acknowledged,
            "resolved": self.resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None
        }


class HealthMetric:
    """Health metric with historical data"""
    
    def __init__(
        self,
        name: str,
        metric_type: MetricType,
        unit: str = "",
        description: str = "",
        max_history: int = 1000
    ):
        self.name = name
        self.metric_type = metric_type
        self.unit = unit
        self.description = description
        self.max_history = max_history
        
        # Metric data
        self.current_value = 0.0
        self.history: List[Dict[str, Any]] = []
        self.last_updated = datetime.utcnow()
        
        # Statistics
        self.min_value = float('inf')
        self.max_value = float('-inf')
        self.avg_value = 0.0
        self.count = 0
    
    def update(self, value: float, timestamp: datetime = None) -> None:
        """Update metric value"""
        timestamp = timestamp or datetime.utcnow()
        
        # Update current value
        if self.metric_type == MetricType.COUNTER:
            self.current_value += value
        else:
            self.current_value = value
        
        # Add to history
        self.history.append({
            "value": value,
            "timestamp": timestamp.isoformat()
        })
        
        # Trim history if needed
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
        
        # Update statistics
        self.min_value = min(self.min_value, value)
        self.max_value = max(self.max_value, value)
        self.count += 1
        self.avg_value = (self.avg_value * (self.count - 1) + value) / self.count
        self.last_updated = timestamp
    
    def get_recent_values(self, minutes: int = 5) -> List[float]:
        """Get values from recent time period"""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        return [
            item["value"] for item in self.history
            if datetime.fromisoformat(item["timestamp"]) > cutoff
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metric to dictionary"""
        return {
            "name": self.name,
            "metric_type": self.metric_type.value,
            "unit": self.unit,
            "description": self.description,
            "current_value": self.current_value,
            "min_value": self.min_value if self.min_value != float('inf') else None,
            "max_value": self.max_value if self.max_value != float('-inf') else None,
            "avg_value": self.avg_value,
            "count": self.count,
            "last_updated": self.last_updated.isoformat(),
            "recent_history": self.history[-10:]  # Last 10 values
        }


class AgentHealthProfile:
    """Health profile for a single agent"""
    
    def __init__(self, agent_id: str, agent_type: str):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.created_at = datetime.utcnow()
        self.last_check = datetime.utcnow()
        
        # Health status
        self.overall_status = HealthStatus.UNKNOWN
        self.status_message = ""
        
        # Metrics
        self.metrics: Dict[str, HealthMetric] = {}
        self.resource_metrics: Dict[str, float] = {}
        
        # Alerts
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        
        # Performance data
        self.response_times: List[float] = []
        self.error_count = 0
        self.success_count = 0
        
        # Initialize standard metrics
        self._initialize_standard_metrics()
    
    def _initialize_standard_metrics(self) -> None:
        """Initialize standard health metrics"""
        standard_metrics = [
            ("cpu_usage", MetricType.GAUGE, "%", "CPU usage percentage"),
            ("memory_usage", MetricType.GAUGE, "MB", "Memory usage in megabytes"),
            ("response_time", MetricType.TIMING, "ms", "Average response time"),
            ("error_rate", MetricType.GAUGE, "%", "Error rate percentage"),
            ("throughput", MetricType.GAUGE, "ops/sec", "Operations per second"),
            ("uptime", MetricType.GAUGE, "seconds", "Agent uptime"),
            ("message_count", MetricType.COUNTER, "count", "Total messages processed"),
            ("failed_operations", MetricType.COUNTER, "count", "Failed operations count")
        ]
        
        for name, metric_type, unit, description in standard_metrics:
            self.metrics[name] = HealthMetric(name, metric_type, unit, description)
    
    def update_metric(self, name: str, value: float, timestamp: datetime = None) -> None:
        """Update a specific metric"""
        if name not in self.metrics:
            self.metrics[name] = HealthMetric(name, MetricType.GAUGE)
        
        self.metrics[name].update(value, timestamp)
        self.last_check = timestamp or datetime.utcnow()
    
    def update_resource_metrics(self, process_id: int = None) -> None:
        """Update system resource metrics"""
        try:
            # System-wide metrics
            self.resource_metrics["system_cpu"] = psutil.cpu_percent()
            self.resource_metrics["system_memory"] = psutil.virtual_memory().percent
            self.resource_metrics["system_disk"] = psutil.disk_usage('/').percent
            
            # Process-specific metrics if PID provided
            if process_id:
                try:
                    process = psutil.Process(process_id)
                    self.resource_metrics["process_cpu"] = process.cpu_percent()
                    self.resource_metrics["process_memory"] = process.memory_info().rss / 1024 / 1024  # MB
                    self.resource_metrics["process_threads"] = process.num_threads()
                except psutil.NoSuchProcess:
                    pass
            
            # Update metrics
            self.update_metric("cpu_usage", self.resource_metrics.get("process_cpu", 0))
            self.update_metric("memory_usage", self.resource_metrics.get("process_memory", 0))
            
        except Exception as e:
            # Log error but don't fail
            pass
    
    def calculate_overall_status(self) -> HealthStatus:
        """Calculate overall health status"""
        try:
            # Check if any critical alerts
            critical_alerts = [
                alert for alert in self.active_alerts.values()
                if alert.severity == "critical" and not alert.resolved
            ]
            if critical_alerts:
                self.overall_status = HealthStatus.CRITICAL
                self.status_message = f"{len(critical_alerts)} critical alert(s)"
                return self.overall_status
            
            # Check warning conditions
            warning_conditions = []
            
            # High CPU usage
            cpu_metric = self.metrics.get("cpu_usage")
            if cpu_metric and cpu_metric.current_value > 80:
                warning_conditions.append("High CPU usage")
            
            # High memory usage
            memory_metric = self.metrics.get("memory_usage")
            if memory_metric and memory_metric.current_value > 1024:  # 1GB
                warning_conditions.append("High memory usage")
            
            # High error rate
            error_rate_metric = self.metrics.get("error_rate")
            if error_rate_metric and error_rate_metric.current_value > 5:
                warning_conditions.append("High error rate")
            
            # Slow response times
            response_time_metric = self.metrics.get("response_time")
            if response_time_metric and response_time_metric.current_value > 5000:  # 5 seconds
                warning_conditions.append("Slow response times")
            
            if warning_conditions:
                self.overall_status = HealthStatus.WARNING
                self.status_message = "; ".join(warning_conditions)
            else:
                self.overall_status = HealthStatus.HEALTHY
                self.status_message = "All systems normal"
            
            return self.overall_status
            
        except Exception as e:
            self.overall_status = HealthStatus.UNKNOWN
            self.status_message = f"Health check error: {e}"
            return self.overall_status
    
    def add_alert(self, alert: Alert) -> None:
        """Add a new alert"""
        self.active_alerts[alert.alert_id] = alert
        self.alert_history.append(alert)
        
        # Trim alert history
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an active alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.resolved = True
            alert.resolved_at = datetime.utcnow()
            del self.active_alerts[alert_id]
            return True
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert health profile to dictionary"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "created_at": self.created_at.isoformat(),
            "last_check": self.last_check.isoformat(),
            "overall_status": self.overall_status.value,
            "status_message": self.status_message,
            "metrics": {name: metric.to_dict() for name, metric in self.metrics.items()},
            "resource_metrics": self.resource_metrics,
            "active_alerts": {aid: alert.to_dict() for aid, alert in self.active_alerts.items()},
            "performance_summary": {
                "avg_response_time": sum(self.response_times[-100:]) / len(self.response_times[-100:]) if self.response_times else 0,
                "error_rate": (self.error_count / (self.error_count + self.success_count)) * 100 if (self.error_count + self.success_count) > 0 else 0,
                "total_operations": self.error_count + self.success_count
            }
        }


class HealthMonitor:
    """Comprehensive health monitoring system"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize health monitor"""
        self.config = config
        self.logger = get_logger("HealthMonitor")
        
        # Agent profiles
        self.agent_profiles: Dict[str, AgentHealthProfile] = {}
        
        # Monitoring configuration
        self.check_interval = config.get("check_interval", 30)
        self.alert_thresholds = config.get("alert_thresholds", {
            "cpu_usage": {"warning": 70, "critical": 90},
            "memory_usage": {"warning": 512, "critical": 1024},
            "error_rate": {"warning": 2, "critical": 5},
            "response_time": {"warning": 2000, "critical": 5000}
        })
        
        # Alert callbacks
        self.alert_callbacks: List[Callable] = []
        
        # System metrics
        self.system_metrics = {
            "total_agents": 0,
            "healthy_agents": 0,
            "warning_agents": 0,
            "critical_agents": 0,
            "total_alerts": 0,
            "unresolved_alerts": 0
        }
        
        # Background tasks
        self._background_tasks: List[asyncio.Task] = []
        self._running = False
        
        self.logger.info("Health monitor initialized")
    
    async def start(self) -> None:
        """Start the health monitor"""
        self._running = True
        
        # Start background tasks
        self._background_tasks = [
            asyncio.create_task(self._monitor_agents()),
            asyncio.create_task(self._check_alerts()),
            asyncio.create_task(self._update_system_metrics()),
            asyncio.create_task(self._cleanup_old_data())
        ]
        
        self.logger.info("Health monitor started")
    
    async def stop(self) -> None:
        """Stop the health monitor"""
        self._running = False
        
        # Cancel background tasks
        for task in self._background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        self.logger.info("Health monitor stopped")
    
    def register_agent(self, agent_id: str, agent_type: str) -> None:
        """Register an agent for monitoring"""
        if agent_id not in self.agent_profiles:
            self.agent_profiles[agent_id] = AgentHealthProfile(agent_id, agent_type)
            self.logger.info(f"Registered agent for monitoring: {agent_id}")
    
    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent from monitoring"""
        if agent_id in self.agent_profiles:
            del self.agent_profiles[agent_id]
            self.logger.info(f"Unregistered agent from monitoring: {agent_id}")
    
    def update_agent_metric(
        self,
        agent_id: str,
        metric_name: str,
        value: float,
        timestamp: datetime = None
    ) -> None:
        """Update agent metric"""
        if agent_id in self.agent_profiles:
            self.agent_profiles[agent_id].update_metric(metric_name, value, timestamp)
    
    def record_agent_response(self, agent_id: str, response_time: float, success: bool) -> None:
        """Record agent response performance"""
        if agent_id in self.agent_profiles:
            profile = self.agent_profiles[agent_id]
            profile.response_times.append(response_time)
            
            # Keep only recent response times
            if len(profile.response_times) > 1000:
                profile.response_times = profile.response_times[-1000:]
            
            if success:
                profile.success_count += 1
            else:
                profile.error_count += 1
            
            # Update metrics
            profile.update_metric("response_time", response_time)
            profile.update_metric("message_count", 1)
            if not success:
                profile.update_metric("failed_operations", 1)
    
    def get_agent_health(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get health status for specific agent"""
        if agent_id in self.agent_profiles:
            profile = self.agent_profiles[agent_id]
            profile.calculate_overall_status()
            return profile.to_dict()
        return None
    
    def get_system_health_summary(self) -> Dict[str, Any]:
        """Get overall system health summary"""
        return {
            "system_metrics": self.system_metrics,
            "agent_count": len(self.agent_profiles),
            "timestamp": datetime.utcnow().isoformat(),
            "health_distribution": {
                status.value: len([
                    p for p in self.agent_profiles.values()
                    if p.calculate_overall_status() == status
                ])
                for status in HealthStatus
            }
        }
    
    def get_all_agents_health(self) -> Dict[str, Any]:
        """Get health status for all agents"""
        return {
            agent_id: profile.to_dict()
            for agent_id, profile in self.agent_profiles.items()
        }
    
    async def _monitor_agents(self) -> None:
        """Monitor all registered agents"""
        while self._running:
            try:
                for profile in self.agent_profiles.values():
                    # Update resource metrics
                    profile.update_resource_metrics()
                    
                    # Calculate health status
                    profile.calculate_overall_status()
                    
                    # Check for threshold violations
                    await self._check_thresholds(profile)
                
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                self.logger.error(f"Error monitoring agents: {e}")
                await asyncio.sleep(10)
    
    async def _check_thresholds(self, profile: AgentHealthProfile) -> None:
        """Check metric thresholds and create alerts"""
        try:
            for metric_name, thresholds in self.alert_thresholds.items():
                if metric_name in profile.metrics:
                    metric = profile.metrics[metric_name]
                    current_value = metric.current_value
                    
                    # Check critical threshold
                    if "critical" in thresholds and current_value >= thresholds["critical"]:
                        await self._create_alert(
                            profile.agent_id,
                            "critical",
                            f"Critical {metric_name}",
                            f"{metric_name} is {current_value}{metric.unit}, exceeding critical threshold of {thresholds['critical']}{metric.unit}",
                            metric_name,
                            thresholds["critical"],
                            current_value
                        )
                    
                    # Check warning threshold
                    elif "warning" in thresholds and current_value >= thresholds["warning"]:
                        await self._create_alert(
                            profile.agent_id,
                            "warning",
                            f"Warning {metric_name}",
                            f"{metric_name} is {current_value}{metric.unit}, exceeding warning threshold of {thresholds['warning']}{metric.unit}",
                            metric_name,
                            thresholds["warning"],
                            current_value
                        )
        
        except Exception as e:
            self.logger.error(f"Error checking thresholds for {profile.agent_id}: {e}")
    
    async def _create_alert(
        self,
        agent_id: str,
        severity: str,
        title: str,
        description: str,
        metric_name: str,
        threshold: float,
        current_value: float
    ) -> None:
        """Create a new alert"""
        try:
            alert_id = str(uuid.uuid4())
            alert = Alert(
                alert_id=alert_id,
                agent_id=agent_id,
                severity=severity,
                title=title,
                description=description,
                metric_name=metric_name,
                threshold=threshold,
                current_value=current_value
            )
            
            # Add to agent profile
            if agent_id in self.agent_profiles:
                self.agent_profiles[agent_id].add_alert(alert)
            
            # Trigger callbacks
            for callback in self.alert_callbacks:
                try:
                    await callback(alert)
                except Exception as e:
                    self.logger.error(f"Error in alert callback: {e}")
            
            self.logger.warning(f"Created {severity} alert for {agent_id}: {title}")
            
        except Exception as e:
            self.logger.error(f"Error creating alert: {e}")
    
    async def _check_alerts(self) -> None:
        """Check and auto-resolve alerts"""
        while self._running:
            try:
                for profile in self.agent_profiles.values():
                    alerts_to_resolve = []
                    
                    for alert in profile.active_alerts.values():
                        # Check if alert condition is resolved
                        if alert.metric_name in profile.metrics:
                            metric = profile.metrics[alert.metric_name]
                            if metric.current_value < alert.threshold:
                                alerts_to_resolve.append(alert.alert_id)
                    
                    # Resolve alerts
                    for alert_id in alerts_to_resolve:
                        profile.resolve_alert(alert_id)
                        self.logger.info(f"Auto-resolved alert {alert_id} for {profile.agent_id}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error checking alerts: {e}")
                await asyncio.sleep(30)
    
    async def _update_system_metrics(self) -> None:
        """Update system-wide metrics"""
        while self._running:
            try:
                total_agents = len(self.agent_profiles)
                healthy_agents = 0
                warning_agents = 0
                critical_agents = 0
                total_alerts = 0
                unresolved_alerts = 0
                
                for profile in self.agent_profiles.values():
                    status = profile.calculate_overall_status()
                    
                    if status == HealthStatus.HEALTHY:
                        healthy_agents += 1
                    elif status == HealthStatus.WARNING:
                        warning_agents += 1
                    elif status == HealthStatus.CRITICAL:
                        critical_agents += 1
                    
                    total_alerts += len(profile.alert_history)
                    unresolved_alerts += len(profile.active_alerts)
                
                self.system_metrics.update({
                    "total_agents": total_agents,
                    "healthy_agents": healthy_agents,
                    "warning_agents": warning_agents,
                    "critical_agents": critical_agents,
                    "total_alerts": total_alerts,
                    "unresolved_alerts": unresolved_alerts
                })
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error updating system metrics: {e}")
                await asyncio.sleep(10)
    
    async def _cleanup_old_data(self) -> None:
        """Clean up old monitoring data"""
        while self._running:
            try:
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                
                for profile in self.agent_profiles.values():
                    # Clean up old response times
                    profile.response_times = profile.response_times[-1000:]
                    
                    # Clean up old alert history
                    profile.alert_history = [
                        alert for alert in profile.alert_history
                        if alert.created_at > cutoff_time
                    ]
                
                await asyncio.sleep(3600)  # Clean up every hour
                
            except Exception as e:
                self.logger.error(f"Error cleaning up old data: {e}")
                await asyncio.sleep(600)
    
    def add_alert_callback(self, callback: Callable) -> None:
        """Add alert callback function"""
        self.alert_callbacks.append(callback)
    
    def remove_alert_callback(self, callback: Callable) -> None:
        """Remove alert callback function"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)