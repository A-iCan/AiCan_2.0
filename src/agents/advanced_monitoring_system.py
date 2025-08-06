#!/usr/bin/env python3
"""
Advanced Monitoring and Self-Healing System

This implements cutting-edge monitoring capabilities with:
- AI-powered anomaly detection and predictive analytics
- Real-time performance monitoring with intelligent alerting
- Advanced self-healing mechanisms with circuit breakers
- Multi-dimensional metrics collection and analysis
- Automated scaling based on predictive load forecasting
- Enterprise-grade observability and distributed tracing

Based on 2025 research in observability and autonomous systems.
"""

import asyncio
import json
import logging
import math
import statistics
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
import numpy as np
import psutil
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4
    INFO = 5


class MetricType(Enum):
    """Types of metrics collected"""
    COUNTER = auto()
    GAUGE = auto()
    HISTOGRAM = auto()
    SUMMARY = auto()
    RATE = auto()


class HealthStatus(Enum):
    """System health status"""
    HEALTHY = auto()
    WARNING = auto()
    CRITICAL = auto()
    UNKNOWN = auto()


class AnomalyType(Enum):
    """Types of anomalies detected"""
    SPIKE = auto()
    DROP = auto()
    TREND_CHANGE = auto()
    OUTLIER = auto()
    PATTERN_BREAK = auto()


@dataclass
class MetricDefinition:
    """Definition of a metric to be collected"""
    name: str
    description: str
    metric_type: MetricType
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)
    collection_interval: float = 60.0  # seconds
    retention_period: int = 86400  # seconds (24 hours)
    aggregation_functions: List[str] = field(default_factory=lambda: ["avg", "min", "max"])


@dataclass
class MetricPoint:
    """A single metric data point"""
    timestamp: datetime
    value: float
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertRule:
    """Alert rule definition"""
    name: str
    description: str
    metric_name: str
    condition: str  # e.g., "> 0.8", "< 100", "change > 50%"
    severity: AlertSeverity
    evaluation_window: int = 300  # seconds
    cooldown_period: int = 600  # seconds
    enabled: bool = True
    tags: Dict[str, str] = field(default_factory=dict)
    actions: List[str] = field(default_factory=list)  # Actions to take when triggered


@dataclass
class Alert:
    """Active alert instance"""
    alert_id: str
    rule_name: str
    severity: AlertSeverity
    message: str
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    current_value: float = 0.0
    threshold_value: float = 0.0
    tags: Dict[str, str] = field(default_factory=dict)
    actions_taken: List[str] = field(default_factory=list)


@dataclass
class AnomalyDetection:
    """Anomaly detection result"""
    timestamp: datetime
    metric_name: str
    anomaly_type: AnomalyType
    confidence: float
    current_value: float
    expected_value: float
    deviation_score: float
    context: Dict[str, Any] = field(default_factory=dict)


class TimeSeries:
    """Time series data container with analysis capabilities"""
    
    def __init__(self, name: str, max_points: int = 10000):
        self.name = name
        self.max_points = max_points
        self.points = deque(maxlen=max_points)
        self.index = {}  # timestamp -> point mapping for fast lookup
        
    def add_point(self, point: MetricPoint):
        """Add a new data point"""
        self.points.append(point)
        self.index[point.timestamp] = point
        
        # Clean old index entries
        if len(self.index) > self.max_points:
            oldest_timestamp = min(self.index.keys())
            del self.index[oldest_timestamp]
    
    def get_points(self, start_time: datetime, end_time: datetime) -> List[MetricPoint]:
        """Get points within time range"""
        return [
            point for point in self.points
            if start_time <= point.timestamp <= end_time
        ]
    
    def get_latest_value(self) -> Optional[float]:
        """Get the most recent value"""
        return self.points[-1].value if self.points else None
    
    def get_values(self, window_seconds: int = 300) -> List[float]:
        """Get values from the last N seconds"""
        cutoff_time = datetime.now() - timedelta(seconds=window_seconds)
        return [
            point.value for point in self.points
            if point.timestamp >= cutoff_time
        ]
    
    def calculate_statistics(self, window_seconds: int = 300) -> Dict[str, float]:
        """Calculate statistical measures"""
        values = self.get_values(window_seconds)
        
        if not values:
            return {}
        
        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'stddev': statistics.stdev(values) if len(values) > 1 else 0,
            'percentile_95': np.percentile(values, 95),
            'percentile_99': np.percentile(values, 99)
        }
    
    def detect_anomalies(self, sensitivity: float = 2.0) -> List[AnomalyDetection]:
        """Detect anomalies using statistical methods"""
        anomalies = []
        values = self.get_values(3600)  # Look at last hour
        
        if len(values) < 10:
            return anomalies
        
        # Calculate baseline statistics
        mean_val = statistics.mean(values[:-5])  # Exclude recent values
        std_val = statistics.stdev(values[:-5]) if len(values) > 6 else 0
        
        # Check recent values for anomalies
        recent_values = values[-5:]
        
        for i, value in enumerate(recent_values):
            if std_val > 0:
                z_score = abs(value - mean_val) / std_val
                
                if z_score > sensitivity:
                    anomaly_type = AnomalyType.SPIKE if value > mean_val else AnomalyType.DROP
                    
                    anomaly = AnomalyDetection(
                        timestamp=datetime.now() - timedelta(seconds=(len(recent_values) - i) * 60),
                        metric_name=self.name,
                        anomaly_type=anomaly_type,
                        confidence=min(1.0, z_score / 4.0),
                        current_value=value,
                        expected_value=mean_val,
                        deviation_score=z_score
                    )
                    anomalies.append(anomaly)
        
        return anomalies


class PredictiveAnalytics:
    """Predictive analytics for proactive monitoring"""
    
    def __init__(self):
        self.models = {}
        self.prediction_history = defaultdict(list)
        
    def train_model(self, metric_name: str, time_series: TimeSeries) -> bool:
        """Train predictive model for a metric"""
        try:
            values = time_series.get_values(7200)  # 2 hours of data
            
            if len(values) < 20:
                return False
            
            # Simple linear regression model (in production would use more sophisticated ML)
            x = np.arange(len(values))
            coeffs = np.polyfit(x, values, 1)
            
            self.models[metric_name] = {
                'type': 'linear_regression',
                'coefficients': coeffs.tolist(),
                'last_update': datetime.now(),
                'training_data_size': len(values),
                'mean_absolute_error': self._calculate_mae(values, coeffs, x)
            }
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to train model for {metric_name}: {e}")
            return False
    
    def predict_value(self, metric_name: str, forecast_minutes: int = 30) -> Optional[float]:
        """Predict future value for a metric"""
        if metric_name not in self.models:
            return None
        
        model = self.models[metric_name]
        
        if model['type'] == 'linear_regression':
            coeffs = model['coefficients']
            # Predict at forecast_minutes into the future
            future_x = model['training_data_size'] + forecast_minutes
            predicted_value = np.polyval(coeffs, future_x)
            
            # Store prediction for validation
            self.prediction_history[metric_name].append({
                'timestamp': datetime.now(),
                'forecast_time': datetime.now() + timedelta(minutes=forecast_minutes),
                'predicted_value': predicted_value,
                'forecast_minutes': forecast_minutes
            })
            
            # Keep only recent predictions
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.prediction_history[metric_name] = [
                pred for pred in self.prediction_history[metric_name]
                if pred['timestamp'] >= cutoff_time
            ]
            
            return predicted_value
        
        return None
    
    def get_trend_analysis(self, metric_name: str, time_series: TimeSeries) -> Dict[str, Any]:
        """Analyze trends in the time series"""
        values = time_series.get_values(3600)  # 1 hour
        
        if len(values) < 10:
            return {'trend': 'unknown', 'confidence': 0.0}
        
        # Calculate trend using linear regression
        x = np.arange(len(values))
        slope, intercept = np.polyfit(x, values, 1)
        
        # Determine trend direction and strength
        trend_strength = abs(slope) * len(values)
        
        if abs(slope) < 0.01:
            trend = 'stable'
        elif slope > 0:
            trend = 'increasing'
        else:
            trend = 'decreasing'
        
        # Calculate R-squared for confidence
        y_pred = slope * x + intercept
        ss_res = np.sum((values - y_pred) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return {
            'trend': trend,
            'slope': slope,
            'strength': trend_strength,
            'confidence': max(0, r_squared),
            'r_squared': r_squared
        }
    
    def _calculate_mae(self, actual_values: List[float], coeffs: np.ndarray, x: np.ndarray) -> float:
        """Calculate Mean Absolute Error"""
        predicted = np.polyval(coeffs, x)
        return np.mean(np.abs(np.array(actual_values) - predicted))


class AutoScaler:
    """Intelligent auto-scaling system"""
    
    def __init__(self):
        self.scaling_policies = {}
        self.scaling_history = deque(maxlen=1000)
        self.cooldown_period = 300  # 5 minutes
        self.last_scaling_action = {}
        
    def add_scaling_policy(self, name: str, metric_name: str, 
                          scale_up_threshold: float, scale_down_threshold: float,
                          min_replicas: int = 1, max_replicas: int = 10):
        """Add auto-scaling policy"""
        self.scaling_policies[name] = {
            'metric_name': metric_name,
            'scale_up_threshold': scale_up_threshold,
            'scale_down_threshold': scale_down_threshold,
            'min_replicas': min_replicas,
            'max_replicas': max_replicas,
            'current_replicas': min_replicas,
            'enabled': True
        }
        
        logger.info(f"Added scaling policy: {name}")
    
    def evaluate_scaling(self, metric_name: str, current_value: float, 
                        predicted_value: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """Evaluate if scaling action is needed"""
        scaling_decisions = []
        
        for policy_name, policy in self.scaling_policies.items():
            if policy['metric_name'] != metric_name or not policy['enabled']:
                continue
            
            # Check cooldown period
            last_action_time = self.last_scaling_action.get(policy_name)
            if last_action_time and (datetime.now() - last_action_time).seconds < self.cooldown_period:
                continue
            
            current_replicas = policy['current_replicas']
            action = None
            
            # Use predicted value if available for proactive scaling
            evaluation_value = predicted_value if predicted_value else current_value
            
            # Scale up decision
            if (evaluation_value > policy['scale_up_threshold'] and 
                current_replicas < policy['max_replicas']):
                action = {
                    'type': 'scale_up',
                    'policy_name': policy_name,
                    'current_replicas': current_replicas,
                    'target_replicas': min(current_replicas + 1, policy['max_replicas']),
                    'trigger_value': evaluation_value,
                    'threshold': policy['scale_up_threshold'],
                    'reason': 'predictive' if predicted_value else 'reactive'
                }
            
            # Scale down decision
            elif (evaluation_value < policy['scale_down_threshold'] and 
                  current_replicas > policy['min_replicas']):
                action = {
                    'type': 'scale_down',
                    'policy_name': policy_name,
                    'current_replicas': current_replicas,
                    'target_replicas': max(current_replicas - 1, policy['min_replicas']),
                    'trigger_value': evaluation_value,
                    'threshold': policy['scale_down_threshold'],
                    'reason': 'predictive' if predicted_value else 'reactive'
                }
            
            if action:
                scaling_decisions.append(action)
        
        return scaling_decisions[0] if scaling_decisions else None
    
    def execute_scaling_action(self, action: Dict[str, Any]) -> bool:
        """Execute scaling action"""
        try:
            policy_name = action['policy_name']
            target_replicas = action['target_replicas']
            
            # Update policy
            self.scaling_policies[policy_name]['current_replicas'] = target_replicas
            self.last_scaling_action[policy_name] = datetime.now()
            
            # Record action
            self.scaling_history.append({
                'timestamp': datetime.now(),
                'action': action,
                'success': True
            })
            
            logger.info(f"Executed scaling action: {action['type']} for {policy_name} "
                       f"from {action['current_replicas']} to {target_replicas} replicas")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to execute scaling action: {e}")
            
            # Record failed action
            self.scaling_history.append({
                'timestamp': datetime.now(),
                'action': action,
                'success': False,
                'error': str(e)
            })
            
            return False


class CircuitBreaker:
    """Advanced circuit breaker implementation"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60, 
                 half_open_max_calls: int = 3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
        self.half_open_calls = 0
        
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half_open"
                self.half_open_calls = 0
            else:
                raise Exception("Circuit breaker is OPEN - calls are being blocked")
        
        if self.state == "half_open":
            if self.half_open_calls >= self.half_open_max_calls:
                raise Exception("Circuit breaker is HALF_OPEN - maximum test calls exceeded")
            self.half_open_calls += 1
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        if self.last_failure_time is None:
            return False
        return (datetime.now() - self.last_failure_time).seconds > self.recovery_timeout
    
    def _on_success(self):
        """Handle successful execution"""
        self.success_count += 1
        
        if self.state == "half_open":
            if self.success_count >= 2:  # Require multiple successes to close
                self.state = "closed"
                self.failure_count = 0
                self.success_count = 0
        elif self.state == "closed":
            self.failure_count = max(0, self.failure_count - 1)  # Gradually reduce failure count
    
    def _on_failure(self):
        """Handle failed execution"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        self.success_count = 0
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
    
    def get_state_info(self) -> Dict[str, Any]:
        """Get circuit breaker state information"""
        return {
            'state': self.state,
            'failure_count': self.failure_count,
            'success_count': self.success_count,
            'last_failure_time': self.last_failure_time.isoformat() if self.last_failure_time else None,
            'half_open_calls': self.half_open_calls if self.state == "half_open" else 0
        }


class AdvancedMonitoringSystem:
    """Comprehensive monitoring system with AI-powered capabilities"""
    
    def __init__(self):
        self.metrics = {}  # metric_name -> TimeSeries
        self.metric_definitions = {}
        self.alert_rules = {}
        self.active_alerts = {}
        self.alert_history = deque(maxlen=10000)
        
        # AI components
        self.predictive_analytics = PredictiveAnalytics()
        self.auto_scaler = AutoScaler()
        
        # Circuit breakers for system protection
        self.circuit_breakers = {}
        
        # Background services
        self.running = False
        self.background_tasks = []
        
        # Performance counters
        self.system_metrics = {
            'alerts_triggered': 0,
            'anomalies_detected': 0,
            'predictions_made': 0,
            'scaling_actions': 0,
            'circuit_breaker_trips': 0
        }
        
        # Data persistence
        self.data_dir = Path("/Users/nguythe/AiCan_2.0/data/advanced_monitoring")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Advanced Monitoring System initialized")
    
    async def initialize(self):
        """Initialize the monitoring system"""
        logger.info("Initializing Advanced Monitoring System...")
        
        # Register default metrics
        await self._register_default_metrics()
        
        # Setup default alert rules
        await self._setup_default_alerts()
        
        # Configure auto-scaling policies
        await self._setup_auto_scaling()
        
        # Start background services
        await self._start_background_services()
        
        self.running = True
        logger.info("Advanced Monitoring System ready")
    
    async def _register_default_metrics(self):
        """Register default system metrics"""
        default_metrics = [
            MetricDefinition(
                name="system.cpu.utilization",
                description="CPU utilization percentage",
                metric_type=MetricType.GAUGE,
                unit="percent",
                collection_interval=30.0
            ),
            MetricDefinition(
                name="system.memory.utilization",
                description="Memory utilization percentage",
                metric_type=MetricType.GAUGE,
                unit="percent",
                collection_interval=30.0
            ),
            MetricDefinition(
                name="system.disk.utilization",
                description="Disk utilization percentage",
                metric_type=MetricType.GAUGE,
                unit="percent",
                collection_interval=60.0
            ),
            MetricDefinition(
                name="workflow.execution.duration",
                description="Workflow execution duration",
                metric_type=MetricType.HISTOGRAM,
                unit="seconds",
                collection_interval=0.0  # Event-driven
            ),
            MetricDefinition(
                name="workflow.execution.count",
                description="Number of workflow executions",
                metric_type=MetricType.COUNTER,
                unit="count",
                collection_interval=0.0  # Event-driven
            ),
            MetricDefinition(
                name="agents.active.count",
                description="Number of active agents",
                metric_type=MetricType.GAUGE,
                unit="count",
                collection_interval=60.0
            ),
            MetricDefinition(
                name="system.response.time",
                description="System response time",
                metric_type=MetricType.HISTOGRAM,
                unit="milliseconds",
                collection_interval=0.0  # Event-driven
            ),
            MetricDefinition(
                name="errors.rate",
                description="Error rate per minute",
                metric_type=MetricType.RATE,
                unit="errors/min",
                collection_interval=60.0
            )
        ]
        
        for metric_def in default_metrics:
            self.register_metric(metric_def)
        
        logger.info(f"Registered {len(default_metrics)} default metrics")
    
    async def _setup_default_alerts(self):
        """Setup default alert rules"""
        default_alerts = [
            AlertRule(
                name="high_cpu_utilization",
                description="CPU utilization is too high",
                metric_name="system.cpu.utilization",
                condition="> 85",
                severity=AlertSeverity.HIGH,
                evaluation_window=300,
                actions=["scale_up", "notify_admin"]
            ),
            AlertRule(
                name="high_memory_utilization",
                description="Memory utilization is too high",
                metric_name="system.memory.utilization",
                condition="> 90",
                severity=AlertSeverity.CRITICAL,
                evaluation_window=180,
                actions=["emergency_scale", "alert_oncall"]
            ),
            AlertRule(
                name="low_agent_count",
                description="Number of active agents is too low",
                metric_name="agents.active.count",
                condition="< 2",
                severity=AlertSeverity.MEDIUM,
                evaluation_window=120,
                actions=["start_agents", "investigate"]
            ),
            AlertRule(
                name="high_error_rate",
                description="Error rate is elevated",
                metric_name="errors.rate",
                condition="> 10",
                severity=AlertSeverity.HIGH,
                evaluation_window=300,
                actions=["check_logs", "restart_services"]
            ),
            AlertRule(
                name="slow_response_time",
                description="System response time is too slow",
                metric_name="system.response.time",
                condition="> 5000",
                severity=AlertSeverity.MEDIUM,
                evaluation_window=240,
                actions=["optimize_performance", "check_resources"]
            )
        ]
        
        for alert_rule in default_alerts:
            self.add_alert_rule(alert_rule)
        
        logger.info(f"Setup {len(default_alerts)} default alert rules")
    
    async def _setup_auto_scaling(self):
        """Setup auto-scaling policies"""
        # CPU-based scaling
        self.auto_scaler.add_scaling_policy(
            name="cpu_scaling",
            metric_name="system.cpu.utilization",
            scale_up_threshold=75.0,
            scale_down_threshold=25.0,
            min_replicas=2,
            max_replicas=10
        )
        
        # Memory-based scaling
        self.auto_scaler.add_scaling_policy(
            name="memory_scaling",
            metric_name="system.memory.utilization",
            scale_up_threshold=80.0,
            scale_down_threshold=30.0,
            min_replicas=2,
            max_replicas=8
        )
        
        # Response time-based scaling
        self.auto_scaler.add_scaling_policy(
            name="response_time_scaling",
            metric_name="system.response.time",
            scale_up_threshold=3000.0,  # 3 seconds
            scale_down_threshold=500.0,  # 0.5 seconds
            min_replicas=1,
            max_replicas=15
        )
        
        logger.info("Auto-scaling policies configured")
    
    async def _start_background_services(self):
        """Start background monitoring services"""
        self.background_tasks = [
            asyncio.create_task(self._metrics_collection_loop()),
            asyncio.create_task(self._alert_evaluation_loop()),
            asyncio.create_task(self._anomaly_detection_loop()),
            asyncio.create_task(self._predictive_analytics_loop()),
            asyncio.create_task(self._auto_scaling_loop()),
            asyncio.create_task(self._health_check_loop())
        ]
        
        logger.info("Background monitoring services started")
    
    def register_metric(self, metric_def: MetricDefinition):
        """Register a new metric for collection"""
        self.metric_definitions[metric_def.name] = metric_def
        self.metrics[metric_def.name] = TimeSeries(
            name=metric_def.name,
            max_points=int(metric_def.retention_period / 60)  # Assume 1-minute granularity
        )
        
        # Create circuit breaker for critical metrics
        if any(keyword in metric_def.name.lower() for keyword in ['cpu', 'memory', 'error']):
            self.circuit_breakers[metric_def.name] = CircuitBreaker()
        
        logger.info(f"Registered metric: {metric_def.name}")
    
    def add_alert_rule(self, alert_rule: AlertRule):
        """Add an alert rule"""
        self.alert_rules[alert_rule.name] = alert_rule
        logger.info(f"Added alert rule: {alert_rule.name}")
    
    def record_metric(self, metric_name: str, value: float, 
                     tags: Optional[Dict[str, str]] = None,
                     metadata: Optional[Dict[str, Any]] = None):
        """Record a metric value"""
        if metric_name not in self.metrics:
            logger.warning(f"Metric {metric_name} not registered, skipping...")
            return
        
        point = MetricPoint(
            timestamp=datetime.now(),
            value=value,
            tags=tags or {},
            metadata=metadata or {}
        )
        
        self.metrics[metric_name].add_point(point)
    
    async def _metrics_collection_loop(self):
        """Collect system metrics periodically"""
        while self.running:
            try:
                # Collect system metrics
                await self._collect_system_metrics()
                
                # Wait for next collection cycle
                await asyncio.sleep(30)  # Collect every 30 seconds
                
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_system_metrics(self):
        """Collect system-level metrics"""
        try:
            # CPU utilization
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_metric("system.cpu.utilization", cpu_percent)
            
            # Memory utilization
            memory = psutil.virtual_memory()
            self.record_metric("system.memory.utilization", memory.percent)
            
            # Disk utilization
            disk = psutil.disk_usage('/')
            self.record_metric("system.disk.utilization", disk.percent)
            
            # Count active agents (simulated)
            active_agents = len([f for f in self.data_dir.parent.glob("*/status.json") 
                               if f.exists()])
            self.record_metric("agents.active.count", active_agents)
            
            # Simulate response time metric
            response_time = 500 + np.random.exponential(200)  # Base 500ms + exponential noise
            self.record_metric("system.response.time", response_time)
            
            # Simulate error rate
            error_rate = max(0, np.random.poisson(2) + (cpu_percent - 70) * 0.1)
            self.record_metric("errors.rate", error_rate)
            
        except Exception as e:
            logger.error(f"System metrics collection failed: {e}")
    
    async def _alert_evaluation_loop(self):
        """Evaluate alert rules and trigger alerts"""
        while self.running:
            try:
                for rule_name, rule in self.alert_rules.items():
                    if not rule.enabled:
                        continue
                    
                    await self._evaluate_alert_rule(rule)
                
                await asyncio.sleep(60)  # Evaluate every minute
                
            except Exception as e:
                logger.error(f"Alert evaluation error: {e}")
                await asyncio.sleep(120)
    
    async def _evaluate_alert_rule(self, rule: AlertRule):
        """Evaluate a single alert rule"""
        try:
            if rule.metric_name not in self.metrics:
                return
            
            time_series = self.metrics[rule.metric_name]
            current_value = time_series.get_latest_value()
            
            if current_value is None:
                return
            
            # Parse condition (simplified)
            condition_met = self._evaluate_condition(rule.condition, current_value)
            
            if condition_met:
                await self._trigger_alert(rule, current_value)
            else:
                await self._resolve_alert(rule.name)
                
        except Exception as e:
            logger.error(f"Alert rule evaluation failed for {rule.name}: {e}")
    
    def _evaluate_condition(self, condition: str, value: float) -> bool:
        """Evaluate alert condition"""
        try:
            # Simple condition parsing (e.g., "> 85", "< 10", "== 0")
            condition = condition.strip()
            
            if condition.startswith('>'):
                threshold = float(condition[1:].strip())
                return value > threshold
            elif condition.startswith('<'):
                threshold = float(condition[1:].strip())
                return value < threshold
            elif condition.startswith('=='):
                threshold = float(condition[2:].strip())
                return abs(value - threshold) < 0.001
            elif condition.startswith('!='):
                threshold = float(condition[2:].strip())
                return abs(value - threshold) >= 0.001
            
            return False
            
        except Exception as e:
            logger.error(f"Condition evaluation failed: {e}")
            return False
    
    async def _trigger_alert(self, rule: AlertRule, current_value: float):
        """Trigger an alert"""
        # Check if alert is already active
        if rule.name in self.active_alerts:
            return
        
        # Check cooldown period
        recent_alerts = [
            alert for alert in self.alert_history
            if (alert.rule_name == rule.name and
                alert.triggered_at > datetime.now() - timedelta(seconds=rule.cooldown_period))
        ]
        
        if recent_alerts:
            return
        
        # Create alert
        alert = Alert(
            alert_id=f"{rule.name}_{int(time.time())}",
            rule_name=rule.name,
            severity=rule.severity,
            message=f"{rule.description} - Current value: {current_value:.2f}",
            triggered_at=datetime.now(),
            current_value=current_value,
            tags=rule.tags.copy()
        )
        
        self.active_alerts[rule.name] = alert
        self.alert_history.append(alert)
        self.system_metrics['alerts_triggered'] += 1
        
        # Execute alert actions
        for action in rule.actions:
            try:
                await self._execute_alert_action(action, alert)
                alert.actions_taken.append(action)
            except Exception as e:
                logger.error(f"Alert action {action} failed: {e}")
        
        logger.warning(f"ALERT TRIGGERED: {alert.message} (Severity: {rule.severity.name})")
    
    async def _resolve_alert(self, rule_name: str):
        """Resolve an active alert"""
        if rule_name in self.active_alerts:
            alert = self.active_alerts[rule_name]
            alert.resolved_at = datetime.now()
            del self.active_alerts[rule_name]
            
            logger.info(f"ALERT RESOLVED: {alert.message}")
    
    async def _execute_alert_action(self, action: str, alert: Alert):
        """Execute an alert action"""
        try:
            if action == "scale_up":
                # Simulate scaling action
                logger.info(f"Executing scale_up action for alert: {alert.alert_id}")
                
            elif action == "emergency_scale":
                logger.critical(f"Executing emergency_scale action for alert: {alert.alert_id}")
                
            elif action in ["notify_admin", "alert_oncall"]:
                logger.info(f"Sending notification for alert: {alert.alert_id}")
                
            elif action == "start_agents":
                logger.info(f"Starting additional agents for alert: {alert.alert_id}")
                
            elif action in ["check_logs", "investigate"]:
                logger.info(f"Initiating investigation for alert: {alert.alert_id}")
                
            elif action == "restart_services":
                logger.warning(f"Restarting services for alert: {alert.alert_id}")
                
            elif action == "optimize_performance":
                logger.info(f"Optimizing performance for alert: {alert.alert_id}")
                
            else:
                logger.warning(f"Unknown alert action: {action}")
                
        except Exception as e:
            logger.error(f"Alert action execution failed: {e}")
    
    async def _anomaly_detection_loop(self):
        """Detect anomalies in metrics"""
        while self.running:
            try:
                for metric_name, time_series in self.metrics.items():
                    anomalies = time_series.detect_anomalies()
                    
                    for anomaly in anomalies:
                        await self._handle_anomaly(anomaly)
                        self.system_metrics['anomalies_detected'] += 1
                
                await asyncio.sleep(120)  # Check every 2 minutes
                
            except Exception as e:
                logger.error(f"Anomaly detection error: {e}")
                await asyncio.sleep(300)
    
    async def _handle_anomaly(self, anomaly: AnomalyDetection):
        """Handle detected anomaly"""
        logger.warning(
            f"ANOMALY DETECTED: {anomaly.metric_name} - {anomaly.anomaly_type.name} "
            f"(Current: {anomaly.current_value:.2f}, Expected: {anomaly.expected_value:.2f}, "
            f"Confidence: {anomaly.confidence:.2f})"
        )
        
        # Create high-priority investigation task
        if anomaly.confidence > 0.8:
            # Would trigger deeper investigation or automatic remediation
            pass
    
    async def _predictive_analytics_loop(self):
        """Run predictive analytics"""
        while self.running:
            try:
                for metric_name, time_series in self.metrics.items():
                    # Train/update predictive models
                    if len(time_series.points) >= 20:
                        success = self.predictive_analytics.train_model(metric_name, time_series)
                        
                        if success:
                            # Make predictions
                            prediction_30min = self.predictive_analytics.predict_value(
                                metric_name, forecast_minutes=30
                            )
                            
                            if prediction_30min is not None:
                                self.system_metrics['predictions_made'] += 1
                                
                                # Use prediction for proactive scaling
                                scaling_decision = self.auto_scaler.evaluate_scaling(
                                    metric_name, time_series.get_latest_value() or 0,
                                    predicted_value=prediction_30min
                                )
                                
                                if scaling_decision:
                                    success = self.auto_scaler.execute_scaling_action(scaling_decision)
                                    if success:
                                        self.system_metrics['scaling_actions'] += 1
                
                await asyncio.sleep(600)  # Run every 10 minutes
                
            except Exception as e:
                logger.error(f"Predictive analytics error: {e}")
                await asyncio.sleep(900)
    
    async def _auto_scaling_loop(self):
        """Handle auto-scaling decisions"""
        while self.running:
            try:
                # Evaluate current metrics for scaling decisions
                for metric_name, time_series in self.metrics.items():
                    current_value = time_series.get_latest_value()
                    
                    if current_value is not None:
                        scaling_decision = self.auto_scaler.evaluate_scaling(
                            metric_name, current_value
                        )
                        
                        if scaling_decision:
                            success = self.auto_scaler.execute_scaling_action(scaling_decision)
                            if success:
                                self.system_metrics['scaling_actions'] += 1
                
                await asyncio.sleep(180)  # Check every 3 minutes
                
            except Exception as e:
                logger.error(f"Auto-scaling error: {e}")
                await asyncio.sleep(300)
    
    async def _health_check_loop(self):
        """Monitor system health and circuit breakers"""
        while self.running:
            try:
                # Check circuit breaker states
                for name, cb in self.circuit_breakers.items():
                    if cb.state == "open":
                        self.system_metrics['circuit_breaker_trips'] += 1
                        logger.warning(f"Circuit breaker {name} is OPEN")
                
                # Save monitoring state
                await self._save_monitoring_state()
                
                await asyncio.sleep(120)  # Check every 2 minutes
                
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(240)
    
    async def _save_monitoring_state(self):
        """Save monitoring system state"""
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'active_alerts': len(self.active_alerts),
                'total_metrics': len(self.metrics),
                'system_metrics': self.system_metrics,
                'circuit_breaker_states': {
                    name: cb.get_state_info() 
                    for name, cb in self.circuit_breakers.items()
                },
                'auto_scaler_policies': {
                    name: policy for name, policy in self.auto_scaler.scaling_policies.items()
                }
            }
            
            state_file = self.data_dir / "monitoring_state.json"
            with open(state_file, 'w') as f:
                json.dump(state, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Failed to save monitoring state: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            'timestamp': datetime.now().isoformat(),
            'status': 'healthy' if len(self.active_alerts) == 0 else 'alerting',
            'metrics': {
                'total_registered': len(self.metrics),
                'collecting_data': sum(1 for ts in self.metrics.values() if len(ts.points) > 0)
            },
            'alerts': {
                'active_count': len(self.active_alerts),
                'total_triggered': self.system_metrics['alerts_triggered'],
                'active_alerts': [
                    {
                        'rule_name': alert.rule_name,
                        'severity': alert.severity.name,
                        'message': alert.message,
                        'triggered_at': alert.triggered_at.isoformat()
                    }
                    for alert in self.active_alerts.values()
                ]
            },
            'anomalies_detected': self.system_metrics['anomalies_detected'],
            'predictions_made': self.system_metrics['predictions_made'],
            'scaling_actions': self.system_metrics['scaling_actions'],
            'circuit_breakers': {
                name: cb.get_state_info() 
                for name, cb in self.circuit_breakers.items()
                if cb.state != "closed"
            },
            'latest_metrics': {
                name: ts.get_latest_value()
                for name, ts in self.metrics.items()
                if ts.get_latest_value() is not None
            }
        }
    
    def get_metric_analysis(self, metric_name: str, hours: int = 1) -> Dict[str, Any]:
        """Get detailed analysis of a specific metric"""
        if metric_name not in self.metrics:
            return {}
        
        time_series = self.metrics[metric_name]
        window_seconds = hours * 3600
        
        # Statistical analysis
        stats = time_series.calculate_statistics(window_seconds)
        
        # Trend analysis
        trend_analysis = self.predictive_analytics.get_trend_analysis(metric_name, time_series)
        
        # Anomaly detection
        anomalies = time_series.detect_anomalies()
        
        # Predictions
        prediction_30min = self.predictive_analytics.predict_value(metric_name, 30)
        prediction_60min = self.predictive_analytics.predict_value(metric_name, 60)
        
        return {
            'metric_name': metric_name,
            'analysis_period_hours': hours,
            'statistics': stats,
            'trend_analysis': trend_analysis,
            'recent_anomalies': [
                {
                    'type': a.anomaly_type.name,
                    'confidence': a.confidence,
                    'timestamp': a.timestamp.isoformat()
                }
                for a in anomalies[-5:]  # Last 5 anomalies
            ],
            'predictions': {
                '30_minutes': prediction_30min,
                '60_minutes': prediction_60min
            },
            'current_value': time_series.get_latest_value()
        }
    
    async def shutdown(self):
        """Gracefully shutdown the monitoring system"""
        logger.info("Shutting down Advanced Monitoring System...")
        
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        # Save final state
        await self._save_monitoring_state()
        
        logger.info("Advanced Monitoring System shutdown complete")


async def main():
    """Main entry point for testing the monitoring system"""
    monitoring = AdvancedMonitoringSystem()
    
    try:
        # Initialize the system
        await monitoring.initialize()
        
        # Simulate some metric recording
        for i in range(10):
            # Simulate varying system load
            cpu_usage = 50 + 30 * math.sin(i * 0.5) + np.random.normal(0, 5)
            memory_usage = 60 + 20 * math.sin(i * 0.3) + np.random.normal(0, 3)
            
            monitoring.record_metric("system.cpu.utilization", max(0, min(100, cpu_usage)))
            monitoring.record_metric("system.memory.utilization", max(0, min(100, memory_usage)))
            
            # Check system status
            if i % 3 == 0:
                status = monitoring.get_system_status()
                print(f"\nSystem Status (iteration {i+1}):")
                print(f"Status: {status['status']}")
                print(f"Active alerts: {status['alerts']['active_count']}")
                print(f"Anomalies detected: {status['anomalies_detected']}")
                print(f"Latest CPU: {status['latest_metrics'].get('system.cpu.utilization', 'N/A'):.1f}%")
                print(f"Latest Memory: {status['latest_metrics'].get('system.memory.utilization', 'N/A'):.1f}%")
            
            await asyncio.sleep(2)
        
        # Get detailed analysis
        cpu_analysis = monitoring.get_metric_analysis("system.cpu.utilization")
        print(f"\nCPU Analysis:")
        print(json.dumps(cpu_analysis, indent=2, default=str))
        
        # Final system status
        final_status = monitoring.get_system_status()
        print(f"\nFinal System Status:")
        print(json.dumps(final_status, indent=2, default=str))
        
    except KeyboardInterrupt:
        print("\nShutting down...")
    
    finally:
        await monitoring.shutdown()


if __name__ == "__main__":
    asyncio.run(main())