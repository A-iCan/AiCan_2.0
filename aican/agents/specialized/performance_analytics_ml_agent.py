#!/usr/bin/env python3
"""
ML-Driven Performance Analytics Agent

Implements machine learning-based performance analysis, anomaly detection,
predictive scaling, and optimization recommendations based on the code
quality analysis findings.

Features:
- Anomaly detection using isolation forests
- Predictive scaling based on traffic patterns
- Performance regression detection
- Resource optimization recommendations
- Real-time performance monitoring
- Automated performance tuning
"""

import asyncio
import json
import logging
import math
import random
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class AnomalyType(Enum):
    """Types of performance anomalies"""

    LATENCY_SPIKE = "latency_spike"
    ERROR_RATE_INCREASE = "error_rate_increase"
    THROUGHPUT_DROP = "throughput_drop"
    MEMORY_LEAK = "memory_leak"
    CPU_SPIKE = "cpu_spike"
    DISK_IO_BOTTLENECK = "disk_io_bottleneck"
    NETWORK_CONGESTION = "network_congestion"
    CACHE_MISS_INCREASE = "cache_miss_increase"


class OptimizationType(Enum):
    """Types of optimization recommendations"""

    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    CACHE_OPTIMIZATION = "cache_optimization"
    QUERY_OPTIMIZATION = "query_optimization"
    CONNECTION_POOLING = "connection_pooling"
    GARBAGE_COLLECTION = "garbage_collection"
    INDEX_OPTIMIZATION = "index_optimization"
    CODE_REFACTORING = "code_refactoring"


@dataclass
class PerformanceMetric:
    """Performance metric data point"""

    timestamp: datetime
    metric_name: str
    value: float
    unit: str
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class Anomaly:
    """Detected performance anomaly"""

    id: str
    type: AnomalyType
    severity: str  # low, medium, high, critical
    metric: str
    expected_range: Tuple[float, float]
    actual_value: float
    confidence: float
    detected_at: datetime
    context: Dict[str, Any]
    recommended_actions: List[str]


@dataclass
class PredictiveScalingRecommendation:
    """Predictive scaling recommendation"""

    resource_type: str  # cpu, memory, instances
    current_value: int
    predicted_requirement: int
    time_horizon: timedelta
    confidence: float
    reasoning: str
    cost_impact: float


@dataclass
class PerformanceBaseline:
    """Performance baseline for comparison"""

    metric_name: str
    mean: float
    std_dev: float
    percentiles: Dict[int, float]  # 50, 95, 99
    samples: int
    period_start: datetime
    period_end: datetime


class IsolationForest:
    """Simplified isolation forest for anomaly detection"""

    def __init__(self, n_estimators: int = 100, contamination: float = 0.1):
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.trees = []
        self.threshold = 0

    def fit(self, data: List[float]):
        """Fit the isolation forest model"""
        # Simplified implementation - in production, use sklearn
        self.mean = statistics.mean(data)
        self.std = statistics.stdev(data) if len(data) > 1 else 1
        self.threshold = self.mean + (2.5 * self.std)  # 2.5 sigma threshold

    def predict(self, value: float) -> Tuple[bool, float]:
        """Predict if value is an anomaly"""
        # Calculate anomaly score
        deviation = abs(value - self.mean)
        if self.std > 0:
            z_score = deviation / self.std
            confidence = min(1.0, z_score / 3.0)  # Normalize to 0-1
            is_anomaly = z_score > 2.5
        else:
            confidence = 0.5
            is_anomaly = False

        return is_anomaly, confidence


class TimeSeriesPredictor:
    """Simple time series predictor for traffic patterns"""

    def __init__(self, window_size: int = 168):  # 1 week of hourly data
        self.window_size = window_size
        self.historical_data = deque(maxlen=window_size)

    def add_observation(self, timestamp: datetime, value: float):
        """Add new observation to history"""
        self.historical_data.append((timestamp, value))

    def predict(self, future_timestamp: datetime) -> Tuple[float, float]:
        """Predict future value with confidence"""
        if len(self.historical_data) < 24:  # Need at least 1 day of data
            return 0, 0

        # Simple moving average with trend
        values = [v for _, v in self.historical_data]

        # Calculate trend
        if len(values) >= 2:
            recent_avg = statistics.mean(values[-12:])  # Last 12 hours
            older_avg = statistics.mean(values[-24:-12])  # Previous 12 hours
            trend = recent_avg - older_avg
        else:
            trend = 0

        # Base prediction on moving average + trend
        base_prediction = statistics.mean(values[-24:])

        # Add cyclical pattern (daily/weekly)
        hour_of_day = future_timestamp.hour
        day_of_week = future_timestamp.weekday()

        # Simple cyclical adjustment (peak during business hours)
        hourly_factor = 1.0
        if 9 <= hour_of_day <= 17:  # Business hours
            hourly_factor = 1.3
        elif hour_of_day < 6 or hour_of_day > 22:  # Night hours
            hourly_factor = 0.7

        # Weekend adjustment
        weekend_factor = 0.6 if day_of_week >= 5 else 1.0

        prediction = base_prediction * hourly_factor * weekend_factor + trend

        # Confidence based on data availability and variance
        if len(values) >= self.window_size:
            variance = statistics.stdev(values) if len(values) > 1 else 1
            confidence = max(0.3, min(0.9, 1.0 - (variance / base_prediction)))
        else:
            confidence = len(values) / self.window_size * 0.7

        return max(0, prediction), confidence


class PerformanceAnalyticsMLAgent:
    """
    ML-driven performance analytics agent implementing advanced
    performance monitoring, anomaly detection, and optimization.

    Uses machine learning techniques for predictive analytics
    and automated performance optimization.
    """

    def __init__(self):
        # Metrics storage
        self.metrics_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=10000)
        )
        self.baselines: Dict[str, PerformanceBaseline] = {}
        self.anomalies: List[Anomaly] = []

        # ML models
        self.anomaly_detectors: Dict[str, IsolationForest] = {}
        self.traffic_predictors: Dict[str, TimeSeriesPredictor] = {}

        # Performance thresholds
        self.thresholds = {
            "latency_p99_ms": 500,
            "error_rate_percent": 1.0,
            "cpu_usage_percent": 80,
            "memory_usage_percent": 85,
            "disk_usage_percent": 90,
            "cache_hit_rate_percent": 95,
        }

        # Optimization rules
        self.optimization_rules = self._initialize_optimization_rules()

        # Background tasks
        self._monitoring_task = None
        self._analysis_task = None

        # Start background services
        self._start_background_services()

    def _initialize_optimization_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize optimization rules based on patterns"""
        return {
            "high_latency": {
                "condition": lambda m: m.get("latency_p99", 0) > 500,
                "recommendations": [
                    "Enable caching for frequently accessed data",
                    "Optimize database queries with indexes",
                    "Implement connection pooling",
                    "Consider horizontal scaling",
                ],
            },
            "high_error_rate": {
                "condition": lambda m: m.get("error_rate", 0) > 2.0,
                "recommendations": [
                    "Review error logs for patterns",
                    "Implement circuit breakers",
                    "Add retry logic with exponential backoff",
                    "Increase timeout thresholds",
                ],
            },
            "memory_pressure": {
                "condition": lambda m: m.get("memory_usage", 0) > 85,
                "recommendations": [
                    "Analyze memory allocation patterns",
                    "Tune garbage collection settings",
                    "Implement object pooling",
                    "Consider vertical scaling",
                ],
            },
            "cpu_bottleneck": {
                "condition": lambda m: m.get("cpu_usage", 0) > 80,
                "recommendations": [
                    "Profile CPU-intensive operations",
                    "Implement async processing",
                    "Optimize algorithms and data structures",
                    "Add CPU cores or instances",
                ],
            },
        }

    def _start_background_services(self):
        """Start background monitoring and analysis services"""
        self._monitoring_task = asyncio.create_task(self._continuous_monitoring())
        self._analysis_task = asyncio.create_task(self._periodic_analysis())

    async def ingest_metric(self, metric: PerformanceMetric):
        """Ingest a performance metric for analysis"""
        # Store in history
        self.metrics_history[metric.metric_name].append(
            {
                "timestamp": metric.timestamp,
                "value": metric.value,
                "unit": metric.unit,
                "tags": metric.tags,
            }
        )

        # Update predictor if time-series metric
        if metric.metric_name in ["requests_per_second", "active_connections"]:
            if metric.metric_name not in self.traffic_predictors:
                self.traffic_predictors[metric.metric_name] = TimeSeriesPredictor()

            self.traffic_predictors[metric.metric_name].add_observation(
                metric.timestamp, metric.value
            )

        # Check for immediate anomalies
        anomaly = await self._detect_anomaly(metric)
        if anomaly:
            await self._handle_anomaly(anomaly)

    async def _detect_anomaly(self, metric: PerformanceMetric) -> Optional[Anomaly]:
        """Detect anomalies in real-time"""
        # Initialize detector if needed
        if metric.metric_name not in self.anomaly_detectors:
            self.anomaly_detectors[metric.metric_name] = IsolationForest()

            # Train on historical data if available
            history = self.metrics_history[metric.metric_name]
            if len(history) > 100:
                values = [h["value"] for h in history[-1000:]]
                self.anomaly_detectors[metric.metric_name].fit(values)
            else:
                return None  # Not enough data yet

        # Detect anomaly
        detector = self.anomaly_detectors[metric.metric_name]
        is_anomaly, confidence = detector.predict(metric.value)

        if is_anomaly and confidence > 0.7:
            # Determine anomaly type
            anomaly_type = self._classify_anomaly(metric)

            # Calculate severity
            severity = self._calculate_severity(metric, confidence)

            # Generate recommendations
            recommendations = self._generate_recommendations(anomaly_type, metric)

            anomaly = Anomaly(
                id=f"anomaly_{datetime.now().timestamp()}",
                type=anomaly_type,
                severity=severity,
                metric=metric.metric_name,
                expected_range=(
                    detector.mean - 2 * detector.std,
                    detector.mean + 2 * detector.std,
                ),
                actual_value=metric.value,
                confidence=confidence,
                detected_at=datetime.now(),
                context={"tags": metric.tags},
                recommended_actions=recommendations,
            )

            self.anomalies.append(anomaly)
            return anomaly

        return None

    def _classify_anomaly(self, metric: PerformanceMetric) -> AnomalyType:
        """Classify the type of anomaly based on metric"""
        metric_to_type = {
            "latency": AnomalyType.LATENCY_SPIKE,
            "error_rate": AnomalyType.ERROR_RATE_INCREASE,
            "throughput": AnomalyType.THROUGHPUT_DROP,
            "memory": AnomalyType.MEMORY_LEAK,
            "cpu": AnomalyType.CPU_SPIKE,
            "disk_io": AnomalyType.DISK_IO_BOTTLENECK,
            "network": AnomalyType.NETWORK_CONGESTION,
            "cache_hit": AnomalyType.CACHE_MISS_INCREASE,
        }

        for keyword, anomaly_type in metric_to_type.items():
            if keyword in metric.metric_name.lower():
                return anomaly_type

        return AnomalyType.LATENCY_SPIKE  # Default

    def _calculate_severity(self, metric: PerformanceMetric, confidence: float) -> str:
        """Calculate anomaly severity"""
        # Check against thresholds
        threshold_key = f"{metric.metric_name}_{metric.unit}"
        threshold = self.thresholds.get(threshold_key, float("inf"))

        if metric.value > threshold * 2:
            return "critical"
        elif metric.value > threshold * 1.5:
            return "high"
        elif metric.value > threshold:
            return "medium"
        else:
            return "low"

    def _generate_recommendations(
        self, anomaly_type: AnomalyType, metric: PerformanceMetric
    ) -> List[str]:
        """Generate recommendations based on anomaly type"""
        recommendations_map = {
            AnomalyType.LATENCY_SPIKE: [
                "Investigate slow queries in the last 5 minutes",
                "Check for increased traffic or request complexity",
                "Review recent deployments for performance regressions",
                "Consider enabling caching or query optimization",
            ],
            AnomalyType.ERROR_RATE_INCREASE: [
                "Check application logs for error patterns",
                "Verify external service dependencies",
                "Review recent configuration changes",
                "Consider implementing circuit breakers",
            ],
            AnomalyType.MEMORY_LEAK: [
                "Analyze heap dumps for memory leaks",
                "Check for unbounded cache growth",
                "Review object allocation patterns",
                "Consider restarting affected instances",
            ],
            AnomalyType.CPU_SPIKE: [
                "Profile CPU usage to identify hot paths",
                "Check for infinite loops or recursive calls",
                "Review background job processing",
                "Consider horizontal scaling",
            ],
            AnomalyType.THROUGHPUT_DROP: [
                "Check for bottlenecks in the request pipeline",
                "Verify database connection pool settings",
                "Review rate limiting configurations",
                "Consider scaling out services",
            ],
        }

        return recommendations_map.get(anomaly_type, ["Investigate metric deviation"])

    async def _handle_anomaly(self, anomaly: Anomaly):
        """Handle detected anomaly with automated response"""
        logger.warning(
            f"Anomaly detected: {anomaly.type.value} with severity {anomaly.severity}"
        )

        # Log anomaly details
        logger.info(f"Anomaly details: {anomaly}")

        # Trigger automated response for critical anomalies
        if anomaly.severity == "critical":
            await self._trigger_automated_response(anomaly)

    async def _trigger_automated_response(self, anomaly: Anomaly):
        """Trigger automated response to critical anomalies"""
        logger.info(f"Triggering automated response for anomaly {anomaly.id}")

        response_map = {
            AnomalyType.MEMORY_LEAK: self._handle_memory_leak,
            AnomalyType.CPU_SPIKE: self._handle_cpu_spike,
            AnomalyType.LATENCY_SPIKE: self._handle_latency_spike,
            AnomalyType.ERROR_RATE_INCREASE: self._handle_error_increase,
        }

        handler = response_map.get(anomaly.type)
        if handler:
            await handler(anomaly)

    async def _handle_memory_leak(self, anomaly: Anomaly):
        """Handle memory leak anomaly"""
        logger.info("Handling memory leak: triggering garbage collection")
        # In production, would trigger actual GC or restart
        await asyncio.sleep(0.1)

    async def _handle_cpu_spike(self, anomaly: Anomaly):
        """Handle CPU spike anomaly"""
        logger.info("Handling CPU spike: throttling background jobs")
        # In production, would reduce background job concurrency
        await asyncio.sleep(0.1)

    async def _handle_latency_spike(self, anomaly: Anomaly):
        """Handle latency spike anomaly"""
        logger.info("Handling latency spike: enabling emergency caching")
        # In production, would enable aggressive caching
        await asyncio.sleep(0.1)

    async def _handle_error_increase(self, anomaly: Anomaly):
        """Handle error rate increase anomaly"""
        logger.info("Handling error increase: enabling circuit breakers")
        # In production, would enable circuit breakers
        await asyncio.sleep(0.1)

    async def predict_scaling_requirements(
        self, resource_type: str, time_horizon_hours: int = 24
    ) -> PredictiveScalingRecommendation:
        """Predict future scaling requirements using ML"""
        # Get relevant predictor
        predictor_key = f"{resource_type}_demand"

        if predictor_key not in self.traffic_predictors:
            # Create and train predictor
            predictor = TimeSeriesPredictor()

            # Train on historical data
            history = self.metrics_history.get(predictor_key, [])
            for entry in history[-168:]:  # Last week
                predictor.add_observation(entry["timestamp"], entry["value"])

            self.traffic_predictors[predictor_key] = predictor

        predictor = self.traffic_predictors[predictor_key]

        # Predict future demand
        future_timestamp = datetime.now() + timedelta(hours=time_horizon_hours)
        predicted_demand, confidence = predictor.predict(future_timestamp)

        # Calculate resource requirements
        current_capacity = self._get_current_capacity(resource_type)

        # Add safety margin
        safety_margin = 1.2
        required_capacity = int(predicted_demand * safety_margin)

        # Calculate cost impact
        cost_per_unit = self._get_resource_cost(resource_type)
        additional_units = max(0, required_capacity - current_capacity)
        cost_impact = additional_units * cost_per_unit * time_horizon_hours

        return PredictiveScalingRecommendation(
            resource_type=resource_type,
            current_value=current_capacity,
            predicted_requirement=required_capacity,
            time_horizon=timedelta(hours=time_horizon_hours),
            confidence=confidence,
            reasoning=f"Based on traffic patterns, expecting {predicted_demand:.0f} "
            f"{resource_type} demand in {time_horizon_hours} hours",
            cost_impact=cost_impact,
        )

    def _get_current_capacity(self, resource_type: str) -> int:
        """Get current resource capacity (simulated)"""
        capacity_map = {
            "instances": 5,
            "cpu_cores": 20,
            "memory_gb": 64,
            "connections": 1000,
        }
        return capacity_map.get(resource_type, 10)

    def _get_resource_cost(self, resource_type: str) -> float:
        """Get resource cost per unit per hour (simulated)"""
        cost_map = {
            "instances": 0.10,
            "cpu_cores": 0.05,
            "memory_gb": 0.01,
            "connections": 0.001,
        }
        return cost_map.get(resource_type, 0.01)

    async def detect_performance_regression(
        self, current_metrics: Dict[str, float], baseline_name: str = "production"
    ) -> Dict[str, Any]:
        """Detect performance regression compared to baseline"""
        if baseline_name not in self.baselines:
            # Create baseline from historical data
            await self._create_baseline(baseline_name)

        baseline = self.baselines.get(baseline_name)
        if not baseline:
            return {"regression_detected": False, "reason": "No baseline available"}

        regressions = []

        for metric_name, current_value in current_metrics.items():
            # Find corresponding baseline
            metric_baseline = None
            for b in self.baselines.values():
                if b.metric_name == metric_name:
                    metric_baseline = b
                    break

            if not metric_baseline:
                continue

            # Check for regression (> 10% degradation)
            if metric_baseline.mean > 0:
                degradation = (
                    (current_value - metric_baseline.mean) / metric_baseline.mean
                ) * 100

                if degradation > 10:
                    regressions.append(
                        {
                            "metric": metric_name,
                            "baseline_value": metric_baseline.mean,
                            "current_value": current_value,
                            "degradation_percent": degradation,
                            "severity": "high" if degradation > 25 else "medium",
                        }
                    )

        return {
            "regression_detected": len(regressions) > 0,
            "regressions": regressions,
            "recommendation": "Rollback deployment"
            if len(regressions) > 2
            else "Monitor closely",
        }

    async def _create_baseline(self, baseline_name: str):
        """Create performance baseline from historical data"""
        for metric_name, history in self.metrics_history.items():
            if len(history) < 100:
                continue

            values = [h["value"] for h in history[-1000:]]

            baseline = PerformanceBaseline(
                metric_name=metric_name,
                mean=statistics.mean(values),
                std_dev=statistics.stdev(values) if len(values) > 1 else 0,
                percentiles={
                    50: np.percentile(values, 50),
                    95: np.percentile(values, 95),
                    99: np.percentile(values, 99),
                },
                samples=len(values),
                period_start=history[-1000]["timestamp"],
                period_end=history[-1]["timestamp"],
            )

            self.baselines[f"{baseline_name}_{metric_name}"] = baseline

    async def get_optimization_recommendations(
        self, current_metrics: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        """Get optimization recommendations based on current metrics"""
        recommendations = []

        for rule_name, rule in self.optimization_rules.items():
            if rule["condition"](current_metrics):
                recommendations.append(
                    {
                        "type": rule_name,
                        "priority": "high" if "critical" in rule_name else "medium",
                        "actions": rule["recommendations"],
                        "expected_impact": "10-30% performance improvement",
                        "implementation_effort": "medium",
                    }
                )

        # ML-based recommendations
        if "latency_p99" in current_metrics:
            # Analyze latency patterns
            latency_history = self.metrics_history.get("latency_p99", [])
            if len(latency_history) > 100:
                values = [h["value"] for h in latency_history[-100:]]
                trend = values[-1] - statistics.mean(values[-50:-25])

                if trend > 50:  # Increasing latency trend
                    recommendations.append(
                        {
                            "type": "latency_optimization",
                            "priority": "high",
                            "actions": [
                                "Implement request coalescing",
                                "Add read replicas for database",
                                "Optimize N+1 queries",
                                "Enable query result caching",
                            ],
                            "expected_impact": "20-40% latency reduction",
                            "implementation_effort": "high",
                        }
                    )

        return recommendations

    async def _continuous_monitoring(self):
        """Continuous monitoring background task"""
        while True:
            try:
                # Simulate metric collection
                current_time = datetime.now()

                # Collect system metrics
                metrics = [
                    PerformanceMetric(
                        timestamp=current_time,
                        metric_name="latency_p99",
                        value=150 + random.uniform(-20, 50),
                        unit="ms",
                    ),
                    PerformanceMetric(
                        timestamp=current_time,
                        metric_name="requests_per_second",
                        value=1000 + random.uniform(-100, 200),
                        unit="rps",
                    ),
                    PerformanceMetric(
                        timestamp=current_time,
                        metric_name="cpu_usage",
                        value=45 + random.uniform(-10, 20),
                        unit="percent",
                    ),
                    PerformanceMetric(
                        timestamp=current_time,
                        metric_name="memory_usage",
                        value=60 + random.uniform(-5, 15),
                        unit="percent",
                    ),
                    PerformanceMetric(
                        timestamp=current_time,
                        metric_name="error_rate",
                        value=0.5 + random.uniform(-0.3, 1.0),
                        unit="percent",
                    ),
                ]

                # Ingest metrics
                for metric in metrics:
                    await self.ingest_metric(metric)

                await asyncio.sleep(60)  # Collect every minute

            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)

    async def _periodic_analysis(self):
        """Periodic analysis background task"""
        while True:
            try:
                await asyncio.sleep(300)  # Every 5 minutes

                # Perform periodic analysis
                current_metrics = self._get_current_metrics()

                # Check for regressions
                regression_result = await self.detect_performance_regression(
                    current_metrics
                )
                if regression_result["regression_detected"]:
                    logger.warning(
                        f"Performance regression detected: {regression_result}"
                    )

                # Get optimization recommendations
                recommendations = await self.get_optimization_recommendations(
                    current_metrics
                )
                if recommendations:
                    logger.info(f"Optimization opportunities: {recommendations}")

                # Predict scaling needs
                for resource in ["instances", "cpu_cores", "memory_gb"]:
                    scaling_rec = await self.predict_scaling_requirements(resource, 6)
                    if scaling_rec.predicted_requirement > scaling_rec.current_value:
                        logger.info(f"Scaling recommendation: {scaling_rec}")

            except Exception as e:
                logger.error(f"Analysis error: {e}")
                await asyncio.sleep(300)

    def _get_current_metrics(self) -> Dict[str, float]:
        """Get current metric values"""
        current_metrics = {}

        for metric_name, history in self.metrics_history.items():
            if history:
                current_metrics[metric_name] = history[-1]["value"]

        return current_metrics

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        current_metrics = self._get_current_metrics()

        # Calculate statistics
        stats = {}
        for metric_name, history in self.metrics_history.items():
            if len(history) > 10:
                values = [h["value"] for h in history[-100:]]
                stats[metric_name] = {
                    "current": values[-1] if values else 0,
                    "mean": statistics.mean(values),
                    "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
                    "min": min(values),
                    "max": max(values),
                    "trend": "increasing" if values[-1] > values[0] else "decreasing",
                }

        # Recent anomalies
        recent_anomalies = [
            {
                "type": a.type.value,
                "severity": a.severity,
                "metric": a.metric,
                "confidence": a.confidence,
                "detected_at": a.detected_at.isoformat(),
            }
            for a in self.anomalies[-10:]
        ]

        return {
            "timestamp": datetime.now().isoformat(),
            "metrics_summary": stats,
            "recent_anomalies": recent_anomalies,
            "anomaly_count_last_hour": len(
                [
                    a
                    for a in self.anomalies
                    if (datetime.now() - a.detected_at).total_seconds() < 3600
                ]
            ),
            "health_status": self._calculate_health_status(current_metrics),
            "optimization_potential": len(self.optimization_rules),
        }

    def _calculate_health_status(self, metrics: Dict[str, float]) -> str:
        """Calculate overall system health status"""
        issues = 0

        # Check against thresholds
        if metrics.get("error_rate", 0) > 2.0:
            issues += 2
        if metrics.get("latency_p99", 0) > 500:
            issues += 1
        if metrics.get("cpu_usage", 0) > 80:
            issues += 1
        if metrics.get("memory_usage", 0) > 85:
            issues += 1

        if issues == 0:
            return "healthy"
        elif issues <= 2:
            return "degraded"
        else:
            return "critical"

    async def shutdown(self):
        """Shutdown the agent gracefully"""
        logger.info("Shutting down Performance Analytics Agent")

        # Cancel background tasks
        if self._monitoring_task:
            self._monitoring_task.cancel()
        if self._analysis_task:
            self._analysis_task.cancel()

        # Wait for tasks to complete
        tasks = [t for t in [self._monitoring_task, self._analysis_task] if t]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        logger.info("Performance Analytics Agent shutdown complete")


# Example usage
async def example_performance_analysis():
    """Example performance analysis scenarios"""
    agent = PerformanceAnalyticsMLAgent()

    # Simulate metric ingestion
    for i in range(10):
        await agent.ingest_metric(
            PerformanceMetric(
                timestamp=datetime.now(),
                metric_name="latency_p99",
                value=100 + i * 50,  # Increasing latency
                unit="ms",
            )
        )
        await asyncio.sleep(0.1)

    # Get performance report
    report = agent.get_performance_report()
    print(f"Performance Report: {json.dumps(report, indent=2, default=str)}")

    # Predict scaling requirements
    scaling_rec = await agent.predict_scaling_requirements("instances", 24)
    print(f"Scaling Recommendation: {scaling_rec}")

    # Check for regressions
    current_metrics = {
        "latency_p99": 600,  # High latency
        "error_rate": 3.0,  # High error rate
        "cpu_usage": 85,  # High CPU
    }

    regression_result = await agent.detect_performance_regression(current_metrics)
    print(f"Regression Detection: {json.dumps(regression_result, indent=2)}")

    # Get optimization recommendations
    recommendations = await agent.get_optimization_recommendations(current_metrics)
    print(f"Optimization Recommendations: {json.dumps(recommendations, indent=2)}")

    # Shutdown
    await agent.shutdown()


if __name__ == "__main__":
    # Run example
    asyncio.run(example_performance_analysis())
