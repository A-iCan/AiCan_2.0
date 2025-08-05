#!/usr/bin/env python3
"""
Advanced Monitoring and Analytics System for Workflows

This module implements a comprehensive monitoring and predictive analytics system including:
- Real-time performance monitoring
- Predictive anomaly detection
- Intelligent alerting system
- Performance forecasting
- Resource usage optimization
- Dashboard and reporting

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
"""

import asyncio
import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from collections import defaultdict, deque
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import pandas as pd
import pickle

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics to monitor"""
    EXECUTION_TIME = "execution_time"
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"
    LATENCY = "latency"
    QUEUE_DEPTH = "queue_depth"
    SUCCESS_RATE = "success_rate"
    RESOURCE_EFFICIENCY = "resource_efficiency"
    COST = "cost"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class MetricPoint:
    """Single metric data point"""
    metric_type: MetricType
    value: float
    timestamp: datetime
    workflow_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Alert:
    """System alert"""
    alert_id: str
    severity: AlertSeverity
    metric_type: MetricType
    message: str
    timestamp: datetime
    value: float
    threshold: float
    workflow_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceForecast:
    """Performance forecast result"""
    metric_type: MetricType
    forecast_values: List[float]
    confidence_intervals: List[Tuple[float, float]]
    timestamps: List[datetime]
    accuracy_score: float
    metadata: Dict[str, Any] = field(default_factory=dict)


class AdvancedMetricsCollector:
    """Collects and aggregates workflow metrics"""
    
    def __init__(self, buffer_size: int = 10000):
        self.buffer_size = buffer_size
        self.metrics_buffer = defaultdict(lambda: deque(maxlen=buffer_size))
        self.aggregated_metrics = defaultdict(dict)
        self.collection_interval = 1  # seconds
        
    async def collect_metric(self, metric: MetricPoint):
        """Collect a single metric point"""
        key = (metric.metric_type, metric.workflow_id)
        self.metrics_buffer[key].append(metric)
        
        # Update aggregations
        await self._update_aggregations(key)
        
    async def _update_aggregations(self, key: Tuple[MetricType, Optional[str]]):
        """Update aggregated metrics"""
        buffer = self.metrics_buffer[key]
        if len(buffer) == 0:
            return
            
        values = [m.value for m in buffer]
        
        self.aggregated_metrics[key] = {
            'count': len(values),
            'mean': np.mean(values),
            'std': np.std(values),
            'min': np.min(values),
            'max': np.max(values),
            'percentiles': {
                'p50': np.percentile(values, 50),
                'p90': np.percentile(values, 90),
                'p95': np.percentile(values, 95),
                'p99': np.percentile(values, 99)
            },
            'last_updated': datetime.now()
        }
        
    async def get_metric_statistics(self, metric_type: MetricType, 
                                   workflow_id: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for a specific metric"""
        key = (metric_type, workflow_id)
        return self.aggregated_metrics.get(key, {})
        
    async def get_recent_metrics(self, metric_type: MetricType, 
                                workflow_id: Optional[str] = None,
                                limit: int = 100) -> List[MetricPoint]:
        """Get recent metric points"""
        key = (metric_type, workflow_id)
        buffer = self.metrics_buffer.get(key, deque())
        
        return list(buffer)[-limit:]
        
    async def export_metrics(self, export_path: Path):
        """Export metrics to file"""
        export_data = {
            'timestamp': datetime.now().isoformat(),
            'metrics': {}
        }
        
        for key, buffer in self.metrics_buffer.items():
            metric_type, workflow_id = key
            export_key = f"{metric_type.value}_{workflow_id or 'global'}"
            
            export_data['metrics'][export_key] = [
                {
                    'value': m.value,
                    'timestamp': m.timestamp.isoformat(),
                    'metadata': m.metadata
                }
                for m in list(buffer)[-1000:]  # Last 1000 points
            ]
            
        with open(export_path, 'w') as f:
            json.dump(export_data, f, indent=2)


class AnomalyDetector:
    """Detects anomalies in workflow metrics using ML"""
    
    def __init__(self, contamination: float = 0.1):
        self.contamination = contamination
        self.models = {}
        self.scalers = {}
        self.training_data = defaultdict(list)
        self.anomaly_history = deque(maxlen=1000)
        
    async def train_model(self, metric_type: MetricType, training_data: List[float]):
        """Train anomaly detection model for specific metric"""
        if len(training_data) < 100:
            logger.warning(f"Insufficient training data for {metric_type.value}")
            return
            
        # Prepare data
        X = np.array(training_data).reshape(-1, 1)
        
        # Create and train scaler
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Train Isolation Forest
        model = IsolationForest(
            contamination=self.contamination,
            random_state=42
        )
        model.fit(X_scaled)
        
        # Store model and scaler
        self.models[metric_type] = model
        self.scalers[metric_type] = scaler
        
        logger.info(f"Trained anomaly detection model for {metric_type.value}")
        
    async def detect_anomaly(self, metric: MetricPoint) -> bool:
        """Detect if a metric point is anomalous"""
        if metric.metric_type not in self.models:
            # Store for future training
            self.training_data[metric.metric_type].append(metric.value)
            
            # Train if enough data
            if len(self.training_data[metric.metric_type]) >= 100:
                await self.train_model(
                    metric.metric_type,
                    self.training_data[metric.metric_type]
                )
            
            return False
            
        # Predict anomaly
        model = self.models[metric.metric_type]
        scaler = self.scalers[metric.metric_type]
        
        X = np.array([[metric.value]])
        X_scaled = scaler.transform(X)
        
        prediction = model.predict(X_scaled)[0]
        is_anomaly = prediction == -1
        
        if is_anomaly:
            self.anomaly_history.append({
                'metric': metric,
                'timestamp': datetime.now(),
                'score': model.score_samples(X_scaled)[0]
            })
            
        return is_anomaly
        
    async def get_anomaly_score(self, metric: MetricPoint) -> float:
        """Get anomaly score for a metric point"""
        if metric.metric_type not in self.models:
            return 0.0
            
        model = self.models[metric.metric_type]
        scaler = self.scalers[metric.metric_type]
        
        X = np.array([[metric.value]])
        X_scaled = scaler.transform(X)
        
        # Convert to probability-like score
        raw_score = model.score_samples(X_scaled)[0]
        return 1 / (1 + np.exp(-raw_score))


class IntelligentAlertingSystem:
    """Intelligent alerting system with adaptive thresholds"""
    
    def __init__(self):
        self.static_thresholds = {
            MetricType.CPU_USAGE: {'warning': 0.7, 'error': 0.85, 'critical': 0.95},
            MetricType.MEMORY_USAGE: {'warning': 0.75, 'error': 0.85, 'critical': 0.95},
            MetricType.ERROR_RATE: {'warning': 0.05, 'error': 0.1, 'critical': 0.2},
            MetricType.LATENCY: {'warning': 200, 'error': 500, 'critical': 1000},
            MetricType.QUEUE_DEPTH: {'warning': 50, 'error': 100, 'critical': 200}
        }
        
        self.adaptive_thresholds = defaultdict(dict)
        self.alert_history = deque(maxlen=5000)
        self.alert_callbacks = []
        
    async def check_metric(self, metric: MetricPoint, anomaly_score: float = 0.0) -> Optional[Alert]:
        """Check if metric triggers an alert"""
        # Get thresholds
        thresholds = self._get_thresholds(metric.metric_type)
        
        # Check against thresholds
        severity = None
        threshold_value = None
        
        for sev in [AlertSeverity.CRITICAL, AlertSeverity.ERROR, AlertSeverity.WARNING]:
            threshold = thresholds.get(sev.value)
            if threshold and self._exceeds_threshold(metric.value, threshold, metric.metric_type):
                severity = sev
                threshold_value = threshold
                break
                
        # Check anomaly score
        if anomaly_score > 0.8 and severity is None:
            severity = AlertSeverity.WARNING
            threshold_value = 0.8
            
        if severity:
            alert = Alert(
                alert_id=f"alert_{int(time.time()*1000)}",
                severity=severity,
                metric_type=metric.metric_type,
                message=self._generate_alert_message(metric, severity, threshold_value),
                timestamp=datetime.now(),
                value=metric.value,
                threshold=threshold_value,
                workflow_id=metric.workflow_id,
                metadata={'anomaly_score': anomaly_score}
            )
            
            # Store in history
            self.alert_history.append(alert)
            
            # Trigger callbacks
            await self._trigger_callbacks(alert)
            
            return alert
            
        return None
        
    def _get_thresholds(self, metric_type: MetricType) -> Dict[str, float]:
        """Get thresholds for metric type"""
        # Use adaptive thresholds if available
        if metric_type in self.adaptive_thresholds:
            return self.adaptive_thresholds[metric_type]
            
        # Fall back to static thresholds
        return self.static_thresholds.get(metric_type, {})
        
    def _exceeds_threshold(self, value: float, threshold: float, metric_type: MetricType) -> bool:
        """Check if value exceeds threshold"""
        # For metrics where lower is better
        if metric_type in [MetricType.LATENCY, MetricType.QUEUE_DEPTH]:
            return value > threshold
        # For percentage metrics
        else:
            return value > threshold
            
    def _generate_alert_message(self, metric: MetricPoint, severity: AlertSeverity, threshold: float) -> str:
        """Generate alert message"""
        workflow_info = f" for workflow {metric.workflow_id}" if metric.workflow_id else ""
        
        return (f"{severity.value.upper()}: {metric.metric_type.value} "
                f"exceeded threshold{workflow_info}. "
                f"Value: {metric.value:.2f}, Threshold: {threshold:.2f}")
                
    async def _trigger_callbacks(self, alert: Alert):
        """Trigger alert callbacks"""
        for callback in self.alert_callbacks:
            try:
                await callback(alert)
            except Exception as e:
                logger.error(f"Alert callback failed: {e}")
                
    async def update_adaptive_thresholds(self, metrics_collector: AdvancedMetricsCollector):
        """Update adaptive thresholds based on historical data"""
        for metric_type in MetricType:
            stats = await metrics_collector.get_metric_statistics(metric_type)
            
            if stats and stats.get('count', 0) > 100:
                # Set thresholds based on percentiles
                self.adaptive_thresholds[metric_type] = {
                    'warning': stats['percentiles']['p90'],
                    'error': stats['percentiles']['p95'],
                    'critical': stats['percentiles']['p99']
                }
                
        logger.info("Updated adaptive alert thresholds")
        
    def register_callback(self, callback):
        """Register alert callback"""
        self.alert_callbacks.append(callback)


class PerformanceForecaster:
    """Forecasts future performance using time series analysis"""
    
    def __init__(self):
        self.forecast_models = {}
        self.forecast_horizon = 24  # hours
        self.update_interval = 3600  # 1 hour
        
    async def forecast_metric(self, metric_type: MetricType, 
                            historical_data: List[MetricPoint],
                            horizon_hours: int = 24) -> PerformanceForecast:
        """Forecast future values for a metric"""
        if len(historical_data) < 48:  # Need at least 48 hours of data
            return self._empty_forecast(metric_type)
            
        # Prepare data
        df = self._prepare_dataframe(historical_data)
        
        # Simple moving average forecast
        forecast_values = []
        confidence_intervals = []
        timestamps = []
        
        # Calculate trend
        values = df['value'].values
        trend = self._calculate_trend(values)
        
        # Generate forecast
        last_value = values[-1]
        std_dev = np.std(values)
        
        for i in range(horizon_hours):
            # Project value with trend
            forecast_value = last_value + (trend * (i + 1))
            
            # Calculate confidence interval
            lower = forecast_value - (1.96 * std_dev * np.sqrt(i + 1))
            upper = forecast_value + (1.96 * std_dev * np.sqrt(i + 1))
            
            forecast_values.append(forecast_value)
            confidence_intervals.append((lower, upper))
            timestamps.append(datetime.now() + timedelta(hours=i+1))
            
        # Calculate accuracy score based on historical fit
        accuracy = self._calculate_accuracy(values, trend)
        
        return PerformanceForecast(
            metric_type=metric_type,
            forecast_values=forecast_values,
            confidence_intervals=confidence_intervals,
            timestamps=timestamps,
            accuracy_score=accuracy,
            metadata={'trend': trend, 'method': 'moving_average'}
        )
        
    def _prepare_dataframe(self, data: List[MetricPoint]) -> pd.DataFrame:
        """Prepare pandas dataframe from metric points"""
        return pd.DataFrame([
            {
                'timestamp': m.timestamp,
                'value': m.value
            }
            for m in data
        ]).set_index('timestamp').sort_index()
        
    def _calculate_trend(self, values: np.ndarray) -> float:
        """Calculate linear trend"""
        x = np.arange(len(values))
        coeffs = np.polyfit(x, values, 1)
        return coeffs[0]
        
    def _calculate_accuracy(self, values: np.ndarray, trend: float) -> float:
        """Calculate forecast accuracy based on historical fit"""
        x = np.arange(len(values))
        predicted = x * trend + values[0]
        
        mse = np.mean((values - predicted) ** 2)
        rmse = np.sqrt(mse)
        
        # Convert to accuracy score (0-1)
        return max(0, 1 - (rmse / np.mean(values)))
        
    def _empty_forecast(self, metric_type: MetricType) -> PerformanceForecast:
        """Return empty forecast when insufficient data"""
        return PerformanceForecast(
            metric_type=metric_type,
            forecast_values=[],
            confidence_intervals=[],
            timestamps=[],
            accuracy_score=0.0,
            metadata={'error': 'Insufficient historical data'}
        )


class WorkflowAnalyticsDashboard:
    """Analytics dashboard for workflow monitoring"""
    
    def __init__(self, metrics_collector: AdvancedMetricsCollector,
                 anomaly_detector: AnomalyDetector,
                 alerting_system: IntelligentAlertingSystem,
                 forecaster: PerformanceForecaster):
        self.metrics_collector = metrics_collector
        self.anomaly_detector = anomaly_detector
        self.alerting_system = alerting_system
        self.forecaster = forecaster
        
        self.dashboard_data = {}
        self.update_interval = 10  # seconds
        
    async def update_dashboard(self):
        """Update dashboard data"""
        try:
            # Collect current metrics
            current_metrics = await self._get_current_metrics()
            
            # Get recent alerts
            recent_alerts = list(self.alerting_system.alert_history)[-20:]
            
            # Get anomalies
            recent_anomalies = list(self.anomaly_detector.anomaly_history)[-20:]
            
            # Generate forecasts
            forecasts = await self._generate_forecasts()
            
            # Calculate health scores
            health_scores = await self._calculate_health_scores()
            
            # Update dashboard data
            self.dashboard_data = {
                'timestamp': datetime.now().isoformat(),
                'current_metrics': current_metrics,
                'recent_alerts': [self._serialize_alert(a) for a in recent_alerts],
                'recent_anomalies': [self._serialize_anomaly(a) for a in recent_anomalies],
                'forecasts': forecasts,
                'health_scores': health_scores,
                'summary': await self._generate_summary()
            }
            
            # Save to file
            await self._save_dashboard()
            
        except Exception as e:
            logger.error(f"Dashboard update failed: {e}")
            
    async def _get_current_metrics(self) -> Dict[str, Any]:
        """Get current metric values"""
        current = {}
        
        for metric_type in MetricType:
            stats = await self.metrics_collector.get_metric_statistics(metric_type)
            if stats:
                current[metric_type.value] = {
                    'current': stats.get('mean', 0),
                    'min': stats.get('min', 0),
                    'max': stats.get('max', 0),
                    'p95': stats.get('percentiles', {}).get('p95', 0)
                }
                
        return current
        
    async def _generate_forecasts(self) -> Dict[str, Any]:
        """Generate performance forecasts"""
        forecasts = {}
        
        for metric_type in [MetricType.CPU_USAGE, MetricType.MEMORY_USAGE, MetricType.THROUGHPUT]:
            recent_data = await self.metrics_collector.get_recent_metrics(metric_type, limit=1000)
            
            if len(recent_data) > 48:
                forecast = await self.forecaster.forecast_metric(metric_type, recent_data, horizon_hours=6)
                
                forecasts[metric_type.value] = {
                    'next_6_hours': forecast.forecast_values[:6],
                    'confidence': forecast.accuracy_score,
                    'trend': forecast.metadata.get('trend', 0)
                }
                
        return forecasts
        
    async def _calculate_health_scores(self) -> Dict[str, float]:
        """Calculate system health scores"""
        scores = {}
        
        # Overall health
        cpu_stats = await self.metrics_collector.get_metric_statistics(MetricType.CPU_USAGE)
        memory_stats = await self.metrics_collector.get_metric_statistics(MetricType.MEMORY_USAGE)
        error_stats = await self.metrics_collector.get_metric_statistics(MetricType.ERROR_RATE)
        
        overall_health = 1.0
        if cpu_stats:
            overall_health -= cpu_stats.get('mean', 0) * 0.3
        if memory_stats:
            overall_health -= memory_stats.get('mean', 0) * 0.3
        if error_stats:
            overall_health -= error_stats.get('mean', 0) * 2.0
            
        scores['overall'] = max(0, min(1, overall_health))
        
        # Component health scores
        scores['cpu_health'] = 1.0 - cpu_stats.get('mean', 0) if cpu_stats else 1.0
        scores['memory_health'] = 1.0 - memory_stats.get('mean', 0) if memory_stats else 1.0
        scores['reliability'] = 1.0 - error_stats.get('mean', 0) if error_stats else 1.0
        
        return scores
        
    async def _generate_summary(self) -> Dict[str, Any]:
        """Generate executive summary"""
        alert_count = len(list(self.alerting_system.alert_history)[-100:])
        anomaly_count = len(list(self.anomaly_detector.anomaly_history)[-100:])
        
        health_scores = self.dashboard_data.get('health_scores', {})
        overall_health = health_scores.get('overall', 0)
        
        status = 'healthy'
        if overall_health < 0.5:
            status = 'critical'
        elif overall_health < 0.7:
            status = 'degraded'
        elif alert_count > 10:
            status = 'warning'
            
        return {
            'status': status,
            'alert_count_24h': alert_count,
            'anomaly_count_24h': anomaly_count,
            'recommendations': self._generate_recommendations()
        }
        
    def _generate_recommendations(self) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        health_scores = self.dashboard_data.get('health_scores', {})
        
        if health_scores.get('cpu_health', 1) < 0.3:
            recommendations.append("Critical: CPU usage is very high. Consider scaling out or optimizing workflows.")
            
        if health_scores.get('memory_health', 1) < 0.3:
            recommendations.append("Critical: Memory usage is very high. Implement memory optimization strategies.")
            
        if health_scores.get('reliability', 1) < 0.9:
            recommendations.append("Warning: Error rate is elevated. Review failing workflows and implement fixes.")
            
        forecasts = self.dashboard_data.get('forecasts', {})
        for metric, forecast in forecasts.items():
            if forecast.get('trend', 0) > 0.01:
                recommendations.append(f"Info: {metric} shows increasing trend. Monitor closely.")
                
        return recommendations[:5]  # Top 5 recommendations
        
    def _serialize_alert(self, alert: Alert) -> Dict[str, Any]:
        """Serialize alert for dashboard"""
        return {
            'alert_id': alert.alert_id,
            'severity': alert.severity.value,
            'metric': alert.metric_type.value,
            'message': alert.message,
            'timestamp': alert.timestamp.isoformat(),
            'value': alert.value,
            'threshold': alert.threshold
        }
        
    def _serialize_anomaly(self, anomaly: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize anomaly for dashboard"""
        metric = anomaly['metric']
        return {
            'metric': metric.metric_type.value,
            'value': metric.value,
            'timestamp': anomaly['timestamp'].isoformat(),
            'score': anomaly['score']
        }
        
    async def _save_dashboard(self):
        """Save dashboard data to file"""
        dashboard_file = Path("/Users/nguythe/AiCan_2.0/data/monitoring/dashboard.json")
        dashboard_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(dashboard_file, 'w') as f:
            json.dump(self.dashboard_data, f, indent=2)
            
    async def start_dashboard_updates(self):
        """Start periodic dashboard updates"""
        while True:
            await self.update_dashboard()
            await asyncio.sleep(self.update_interval)


# Global monitoring system instance
metrics_collector = AdvancedMetricsCollector()
anomaly_detector = AnomalyDetector()
alerting_system = IntelligentAlertingSystem()
forecaster = PerformanceForecaster()
dashboard = WorkflowAnalyticsDashboard(
    metrics_collector, anomaly_detector, alerting_system, forecaster
)


async def initialize_monitoring_system():
    """Initialize the advanced monitoring system"""
    logger.info("Initializing advanced monitoring and analytics system...")
    
    # Register alert callback
    async def log_alert(alert: Alert):
        logger.warning(f"ALERT: {alert.message}")
        
    alerting_system.register_callback(log_alert)
    
    # Start dashboard updates
    asyncio.create_task(dashboard.start_dashboard_updates())
    
    logger.info("Monitoring system initialized")
    
    
async def demonstrate_monitoring():
    """Demonstrate monitoring capabilities"""
    await initialize_monitoring_system()
    
    # Simulate metrics
    for i in range(100):
        # CPU usage
        cpu_metric = MetricPoint(
            metric_type=MetricType.CPU_USAGE,
            value=0.4 + (i * 0.005) + np.random.normal(0, 0.1),
            timestamp=datetime.now(),
            workflow_id="demo_workflow"
        )
        await metrics_collector.collect_metric(cpu_metric)
        
        # Check for anomalies
        is_anomaly = await anomaly_detector.detect_anomaly(cpu_metric)
        
        # Check for alerts
        alert = await alerting_system.check_metric(cpu_metric)
        
        if i % 10 == 0:
            print(f"Collected {i} metrics...")
            
        await asyncio.sleep(0.1)
        
    # Get statistics
    stats = await metrics_collector.get_metric_statistics(MetricType.CPU_USAGE)
    print(f"\nCPU Usage Statistics:")
    print(f"  Mean: {stats['mean']:.2f}")
    print(f"  P95: {stats['percentiles']['p95']:.2f}")
    
    # Generate forecast
    recent_data = await metrics_collector.get_recent_metrics(MetricType.CPU_USAGE)
    forecast = await forecaster.forecast_metric(MetricType.CPU_USAGE, recent_data, horizon_hours=6)
    
    print(f"\nCPU Usage Forecast (next 6 hours):")
    for i, (value, timestamp) in enumerate(zip(forecast.forecast_values[:6], forecast.timestamps[:6])):
        print(f"  {timestamp.strftime('%H:%M')}: {value:.2f}")
        
    # Check dashboard
    await dashboard.update_dashboard()
    print(f"\nDashboard Summary:")
    print(f"  Status: {dashboard.dashboard_data['summary']['status']}")
    print(f"  Recommendations:")
    for rec in dashboard.dashboard_data['summary']['recommendations']:
        print(f"    - {rec}")


if __name__ == "__main__":
    asyncio.run(demonstrate_monitoring())