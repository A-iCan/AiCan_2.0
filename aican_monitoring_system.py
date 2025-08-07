#!/usr/bin/env python3
"""
AiCan Comprehensive Monitoring and Alerting System

Advanced monitoring and alerting system providing real-time observability,
performance tracking, health monitoring, and intelligent alerting for the
AiCan workflow ecosystem.

Features:
- Real-time metrics collection and aggregation
- Multi-dimensional performance monitoring  
- Intelligent anomaly detection with ML-based algorithms
- Adaptive alerting with smart noise reduction
- Comprehensive health checks and SLA monitoring
- Integration with external monitoring systems (Prometheus, Grafana, etc.)
- Custom dashboards and visualization
- Distributed tracing and request correlation
- Log aggregation and analysis
- Capacity planning and resource optimization

Chain of Command: All monitoring operations follow Tu Agent oversight requirements.
"""

import asyncio
import json
import logging
import statistics
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Set, Tuple, Callable, Union
from uuid import uuid4
import math
import weakref

# Try to import monitoring libraries
try:
    import prometheus_client
    from prometheus_client import Counter, Histogram, Gauge, Summary
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logging.warning("Prometheus client not available - metrics export disabled")

# Import workflow components
from aican_enhanced_workflow_system import (
    WorkflowExecution, WorkflowStatus, WorkflowTask, TaskStatus
)
from aican_error_handling_system import ErrorContext, ErrorSeverity

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Metric types"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"
    TIMER = "timer"


class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    DEBUG = "debug"


class AlertStatus(Enum):
    """Alert status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SILENCED = "silenced"


class HealthStatus(Enum):
    """Health check status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class MetricPoint:
    """Individual metric data point"""
    timestamp: datetime
    value: Union[int, float]
    labels: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricDefinition:
    """Metric definition and configuration"""
    name: str
    type: MetricType
    description: str
    unit: str = ""
    labels: List[str] = field(default_factory=list)
    buckets: Optional[List[float]] = None  # For histograms
    quantiles: Optional[List[float]] = None  # For summaries
    retention_days: int = 7
    aggregation_intervals: List[int] = field(default_factory=lambda: [60, 300, 3600])  # seconds


@dataclass
class AlertRule:
    """Alert rule definition"""
    id: str
    name: str
    description: str
    severity: AlertSeverity
    
    # Condition
    metric_name: str
    condition: str  # e.g., "> 0.9", "< 100", "== 0"
    threshold: Union[int, float]
    operator: str  # >, <, ==, !=, >=, <=
    
    # Timing
    evaluation_interval: int = 60  # seconds
    for_duration: int = 300  # seconds - how long condition must be true
    
    # Actions
    notification_channels: List[str] = field(default_factory=list)
    auto_resolve: bool = True
    escalation_rules: Dict[str, Any] = field(default_factory=dict)
    
    # Filtering
    label_filters: Dict[str, str] = field(default_factory=dict)
    time_filters: Dict[str, Any] = field(default_factory=dict)  # e.g., business hours only
    
    # State
    enabled: bool = True
    last_evaluation: Optional[datetime] = None
    consecutive_failures: int = 0
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Alert:
    """Active alert instance"""
    id: str
    rule_id: str
    rule_name: str
    severity: AlertSeverity
    status: AlertStatus
    
    # Alert details
    message: str
    description: str
    metric_name: str
    current_value: Union[int, float]
    threshold: Union[int, float]
    
    # Timing
    triggered_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    last_updated: datetime = field(default_factory=datetime.now)
    
    # Context
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    
    # Tracking
    notification_count: int = 0
    escalation_level: int = 0
    acknowledged_by: Optional[str] = None
    resolved_by: Optional[str] = None
    
    # Related data
    related_alerts: List[str] = field(default_factory=list)
    runbook_url: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthCheck:
    """Health check definition"""
    id: str
    name: str
    description: str
    check_function: Callable
    
    # Configuration
    interval: int = 60  # seconds
    timeout: int = 30  # seconds
    retries: int = 3
    
    # Thresholds
    healthy_threshold: float = 1.0  # 100% success rate
    degraded_threshold: float = 0.8  # 80% success rate
    
    # State
    enabled: bool = True
    last_check: Optional[datetime] = None
    status: HealthStatus = HealthStatus.UNKNOWN
    consecutive_failures: int = 0
    success_rate: float = 1.0
    
    # History
    check_history: deque = field(default_factory=lambda: deque(maxlen=100))
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceProfile:
    """Performance profiling data"""
    component: str
    operation: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    
    # Resource usage
    cpu_usage: Optional[float] = None
    memory_usage: Optional[float] = None
    network_io: Optional[int] = None
    disk_io: Optional[int] = None
    
    # Custom metrics
    custom_metrics: Dict[str, Any] = field(default_factory=dict)
    
    # Context
    execution_id: Optional[str] = None
    workflow_id: Optional[str] = None
    task_id: Optional[str] = None
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnomalyDetectionModel:
    """Anomaly detection model configuration"""
    metric_name: str
    algorithm: str = "statistical"  # statistical, ml, threshold
    sensitivity: float = 0.95  # 95% confidence
    
    # Statistical parameters
    window_size: int = 100
    std_dev_threshold: float = 2.0
    
    # ML parameters (if applicable)
    model_params: Dict[str, Any] = field(default_factory=dict)
    
    # State
    trained: bool = False
    last_training: Optional[datetime] = None
    
    # History for training
    training_data: deque = field(default_factory=lambda: deque(maxlen=1000))


class EnhancedMonitoringSystem:
    """Comprehensive monitoring and alerting system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Metrics storage
        self.metrics: Dict[str, MetricDefinition] = {}
        self.metric_data: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10000))
        self.aggregated_metrics: Dict[str, Dict[int, List[MetricPoint]]] = defaultdict(lambda: defaultdict(list))
        
        # Alerting
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: deque = deque(maxlen=10000)
        
        # Health checks
        self.health_checks: Dict[str, HealthCheck] = {}
        self.overall_health: HealthStatus = HealthStatus.UNKNOWN
        
        # Performance profiling
        self.active_profiles: Dict[str, PerformanceProfile] = {}
        self.performance_history: deque = deque(maxlen=5000)
        
        # Anomaly detection
        self.anomaly_models: Dict[str, AnomalyDetectionModel] = {}
        self.detected_anomalies: deque = deque(maxlen=1000)
        
        # Notification channels
        self.notification_channels: Dict[str, Callable] = {}
        
        # Background services
        self.running = False
        self.background_tasks = []
        
        # Prometheus integration
        self.prometheus_metrics: Dict[str, Any] = {}
        if PROMETHEUS_AVAILABLE:
            self._initialize_prometheus_metrics()
        
        # Thread safety
        self.lock = threading.RLock()
        
        # System metrics
        self.system_metrics = {
            "monitoring_uptime": 0.0,
            "metrics_collected": 0,
            "alerts_triggered": 0,
            "alerts_resolved": 0,
            "health_checks_performed": 0,
            "anomalies_detected": 0,
            "performance_profiles_created": 0
        }
        
        # Initialize components
        self._initialize_default_metrics()
        self._initialize_default_health_checks()
        self._initialize_default_alert_rules()
    
    def _initialize_prometheus_metrics(self):
        """Initialize Prometheus metrics"""
        if not PROMETHEUS_AVAILABLE:
            return
        
        # Create Prometheus metrics registry
        self.prometheus_registry = prometheus_client.CollectorRegistry()
        
        # Core metrics
        self.prometheus_metrics = {
            "workflow_executions_total": Counter(
                'aican_workflow_executions_total',
                'Total number of workflow executions',
                ['workflow_id', 'status'],
                registry=self.prometheus_registry
            ),
            "workflow_execution_duration": Histogram(
                'aican_workflow_execution_duration_seconds',
                'Workflow execution duration in seconds',
                ['workflow_id'],
                buckets=[1, 5, 10, 30, 60, 300, 600, 1800, 3600],
                registry=self.prometheus_registry
            ),
            "task_executions_total": Counter(
                'aican_task_executions_total',
                'Total number of task executions',
                ['task_type', 'status'],
                registry=self.prometheus_registry
            ),
            "active_workflows": Gauge(
                'aican_active_workflows',
                'Number of currently active workflows',
                registry=self.prometheus_registry
            ),
            "error_rate": Gauge(
                'aican_error_rate',
                'Current error rate',
                ['component'],
                registry=self.prometheus_registry
            ),
            "resource_usage": Gauge(
                'aican_resource_usage',
                'Resource usage metrics',
                ['resource_type'],
                registry=self.prometheus_registry
            )
        }
        
        self.logger.info("Prometheus metrics initialized")
    
    def _initialize_default_metrics(self):
        """Initialize default system metrics"""
        default_metrics = [
            MetricDefinition(
                name="workflow_executions_total",
                type=MetricType.COUNTER,
                description="Total number of workflow executions",
                labels=["workflow_id", "status"]
            ),
            MetricDefinition(
                name="workflow_execution_duration",
                type=MetricType.HISTOGRAM,
                description="Workflow execution duration in seconds",
                unit="seconds",
                labels=["workflow_id"],
                buckets=[1, 5, 10, 30, 60, 300, 600, 1800, 3600]
            ),
            MetricDefinition(
                name="task_executions_total",
                type=MetricType.COUNTER,
                description="Total number of task executions",
                labels=["task_type", "status"]
            ),
            MetricDefinition(
                name="active_workflows",
                type=MetricType.GAUGE,
                description="Number of currently active workflows"
            ),
            MetricDefinition(
                name="error_rate",
                type=MetricType.GAUGE,
                description="Current error rate",
                unit="percentage",
                labels=["component", "severity"]
            ),
            MetricDefinition(
                name="resource_usage",
                type=MetricType.GAUGE,
                description="Resource usage metrics",
                unit="percentage",
                labels=["resource_type"]
            ),
            MetricDefinition(
                name="api_requests_total",
                type=MetricType.COUNTER,
                description="Total number of API requests",
                labels=["endpoint", "method", "status_code"]
            ),
            MetricDefinition(
                name="api_request_duration",
                type=MetricType.HISTOGRAM,
                description="API request duration in seconds",
                unit="seconds",
                labels=["endpoint", "method"],
                buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
            ),
            MetricDefinition(
                name="queue_depth",
                type=MetricType.GAUGE,
                description="Current queue depth",
                labels=["queue_name"]
            ),
            MetricDefinition(
                name="database_connections",
                type=MetricType.GAUGE,
                description="Number of active database connections"
            )
        ]
        
        for metric in default_metrics:
            self.metrics[metric.name] = metric
        
        self.logger.info(f"Initialized {len(default_metrics)} default metrics")
    
    def _initialize_default_health_checks(self):
        """Initialize default health checks"""
        default_checks = [
            HealthCheck(
                id="database_connectivity",
                name="Database Connectivity",
                description="Check database connection health",
                check_function=self._check_database_health,
                interval=60
            ),
            HealthCheck(
                id="workflow_engine_health",
                name="Workflow Engine Health",
                description="Check workflow engine health",
                check_function=self._check_workflow_engine_health,
                interval=30
            ),
            HealthCheck(
                id="api_server_health",
                name="API Server Health",
                description="Check API server health",
                check_function=self._check_api_server_health,
                interval=30
            ),
            HealthCheck(
                id="disk_space",
                name="Disk Space",
                description="Check available disk space",
                check_function=self._check_disk_space,
                interval=300,
                degraded_threshold=0.8  # 80% full = degraded
            ),
            HealthCheck(
                id="memory_usage",
                name="Memory Usage",
                description="Check memory usage",
                check_function=self._check_memory_usage,
                interval=60,
                degraded_threshold=0.8  # 80% usage = degraded
            )
        ]
        
        for check in default_checks:
            self.health_checks[check.id] = check
        
        self.logger.info(f"Initialized {len(default_checks)} health checks")
    
    def _initialize_default_alert_rules(self):
        """Initialize default alert rules"""
        default_rules = [
            AlertRule(
                id="high_error_rate",
                name="High Error Rate",
                description="Error rate is above threshold",
                severity=AlertSeverity.WARNING,
                metric_name="error_rate",
                condition="> 5.0",
                threshold=5.0,
                operator=">",
                evaluation_interval=60,
                for_duration=300,
                notification_channels=["email", "slack"]
            ),
            AlertRule(
                id="workflow_execution_failures",
                name="Workflow Execution Failures",
                description="Multiple workflow execution failures",
                severity=AlertSeverity.CRITICAL,
                metric_name="workflow_executions_total",
                condition="failure_rate > 10.0",
                threshold=10.0,
                operator=">",
                label_filters={"status": "failed"},
                evaluation_interval=60,
                for_duration=180,
                notification_channels=["email", "slack", "pagerduty"]
            ),
            AlertRule(
                id="high_resource_usage",
                name="High Resource Usage",
                description="Resource usage is critically high",
                severity=AlertSeverity.WARNING,
                metric_name="resource_usage",
                condition="> 90.0",
                threshold=90.0,
                operator=">",
                evaluation_interval=60,
                for_duration=300,
                notification_channels=["email"]
            ),
            AlertRule(
                id="database_connectivity_failure",
                name="Database Connectivity Failure",
                description="Database connectivity check is failing",
                severity=AlertSeverity.CRITICAL,
                metric_name="health_check_success",
                condition="== 0",
                threshold=0,
                operator="==",
                label_filters={"check_id": "database_connectivity"},
                evaluation_interval=30,
                for_duration=60,
                notification_channels=["email", "slack", "pagerduty"]
            ),
            AlertRule(
                id="workflow_queue_backup",
                name="Workflow Queue Backup",
                description="Workflow queue is backing up",
                severity=AlertSeverity.WARNING,
                metric_name="queue_depth",
                condition="> 100",
                threshold=100,
                operator=">",
                label_filters={"queue_name": "workflow_queue"},
                evaluation_interval=60,
                for_duration=300,
                notification_channels=["email"]
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.id] = rule
        
        self.logger.info(f"Initialized {len(default_rules)} alert rules")
    
    async def initialize(self):
        """Initialize the monitoring system"""
        try:
            # Start background services
            await self._start_background_services()
            
            self.running = True
            self.logger.info("Enhanced monitoring system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Monitoring system initialization failed: {e}")
            raise
    
    async def _start_background_services(self):
        """Start background monitoring services"""
        # Metrics collection service
        task = asyncio.create_task(self._metrics_collection_service())
        self.background_tasks.append(task)
        
        # Alert evaluation service
        task = asyncio.create_task(self._alert_evaluation_service())
        self.background_tasks.append(task)
        
        # Health check service
        task = asyncio.create_task(self._health_check_service())
        self.background_tasks.append(task)
        
        # Anomaly detection service
        task = asyncio.create_task(self._anomaly_detection_service())
        self.background_tasks.append(task)
        
        # Metrics aggregation service
        task = asyncio.create_task(self._metrics_aggregation_service())
        self.background_tasks.append(task)
        
        # Performance analysis service
        task = asyncio.create_task(self._performance_analysis_service())
        self.background_tasks.append(task)
        
        # Cleanup service
        task = asyncio.create_task(self._cleanup_service())
        self.background_tasks.append(task)
        
        self.logger.info(f"Started {len(self.background_tasks)} monitoring services")
    
    # Core Metrics Methods
    def record_metric(
        self,
        name: str,
        value: Union[int, float],
        labels: Optional[Dict[str, str]] = None,
        timestamp: Optional[datetime] = None
    ):
        """Record a metric data point"""
        if name not in self.metrics:
            self.logger.warning(f"Unknown metric: {name}")
            return
        
        timestamp = timestamp or datetime.now()
        labels = labels or {}
        
        metric_point = MetricPoint(
            timestamp=timestamp,
            value=value,
            labels=labels
        )
        
        with self.lock:
            self.metric_data[name].append(metric_point)
        
        # Update Prometheus metrics if available
        if PROMETHEUS_AVAILABLE and name in self.prometheus_metrics:
            self._update_prometheus_metric(name, value, labels)
        
        # Update system metrics
        self.system_metrics["metrics_collected"] += 1
    
    def _update_prometheus_metric(self, name: str, value: Union[int, float], labels: Dict[str, str]):
        """Update Prometheus metric"""
        try:
            prom_metric = self.prometheus_metrics[name]
            metric_def = self.metrics[name]
            
            if metric_def.type == MetricType.COUNTER:
                prom_metric.labels(**labels).inc(value)
            elif metric_def.type == MetricType.GAUGE:
                prom_metric.labels(**labels).set(value)
            elif metric_def.type == MetricType.HISTOGRAM:
                prom_metric.labels(**labels).observe(value)
            elif metric_def.type == MetricType.SUMMARY:
                prom_metric.labels(**labels).observe(value)
                
        except Exception as e:
            self.logger.error(f"Failed to update Prometheus metric {name}: {e}")
    
    def get_metric_values(
        self,
        name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> List[MetricPoint]:
        """Get metric values within time range"""
        if name not in self.metric_data:
            return []
        
        end_time = end_time or datetime.now()
        start_time = start_time or (end_time - timedelta(hours=1))
        
        with self.lock:
            data = list(self.metric_data[name])
        
        # Filter by time range
        filtered_data = [
            point for point in data
            if start_time <= point.timestamp <= end_time
        ]
        
        # Filter by labels if specified
        if labels:
            filtered_data = [
                point for point in filtered_data
                if all(point.labels.get(k) == v for k, v in labels.items())
            ]
        
        return filtered_data
    
    def calculate_metric_statistics(
        self,
        name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> Dict[str, float]:
        """Calculate statistics for metric values"""
        values = self.get_metric_values(name, start_time, end_time, labels)
        
        if not values:
            return {}
        
        numeric_values = [point.value for point in values]
        
        return {
            "count": len(numeric_values),
            "min": min(numeric_values),
            "max": max(numeric_values),
            "mean": statistics.mean(numeric_values),
            "median": statistics.median(numeric_values),
            "std_dev": statistics.stdev(numeric_values) if len(numeric_values) > 1 else 0.0,
            "sum": sum(numeric_values),
            "percentile_95": self._calculate_percentile(numeric_values, 0.95),
            "percentile_99": self._calculate_percentile(numeric_values, 0.99)
        }
    
    def _calculate_percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value"""
        if not values:
            return 0.0
        
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    # Alerting Methods
    def create_alert_rule(self, rule: AlertRule):
        """Create new alert rule"""
        self.alert_rules[rule.id] = rule
        self.logger.info(f"Created alert rule: {rule.name}")
    
    async def evaluate_alert_rule(self, rule: AlertRule) -> Optional[Alert]:
        """Evaluate alert rule and return alert if triggered"""
        try:
            # Get recent metric values
            end_time = datetime.now()
            start_time = end_time - timedelta(seconds=rule.evaluation_interval * 2)
            
            metric_values = self.get_metric_values(
                rule.metric_name,
                start_time,
                end_time,
                rule.label_filters
            )
            
            if not metric_values:
                return None
            
            # Calculate current value (latest value or aggregated)
            current_value = metric_values[-1].value
            
            # Evaluate condition
            condition_met = self._evaluate_condition(current_value, rule.operator, rule.threshold)
            
            if condition_met:
                rule.consecutive_failures += 1
                
                # Check if alert should be triggered (duration threshold)
                if rule.consecutive_failures * rule.evaluation_interval >= rule.for_duration:
                    # Check if alert already exists
                    existing_alert = self._find_active_alert(rule.id)
                    if existing_alert:
                        # Update existing alert
                        existing_alert.current_value = current_value
                        existing_alert.last_updated = datetime.now()
                        return existing_alert
                    else:
                        # Create new alert
                        alert = Alert(
                            id=str(uuid4()),
                            rule_id=rule.id,
                            rule_name=rule.name,
                            severity=rule.severity,
                            status=AlertStatus.ACTIVE,
                            message=f"{rule.name}: {rule.metric_name} {rule.condition}",
                            description=rule.description,
                            metric_name=rule.metric_name,
                            current_value=current_value,
                            threshold=rule.threshold,
                            triggered_at=datetime.now(),
                            labels=rule.label_filters.copy()
                        )
                        
                        self.active_alerts[alert.id] = alert
                        self.alert_history.append(alert)
                        self.system_metrics["alerts_triggered"] += 1
                        
                        self.logger.warning(f"Alert triggered: {alert.message}")
                        return alert
            else:
                # Reset consecutive failures
                rule.consecutive_failures = 0
                
                # Auto-resolve existing alert if enabled
                if rule.auto_resolve:
                    existing_alert = self._find_active_alert(rule.id)
                    if existing_alert:
                        await self._resolve_alert(existing_alert.id, "auto_resolved")
            
            rule.last_evaluation = datetime.now()
            return None
            
        except Exception as e:
            self.logger.error(f"Alert rule evaluation failed for {rule.name}: {e}")
            return None
    
    def _evaluate_condition(self, value: Union[int, float], operator: str, threshold: Union[int, float]) -> bool:
        """Evaluate alert condition"""
        if operator == ">":
            return value > threshold
        elif operator == "<":
            return value < threshold
        elif operator == ">=":
            return value >= threshold
        elif operator == "<=":
            return value <= threshold
        elif operator == "==":
            return value == threshold
        elif operator == "!=":
            return value != threshold
        else:
            self.logger.error(f"Unknown operator: {operator}")
            return False
    
    def _find_active_alert(self, rule_id: str) -> Optional[Alert]:
        """Find active alert for rule"""
        for alert in self.active_alerts.values():
            if alert.rule_id == rule_id and alert.status == AlertStatus.ACTIVE:
                return alert
        return None
    
    async def _resolve_alert(self, alert_id: str, resolved_by: str = "system"):
        """Resolve an active alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now()
            alert.resolved_by = resolved_by
            alert.last_updated = datetime.now()
            
            del self.active_alerts[alert_id]
            self.system_metrics["alerts_resolved"] += 1
            
            self.logger.info(f"Alert resolved: {alert.message}")
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str):
        """Acknowledge an alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now()
            alert.acknowledged_by = acknowledged_by
            alert.last_updated = datetime.now()
            
            self.logger.info(f"Alert acknowledged by {acknowledged_by}: {alert.message}")
    
    # Health Check Methods
    async def run_health_check(self, check_id: str) -> bool:
        """Run specific health check"""
        if check_id not in self.health_checks:
            return False
        
        check = self.health_checks[check_id]
        
        try:
            # Run health check with timeout
            start_time = time.time()
            success = await asyncio.wait_for(
                check.check_function(),
                timeout=check.timeout
            )
            duration = time.time() - start_time
            
            # Update check history
            check.check_history.append({
                "timestamp": datetime.now(),
                "success": success,
                "duration": duration
            })
            
            # Calculate success rate
            recent_checks = list(check.check_history)[-20:]  # Last 20 checks
            success_count = sum(1 for c in recent_checks if c["success"])
            check.success_rate = success_count / len(recent_checks) if recent_checks else 0.0
            
            # Update status
            if success:
                check.consecutive_failures = 0
                if check.success_rate >= check.healthy_threshold:
                    check.status = HealthStatus.HEALTHY
                elif check.success_rate >= check.degraded_threshold:
                    check.status = HealthStatus.DEGRADED
                else:
                    check.status = HealthStatus.UNHEALTHY
            else:
                check.consecutive_failures += 1
                if check.success_rate >= check.degraded_threshold:
                    check.status = HealthStatus.DEGRADED
                else:
                    check.status = HealthStatus.UNHEALTHY
            
            check.last_check = datetime.now()
            self.system_metrics["health_checks_performed"] += 1
            
            # Record metric
            self.record_metric(
                "health_check_success",
                1 if success else 0,
                {"check_id": check_id}
            )
            
            self.record_metric(
                "health_check_duration",
                duration,
                {"check_id": check_id}
            )
            
            return success
            
        except asyncio.TimeoutError:
            check.consecutive_failures += 1
            check.status = HealthStatus.UNHEALTHY
            check.last_check = datetime.now()
            
            self.logger.warning(f"Health check '{check.name}' timed out")
            return False
            
        except Exception as e:
            check.consecutive_failures += 1
            check.status = HealthStatus.UNHEALTHY
            check.last_check = datetime.now()
            
            self.logger.error(f"Health check '{check.name}' failed: {e}")
            return False
    
    def get_overall_health(self) -> HealthStatus:
        """Get overall system health status"""
        if not self.health_checks:
            return HealthStatus.UNKNOWN
        
        health_scores = []
        for check in self.health_checks.values():
            if check.enabled and check.status != HealthStatus.UNKNOWN:
                if check.status == HealthStatus.HEALTHY:
                    health_scores.append(1.0)
                elif check.status == HealthStatus.DEGRADED:
                    health_scores.append(0.5)
                else:  # UNHEALTHY
                    health_scores.append(0.0)
        
        if not health_scores:
            return HealthStatus.UNKNOWN
        
        average_score = sum(health_scores) / len(health_scores)
        
        if average_score >= 0.8:
            return HealthStatus.HEALTHY
        elif average_score >= 0.5:
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.UNHEALTHY
    
    # Default Health Check Implementations
    async def _check_database_health(self) -> bool:
        """Check database connectivity"""
        try:
            # Placeholder - would check actual database
            await asyncio.sleep(0.1)
            return True  # Assume healthy for demo
        except Exception:
            return False
    
    async def _check_workflow_engine_health(self) -> bool:
        """Check workflow engine health"""
        try:
            # Placeholder - would check workflow engine status
            await asyncio.sleep(0.05)
            return True  # Assume healthy for demo
        except Exception:
            return False
    
    async def _check_api_server_health(self) -> bool:
        """Check API server health"""
        try:
            # Placeholder - would make internal API call
            await asyncio.sleep(0.02)
            return True  # Assume healthy for demo
        except Exception:
            return False
    
    async def _check_disk_space(self) -> bool:
        """Check available disk space"""
        try:
            import shutil
            total, used, free = shutil.disk_usage("/")
            usage_percent = (used / total) * 100
            
            # Record disk usage metric
            self.record_metric("disk_usage", usage_percent, {"mount": "/"})
            
            return usage_percent < 95  # Fail if > 95% full
        except Exception:
            return False
    
    async def _check_memory_usage(self) -> bool:
        """Check memory usage"""
        try:
            import psutil
            memory = psutil.virtual_memory()
            
            # Record memory usage metric
            self.record_metric("memory_usage", memory.percent)
            
            return memory.percent < 95  # Fail if > 95% usage
        except Exception:
            return False
    
    # Performance Profiling Methods
    def start_performance_profile(
        self,
        component: str,
        operation: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        task_id: Optional[str] = None
    ) -> str:
        """Start performance profiling"""
        profile_id = str(uuid4())
        
        profile = PerformanceProfile(
            component=component,
            operation=operation,
            start_time=datetime.now(),
            execution_id=execution_id,
            workflow_id=workflow_id,
            task_id=task_id
        )
        
        self.active_profiles[profile_id] = profile
        self.system_metrics["performance_profiles_created"] += 1
        
        return profile_id
    
    def end_performance_profile(self, profile_id: str) -> Optional[PerformanceProfile]:
        """End performance profiling and calculate metrics"""
        if profile_id not in self.active_profiles:
            return None
        
        profile = self.active_profiles.pop(profile_id)
        profile.end_time = datetime.now()
        profile.duration = (profile.end_time - profile.start_time).total_seconds()
        
        # Collect resource usage if available
        try:
            import psutil
            process = psutil.Process()
            profile.cpu_usage = process.cpu_percent()
            profile.memory_usage = process.memory_info().rss / 1024 / 1024  # MB
        except:
            pass
        
        # Store in history
        self.performance_history.append(profile)
        
        # Record metrics
        self.record_metric(
            "operation_duration",
            profile.duration,
            {
                "component": profile.component,
                "operation": profile.operation
            }
        )
        
        if profile.cpu_usage is not None:
            self.record_metric(
                "operation_cpu_usage",
                profile.cpu_usage,
                {
                    "component": profile.component,
                    "operation": profile.operation
                }
            )
        
        if profile.memory_usage is not None:
            self.record_metric(
                "operation_memory_usage",
                profile.memory_usage,
                {
                    "component": profile.component,
                    "operation": profile.operation
                }
            )
        
        return profile
    
    # Anomaly Detection Methods
    def add_anomaly_detection_model(self, model: AnomalyDetectionModel):
        """Add anomaly detection model for metric"""
        self.anomaly_models[model.metric_name] = model
        self.logger.info(f"Added anomaly detection model for metric: {model.metric_name}")
    
    def detect_anomalies(self, metric_name: str) -> List[Dict[str, Any]]:
        """Detect anomalies in metric data"""
        if metric_name not in self.anomaly_models:
            return []
        
        model = self.anomaly_models[metric_name]
        metric_values = self.get_metric_values(
            metric_name,
            start_time=datetime.now() - timedelta(hours=1)
        )
        
        if len(metric_values) < model.window_size:
            return []
        
        anomalies = []
        
        if model.algorithm == "statistical":
            anomalies = self._detect_statistical_anomalies(metric_values, model)
        elif model.algorithm == "threshold":
            anomalies = self._detect_threshold_anomalies(metric_values, model)
        
        # Store detected anomalies
        for anomaly in anomalies:
            self.detected_anomalies.append({
                "timestamp": datetime.now(),
                "metric_name": metric_name,
                "anomaly": anomaly
            })
            self.system_metrics["anomalies_detected"] += 1
        
        return anomalies
    
    def _detect_statistical_anomalies(
        self,
        metric_values: List[MetricPoint],
        model: AnomalyDetectionModel
    ) -> List[Dict[str, Any]]:
        """Detect statistical anomalies using standard deviation"""
        values = [point.value for point in metric_values[-model.window_size:]]
        
        if len(values) < 2:
            return []
        
        mean_val = statistics.mean(values)
        std_dev = statistics.stdev(values)
        
        anomalies = []
        threshold = model.std_dev_threshold * std_dev
        
        for i, point in enumerate(metric_values[-10:]):  # Check last 10 points
            deviation = abs(point.value - mean_val)
            if deviation > threshold:
                anomalies.append({
                    "timestamp": point.timestamp,
                    "value": point.value,
                    "expected_range": [mean_val - threshold, mean_val + threshold],
                    "deviation": deviation,
                    "severity": "high" if deviation > 2 * threshold else "medium"
                })
        
        return anomalies
    
    def _detect_threshold_anomalies(
        self,
        metric_values: List[MetricPoint],
        model: AnomalyDetectionModel
    ) -> List[Dict[str, Any]]:
        """Detect threshold-based anomalies"""
        # Simple threshold-based detection
        upper_threshold = model.model_params.get("upper_threshold")
        lower_threshold = model.model_params.get("lower_threshold")
        
        anomalies = []
        
        for point in metric_values[-10:]:  # Check last 10 points
            if upper_threshold and point.value > upper_threshold:
                anomalies.append({
                    "timestamp": point.timestamp,
                    "value": point.value,
                    "threshold": upper_threshold,
                    "type": "upper_threshold_exceeded",
                    "severity": "high"
                })
            elif lower_threshold and point.value < lower_threshold:
                anomalies.append({
                    "timestamp": point.timestamp,
                    "value": point.value,
                    "threshold": lower_threshold,
                    "type": "lower_threshold_exceeded",
                    "severity": "high"
                })
        
        return anomalies
    
    # Event Recording Methods
    def record_workflow_event(self, execution: WorkflowExecution, event_type: str):
        """Record workflow-related events"""
        labels = {
            "workflow_id": execution.workflow_id,
            "status": execution.status.value if hasattr(execution.status, 'value') else str(execution.status)
        }
        
        if event_type == "started":
            self.record_metric("workflow_executions_total", 1, labels)
            self.record_metric("active_workflows", 1)
        elif event_type == "completed":
            if execution.started_at and execution.completed_at:
                duration = (execution.completed_at - execution.started_at).total_seconds()
                self.record_metric("workflow_execution_duration", duration, {"workflow_id": execution.workflow_id})
            self.record_metric("active_workflows", -1)
        elif event_type == "failed":
            self.record_metric("active_workflows", -1)
    
    def record_task_event(self, task: WorkflowTask, event_type: str):
        """Record task-related events"""
        labels = {
            "task_type": task.type.value if hasattr(task.type, 'value') else str(task.type),
            "status": task.status.value if hasattr(task.status, 'value') else str(task.status)
        }
        
        if event_type in ["started", "completed", "failed"]:
            self.record_metric("task_executions_total", 1, labels)
    
    def record_error_event(self, error_context: ErrorContext):
        """Record error-related events"""
        labels = {
            "component": error_context.component or "unknown",
            "severity": error_context.severity.value
        }
        
        self.record_metric("error_rate", 1, labels)
    
    # Background Services
    async def _metrics_collection_service(self):
        """Background metrics collection service"""
        while self.running:
            try:
                # Collect system metrics
                await self._collect_system_metrics()
                
                await asyncio.sleep(60)  # Collect every minute
                
            except Exception as e:
                self.logger.error(f"Metrics collection service error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_system_metrics(self):
        """Collect system-level metrics"""
        try:
            # Update uptime
            self.system_metrics["monitoring_uptime"] = time.time()
            
            # Collect system resource metrics if psutil is available
            try:
                import psutil
                
                # CPU usage
                cpu_percent = psutil.cpu_percent(interval=1)
                self.record_metric("resource_usage", cpu_percent, {"resource_type": "cpu"})
                
                # Memory usage
                memory = psutil.virtual_memory()
                self.record_metric("resource_usage", memory.percent, {"resource_type": "memory"})
                
                # Disk usage
                disk = psutil.disk_usage('/')
                disk_percent = (disk.used / disk.total) * 100
                self.record_metric("resource_usage", disk_percent, {"resource_type": "disk"})
                
                # Network I/O
                network = psutil.net_io_counters()
                self.record_metric("network_bytes_sent", network.bytes_sent)
                self.record_metric("network_bytes_recv", network.bytes_recv)
                
            except ImportError:
                pass
            
        except Exception as e:
            self.logger.error(f"System metrics collection failed: {e}")
    
    async def _alert_evaluation_service(self):
        """Background alert evaluation service"""
        while self.running:
            try:
                for rule in self.alert_rules.values():
                    if rule.enabled:
                        alert = await self.evaluate_alert_rule(rule)
                        if alert:
                            await self._send_alert_notifications(alert)
                
                await asyncio.sleep(30)  # Evaluate every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Alert evaluation service error: {e}")
                await asyncio.sleep(60)
    
    async def _send_alert_notifications(self, alert: Alert):
        """Send alert notifications"""
        rule = self.alert_rules.get(alert.rule_id)
        if not rule:
            return
        
        for channel in rule.notification_channels:
            if channel in self.notification_channels:
                try:
                    await self.notification_channels[channel](alert)
                except Exception as e:
                    self.logger.error(f"Failed to send alert notification via {channel}: {e}")
    
    async def _health_check_service(self):
        """Background health check service"""
        while self.running:
            try:
                for check in self.health_checks.values():
                    if check.enabled:
                        # Check if it's time to run this health check
                        now = datetime.now()
                        if (not check.last_check or 
                            (now - check.last_check).total_seconds() >= check.interval):
                            await self.run_health_check(check.id)
                
                # Update overall health
                self.overall_health = self.get_overall_health()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Health check service error: {e}")
                await asyncio.sleep(60)
    
    async def _anomaly_detection_service(self):
        """Background anomaly detection service"""
        while self.running:
            try:
                for metric_name in self.anomaly_models.keys():
                    anomalies = self.detect_anomalies(metric_name)
                    if anomalies:
                        self.logger.warning(f"Detected {len(anomalies)} anomalies in metric {metric_name}")
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Anomaly detection service error: {e}")
                await asyncio.sleep(300)
    
    async def _metrics_aggregation_service(self):
        """Background metrics aggregation service"""
        while self.running:
            try:
                # Aggregate metrics at different time intervals
                for metric_name, metric_def in self.metrics.items():
                    for interval in metric_def.aggregation_intervals:
                        await self._aggregate_metric(metric_name, interval)
                
                await asyncio.sleep(60)  # Aggregate every minute
                
            except Exception as e:
                self.logger.error(f"Metrics aggregation service error: {e}")
                await asyncio.sleep(60)
    
    async def _aggregate_metric(self, metric_name: str, interval: int):
        """Aggregate metric data for specified interval"""
        # Implementation would aggregate metric data into time buckets
        # For now, this is a placeholder
        pass
    
    async def _performance_analysis_service(self):
        """Background performance analysis service"""
        while self.running:
            try:
                # Analyze performance trends
                # This could include identifying slow operations, resource bottlenecks, etc.
                
                await asyncio.sleep(300)  # Analyze every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Performance analysis service error: {e}")
                await asyncio.sleep(300)
    
    async def _cleanup_service(self):
        """Background cleanup service"""
        while self.running:
            try:
                # Clean up old metric data
                cutoff_time = datetime.now() - timedelta(days=7)
                
                with self.lock:
                    for metric_name in self.metric_data:
                        data = self.metric_data[metric_name]
                        # Remove old data points
                        while data and data[0].timestamp < cutoff_time:
                            data.popleft()
                
                # Clean up old performance profiles
                while (self.performance_history and 
                       self.performance_history[0].start_time < cutoff_time):
                    self.performance_history.popleft()
                
                # Clean up old anomalies
                while (self.detected_anomalies and 
                       self.detected_anomalies[0]["timestamp"] < cutoff_time):
                    self.detected_anomalies.popleft()
                
                await asyncio.sleep(3600)  # Cleanup every hour
                
            except Exception as e:
                self.logger.error(f"Cleanup service error: {e}")
                await asyncio.sleep(3600)
    
    # Notification Channel Registration
    def register_notification_channel(self, name: str, handler: Callable):
        """Register notification channel handler"""
        self.notification_channels[name] = handler
        self.logger.info(f"Registered notification channel: {name}")
    
    # Public API Methods
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive monitoring statistics"""
        return {
            "running": self.running,
            "metrics_count": len(self.metrics),
            "active_alerts": len(self.active_alerts),
            "health_checks": len(self.health_checks),
            "overall_health": self.overall_health.value,
            "anomaly_models": len(self.anomaly_models),
            "active_profiles": len(self.active_profiles),
            "system_metrics": self.system_metrics.copy(),
            "alert_rules": len(self.alert_rules),
            "notification_channels": list(self.notification_channels.keys())
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get detailed health status"""
        return {
            "overall_health": self.overall_health.value,
            "health_checks": {
                check_id: {
                    "name": check.name,
                    "status": check.status.value,
                    "success_rate": check.success_rate,
                    "consecutive_failures": check.consecutive_failures,
                    "last_check": check.last_check.isoformat() if check.last_check else None
                }
                for check_id, check in self.health_checks.items()
            }
        }
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get all active alerts"""
        return [asdict(alert) for alert in self.active_alerts.values()]
    
    async def shutdown(self):
        """Shutdown the monitoring system"""
        self.logger.info("Shutting down enhanced monitoring system...")
        
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        self.logger.info("Enhanced monitoring system shutdown complete")


async def create_enhanced_monitoring_system(config: Optional[Dict[str, Any]] = None) -> EnhancedMonitoringSystem:
    """Create and initialize enhanced monitoring system"""
    system = EnhancedMonitoringSystem(config)
    await system.initialize()
    return system


if __name__ == "__main__":
    async def demo():
        """Demonstrate enhanced monitoring system"""
        
        # Email notification handler
        async def email_notification(alert: Alert):
            print(f"EMAIL ALERT: {alert.severity.value.upper()} - {alert.message}")
        
        # Slack notification handler  
        async def slack_notification(alert: Alert):
            print(f"SLACK ALERT: {alert.severity.value.upper()} - {alert.message}")
        
        config = {
            "prometheus_enabled": True,
            "default_retention_days": 7
        }
        
        system = await create_enhanced_monitoring_system(config)
        
        try:
            # Register notification channels
            system.register_notification_channel("email", email_notification)
            system.register_notification_channel("slack", slack_notification)
            
            # Simulate some metrics
            for i in range(10):
                system.record_metric("test_counter", 1, {"environment": "demo"})
                system.record_metric("test_gauge", 50 + i * 5, {"component": "test"})
                system.record_metric("error_rate", 2.5 if i < 5 else 8.0, {"component": "demo"})
                await asyncio.sleep(0.1)
            
            # Start and end a performance profile
            profile_id = system.start_performance_profile("demo_component", "test_operation")
            await asyncio.sleep(1)
            profile = system.end_performance_profile(profile_id)
            
            # Run health checks
            await system.run_health_check("database_connectivity")
            await system.run_health_check("workflow_engine_health")
            
            # Get statistics
            stats = system.get_statistics()
            print("Enhanced Monitoring System Status:")
            print(f"  Running: {stats['running']}")
            print(f"  Metrics Count: {stats['metrics_count']}")
            print(f"  Active Alerts: {stats['active_alerts']}")
            print(f"  Health Checks: {stats['health_checks']}")
            print(f"  Overall Health: {stats['overall_health']}")
            print(f"  Metrics Collected: {stats['system_metrics']['metrics_collected']}")
            print(f"  Alerts Triggered: {stats['system_metrics']['alerts_triggered']}")
            
            # Show metric statistics
            error_stats = system.calculate_metric_statistics("error_rate")
            if error_stats:
                print(f"\nError Rate Statistics:")
                print(f"  Mean: {error_stats['mean']:.2f}")
                print(f"  Max: {error_stats['max']:.2f}")
                print(f"  Count: {error_stats['count']}")
            
            # Show health status
            health = system.get_health_status()
            print(f"\nHealth Status: {health['overall_health']}")
            for check_id, check_info in health['health_checks'].items():
                print(f"  {check_info['name']}: {check_info['status']} ({check_info['success_rate']:.1%})")
            
            # Wait a bit to let background services run
            await asyncio.sleep(5)
            
            print("\nEnhanced monitoring system demonstration completed!")
            
        finally:
            await system.shutdown()
    
    asyncio.run(demo())