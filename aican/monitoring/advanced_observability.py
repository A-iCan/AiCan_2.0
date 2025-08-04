#!/usr/bin/env python3
"""
Advanced Observability System for Tu Agent
Implements comprehensive monitoring with distributed tracing, metrics, and alerting
Based on OpenTelemetry and industry best practices
"""

import asyncio
import json
import time
import logging
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict, deque
import uuid
import threading
from pathlib import Path
import statistics

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics collected"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class Span:
    """Distributed tracing span"""
    span_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    parent_span_id: Optional[str] = None
    operation_name: str = ""
    service_name: str = ""
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    tags: Dict[str, Any] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "ok"
    
    def finish(self):
        """Finish the span"""
        self.end_time = time.time()
    
    def add_tag(self, key: str, value: Any):
        """Add tag to span"""
        self.tags[key] = value
    
    def log(self, message: str, level: str = "info", **kwargs):
        """Add log entry to span"""
        self.logs.append({
            "timestamp": time.time(),
            "message": message,
            "level": level,
            **kwargs
        })
    
    def get_duration(self) -> float:
        """Get span duration in seconds"""
        if self.end_time:
            return self.end_time - self.start_time
        return time.time() - self.start_time


@dataclass
class Metric:
    """Metric data point"""
    name: str
    value: float
    metric_type: MetricType
    timestamp: float = field(default_factory=time.time)
    tags: Dict[str, str] = field(default_factory=dict)
    help_text: str = ""


@dataclass
class Alert:
    """Alert definition and state"""
    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    severity: AlertSeverity = AlertSeverity.MEDIUM
    condition: str = ""
    threshold: float = 0.0
    metric_name: str = ""
    is_active: bool = False
    triggered_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    tags: Dict[str, str] = field(default_factory=dict)


class DistributedTracer:
    """Distributed tracing system"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.active_spans: Dict[str, Span] = {}
        self.completed_spans: deque = deque(maxlen=10000)
        self.traces: Dict[str, List[Span]] = defaultdict(list)
        self._lock = threading.RLock()
    
    def start_span(self, operation_name: str, parent_span: Optional[Span] = None) -> Span:
        """Start a new span"""
        span = Span(
            operation_name=operation_name,
            service_name=self.service_name,
            parent_span_id=parent_span.span_id if parent_span else None,
            trace_id=parent_span.trace_id if parent_span else str(uuid.uuid4())
        )
        
        with self._lock:
            self.active_spans[span.span_id] = span
            self.traces[span.trace_id].append(span)
        
        return span
    
    def finish_span(self, span: Span):
        """Finish a span"""
        span.finish()
        
        with self._lock:
            if span.span_id in self.active_spans:
                del self.active_spans[span.span_id]
            self.completed_spans.append(span)
    
    def get_trace(self, trace_id: str) -> List[Span]:
        """Get all spans for a trace"""
        return self.traces.get(trace_id, [])
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get tracing metrics"""
        with self._lock:
            completed_spans_list = list(self.completed_spans)
        
        if not completed_spans_list:
            return {
                "total_spans": 0,
                "active_spans": len(self.active_spans),
                "avg_duration": 0,
                "traces_count": len(self.traces)
            }
        
        durations = [span.get_duration() for span in completed_spans_list if span.end_time]
        
        return {
            "total_spans": len(completed_spans_list),
            "active_spans": len(self.active_spans),
            "avg_duration": statistics.mean(durations) if durations else 0,
            "p95_duration": statistics.quantiles(durations, n=20)[18] if len(durations) > 20 else 0,
            "traces_count": len(self.traces),
            "error_rate": len([s for s in completed_spans_list if s.status == "error"]) / len(completed_spans_list)
        }


class MetricsCollector:
    """Advanced metrics collection system"""
    
    def __init__(self):
        self.metrics: Dict[str, List[Metric]] = defaultdict(list)
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._lock = threading.RLock()
    
    def counter(self, name: str, value: float = 1.0, tags: Dict[str, str] = None):
        """Increment counter metric"""
        with self._lock:
            self.counters[name] += value
            
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.COUNTER,
            tags=tags or {}
        )
        
        with self._lock:
            self.metrics[name].append(metric)
    
    def gauge(self, name: str, value: float, tags: Dict[str, str] = None):
        """Set gauge metric"""
        with self._lock:
            self.gauges[name] = value
            
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.GAUGE,
            tags=tags or {}
        )
        
        with self._lock:
            self.metrics[name].append(metric)
    
    def histogram(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record histogram metric"""
        with self._lock:
            self.histograms[name].append(value)
            
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.HISTOGRAM,
            tags=tags or {}
        )
        
        with self._lock:
            self.metrics[name].append(metric)
    
    def get_counter(self, name: str) -> float:
        """Get counter value"""
        with self._lock:
            return self.counters.get(name, 0.0)
    
    def get_gauge(self, name: str) -> float:
        """Get gauge value"""
        with self._lock:
            return self.gauges.get(name, 0.0)
    
    def get_histogram_stats(self, name: str) -> Dict[str, float]:
        """Get histogram statistics"""
        with self._lock:
            values = list(self.histograms.get(name, []))
        
        if not values:
            return {"count": 0, "avg": 0, "min": 0, "max": 0, "p50": 0, "p95": 0, "p99": 0}
        
        sorted_values = sorted(values)
        count = len(sorted_values)
        
        return {
            "count": count,
            "avg": statistics.mean(sorted_values),
            "min": min(sorted_values),
            "max": max(sorted_values),
            "p50": statistics.median(sorted_values),
            "p95": sorted_values[int(0.95 * count)] if count > 20 else max(sorted_values),
            "p99": sorted_values[int(0.99 * count)] if count > 100 else max(sorted_values)
        }
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all metrics summary"""
        summary = {
            "counters": dict(self.counters),
            "gauges": dict(self.gauges),
            "histograms": {}
        }
        
        for name in self.histograms.keys():
            summary["histograms"][name] = self.get_histogram_stats(name)
        
        return summary


class AlertManager:
    """Intelligent alerting system"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.alerts: Dict[str, Alert] = {}
        self.alert_rules: List[Dict[str, Any]] = []
        self.notification_handlers: List[Callable] = []
        self.alert_history: deque = deque(maxlen=1000)
        self._lock = threading.RLock()
    
    def add_alert_rule(self, 
                      name: str,
                      description: str,
                      metric_name: str,
                      condition: str,  # "gt", "lt", "eq"
                      threshold: float,
                      severity: AlertSeverity = AlertSeverity.MEDIUM,
                      tags: Dict[str, str] = None):
        """Add alert rule"""
        rule = {
            "name": name,
            "description": description,
            "metric_name": metric_name,
            "condition": condition,
            "threshold": threshold,
            "severity": severity,
            "tags": tags or {}
        }
        
        self.alert_rules.append(rule)
        logger.info(f"Added alert rule: {name}")
    
    def add_notification_handler(self, handler: Callable):
        """Add notification handler"""
        self.notification_handlers.append(handler)
    
    async def check_alerts(self):
        """Check all alert rules"""
        current_time = datetime.utcnow()
        
        for rule in self.alert_rules:
            await self._evaluate_alert_rule(rule, current_time)
    
    async def _evaluate_alert_rule(self, rule: Dict[str, Any], current_time: datetime):
        """Evaluate individual alert rule"""
        metric_name = rule["metric_name"]
        condition = rule["condition"]
        threshold = rule["threshold"]
        
        # Get current metric value
        current_value = None
        
        if metric_name in self.metrics_collector.counters:
            current_value = self.metrics_collector.get_counter(metric_name)
        elif metric_name in self.metrics_collector.gauges:
            current_value = self.metrics_collector.get_gauge(metric_name)
        elif metric_name in self.metrics_collector.histograms:
            stats = self.metrics_collector.get_histogram_stats(metric_name)
            current_value = stats.get("avg", 0)
        
        if current_value is None:
            return
        
        # Evaluate condition
        alert_triggered = False
        
        if condition == "gt" and current_value > threshold:
            alert_triggered = True
        elif condition == "lt" and current_value < threshold:
            alert_triggered = True
        elif condition == "eq" and current_value == threshold:
            alert_triggered = True
        
        alert_id = f"{rule['name']}_{metric_name}"
        
        with self._lock:
            existing_alert = self.alerts.get(alert_id)
            
            if alert_triggered and (not existing_alert or not existing_alert.is_active):
                # Trigger new alert
                alert = Alert(
                    alert_id=alert_id,
                    name=rule["name"],
                    description=rule["description"],
                    severity=rule["severity"],
                    condition=f"{metric_name} {condition} {threshold}",
                    threshold=threshold,
                    metric_name=metric_name,
                    is_active=True,
                    triggered_at=current_time,
                    tags=rule["tags"]
                )
                
                self.alerts[alert_id] = alert
                self.alert_history.append(alert)
                
                # Send notifications
                await self._send_alert_notifications(alert, current_value)
                
                logger.warning(f"Alert triggered: {alert.name} - {alert.description}")
            
            elif not alert_triggered and existing_alert and existing_alert.is_active:
                # Resolve alert
                existing_alert.is_active = False
                existing_alert.resolved_at = current_time
                
                logger.info(f"Alert resolved: {existing_alert.name}")
    
    async def _send_alert_notifications(self, alert: Alert, current_value: float):
        """Send alert notifications"""
        notification_data = {
            "alert_id": alert.alert_id,
            "name": alert.name,
            "description": alert.description,
            "severity": alert.severity.value,
            "current_value": current_value,
            "threshold": alert.threshold,
            "triggered_at": alert.triggered_at.isoformat() if alert.triggered_at else None,
            "tags": alert.tags
        }
        
        for handler in self.notification_handlers:
            try:
                await handler(notification_data)
            except Exception as e:
                logger.error(f"Notification handler failed: {e}")
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts"""
        with self._lock:
            return [alert for alert in self.alerts.values() if alert.is_active]
    
    def get_alert_summary(self) -> Dict[str, Any]:
        """Get alert system summary"""
        active_alerts = self.get_active_alerts()
        
        severity_counts = defaultdict(int)
        for alert in active_alerts:
            severity_counts[alert.severity.value] += 1
        
        return {
            "total_rules": len(self.alert_rules),
            "active_alerts": len(active_alerts),
            "severity_breakdown": dict(severity_counts),
            "alert_history_count": len(self.alert_history)
        }


class AdvancedObservabilitySystem:
    """Comprehensive observability system for Tu Agent"""
    
    def __init__(self, service_name: str = "tu_agent_orchestrator"):
        self.service_name = service_name
        self.tracer = DistributedTracer(service_name)
        self.metrics = MetricsCollector()
        self.alert_manager = AlertManager(self.metrics)
        
        # Performance tracking
        self.performance_tracker = {
            "approval_requests": deque(maxlen=1000),
            "response_times": deque(maxlen=1000),
            "error_counts": defaultdict(int),
            "throughput": deque(maxlen=100)
        }
        
        # Health status
        self.health_status = {
            "status": "healthy",
            "last_check": datetime.utcnow(),
            "issues": []
        }
        
        self._monitoring_task = None
        self._running = False
        
        # Initialize default alert rules
        self._setup_default_alerts()
    
    def _setup_default_alerts(self):
        """Setup default alert rules"""
        # High error rate alert
        self.alert_manager.add_alert_rule(
            name="High Error Rate",
            description="Error rate exceeds 5%",
            metric_name="error_rate",
            condition="gt",
            threshold=0.05,
            severity=AlertSeverity.HIGH
        )
        
        # High response time alert
        self.alert_manager.add_alert_rule(
            name="High Response Time",
            description="Average response time exceeds 2 seconds",
            metric_name="response_time_avg",
            condition="gt",
            threshold=2.0,
            severity=AlertSeverity.MEDIUM
        )
        
        # Low throughput alert
        self.alert_manager.add_alert_rule(
            name="Low Throughput",
            description="Request throughput below 10 req/min",
            metric_name="throughput_per_minute",
            condition="lt",
            threshold=10.0,
            severity=AlertSeverity.MEDIUM
        )
        
        # Circuit breaker open alert
        self.alert_manager.add_alert_rule(
            name="Circuit Breaker Open",
            description="Circuit breaker is open",
            metric_name="circuit_breaker_open_count",
            condition="gt",
            threshold=0,
            severity=AlertSeverity.CRITICAL
        )
    
    async def start_monitoring(self, check_interval: int = 30):
        """Start continuous monitoring"""
        self._running = True
        self._monitoring_task = asyncio.create_task(
            self._monitoring_loop(check_interval)
        )
        logger.info("Advanced observability monitoring started")
    
    async def stop_monitoring(self):
        """Stop monitoring"""
        self._running = False
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("Advanced observability monitoring stopped")
    
    async def _monitoring_loop(self, check_interval: int):
        """Main monitoring loop"""
        while self._running:
            try:
                # Update performance metrics
                await self._update_performance_metrics()
                
                # Check health status
                await self._check_system_health()
                
                # Evaluate alerts
                await self.alert_manager.check_alerts()
                
                # Wait for next check
                await asyncio.sleep(check_interval)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(check_interval)
    
    async def _update_performance_metrics(self):
        """Update performance metrics"""
        current_time = time.time()
        
        # Calculate throughput (requests per minute)
        recent_requests = [
            req for req in self.performance_tracker["approval_requests"]
            if current_time - req < 60  # Last minute
        ]
        throughput = len(recent_requests)
        self.performance_tracker["throughput"].append(throughput)
        self.metrics.gauge("throughput_per_minute", throughput)
        
        # Calculate average response time
        if self.performance_tracker["response_times"]:
            avg_response_time = statistics.mean(self.performance_tracker["response_times"])
            self.metrics.gauge("response_time_avg", avg_response_time)
        
        # Calculate error rate
        total_requests = len(self.performance_tracker["approval_requests"])
        total_errors = sum(self.performance_tracker["error_counts"].values())
        
        if total_requests > 0:
            error_rate = total_errors / total_requests
            self.metrics.gauge("error_rate", error_rate)
    
    async def _check_system_health(self):
        """Check overall system health"""
        issues = []
        
        # Check active alerts
        active_alerts = self.alert_manager.get_active_alerts()
        critical_alerts = [a for a in active_alerts if a.severity == AlertSeverity.CRITICAL]
        
        if critical_alerts:
            issues.append(f"{len(critical_alerts)} critical alerts active")
        
        # Check tracer metrics
        tracer_metrics = self.tracer.get_metrics()
        if tracer_metrics["error_rate"] > 0.1:
            issues.append(f"High trace error rate: {tracer_metrics['error_rate']:.2%}")
        
        # Update health status
        self.health_status = {
            "status": "unhealthy" if issues else "healthy",
            "last_check": datetime.utcnow(),
            "issues": issues
        }
        
        # Update health metric
        health_score = 1.0 if not issues else max(0.0, 1.0 - len(issues) * 0.2)
        self.metrics.gauge("system_health_score", health_score)
    
    def record_approval_request(self, request_id: str, operation_type: str):
        """Record approval request"""
        self.performance_tracker["approval_requests"].append(time.time())
        self.metrics.counter("approval_requests_total", tags={"operation_type": operation_type})
        
        # Start span for tracing
        span = self.tracer.start_span(f"approval_request_{operation_type}")
        span.add_tag("request_id", request_id)
        span.add_tag("operation_type", operation_type)
        
        return span
    
    def record_approval_response(self, span: Span, success: bool, response_time: float):
        """Record approval response"""
        self.performance_tracker["response_times"].append(response_time)
        self.metrics.histogram("approval_response_time", response_time)
        
        if success:
            self.metrics.counter("approval_requests_successful")
            span.add_tag("success", True)
        else:
            self.metrics.counter("approval_requests_failed")
            self.performance_tracker["error_counts"]["approval_failure"] += 1
            span.add_tag("success", False)
            span.status = "error"
        
        span.finish()
        self.tracer.finish_span(span)
    
    def record_circuit_breaker_event(self, breaker_name: str, state: str):
        """Record circuit breaker state change"""
        self.metrics.counter(f"circuit_breaker_{state}", tags={"breaker": breaker_name})
        
        if state == "open":
            self.metrics.gauge("circuit_breaker_open_count", 1)
        elif state == "closed":
            self.metrics.gauge("circuit_breaker_open_count", 0)
    
    def record_cache_operation(self, operation: str, hit: bool):
        """Record cache operation"""
        self.metrics.counter(f"cache_{operation}_total")
        
        if hit:
            self.metrics.counter(f"cache_{operation}_hits")
        else:
            self.metrics.counter(f"cache_{operation}_misses")
    
    async def get_comprehensive_metrics(self) -> Dict[str, Any]:
        """Get comprehensive observability metrics"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "service": self.service_name,
            "health": self.health_status,
            "metrics": self.metrics.get_all_metrics(),
            "tracing": self.tracer.get_metrics(),
            "alerts": self.alert_manager.get_alert_summary(),
            "performance": {
                "total_requests": len(self.performance_tracker["approval_requests"]),
                "avg_response_time": statistics.mean(self.performance_tracker["response_times"]) 
                                  if self.performance_tracker["response_times"] else 0,
                "current_throughput": self.performance_tracker["throughput"][-1] 
                                   if self.performance_tracker["throughput"] else 0,
                "error_counts": dict(self.performance_tracker["error_counts"])
            }
        }
    
    async def export_metrics_prometheus(self) -> str:
        """Export metrics in Prometheus format"""
        metrics_data = self.metrics.get_all_metrics()
        prometheus_lines = []
        
        # Counters
        for name, value in metrics_data["counters"].items():
            prometheus_lines.append(f'# TYPE {name} counter')
            prometheus_lines.append(f'{name} {value}')
        
        # Gauges
        for name, value in metrics_data["gauges"].items():
            prometheus_lines.append(f'# TYPE {name} gauge')
            prometheus_lines.append(f'{name} {value}')
        
        # Histograms
        for name, stats in metrics_data["histograms"].items():
            prometheus_lines.append(f'# TYPE {name} histogram')
            prometheus_lines.append(f'{name}_count {stats["count"]}')
            prometheus_lines.append(f'{name}_sum {stats["avg"] * stats["count"]}')
            prometheus_lines.append(f'{name}_bucket{{le="0.5"}} {stats["p50"]}')
            prometheus_lines.append(f'{name}_bucket{{le="0.95"}} {stats["p95"]}')
            prometheus_lines.append(f'{name}_bucket{{le="0.99"}} {stats["p99"]}')
            prometheus_lines.append(f'{name}_bucket{{le="+Inf"}} {stats["count"]}')
        
        return '\n'.join(prometheus_lines)


# Factory function
def create_observability_system(service_name: str = "tu_agent_orchestrator") -> AdvancedObservabilitySystem:
    """Create advanced observability system"""
    return AdvancedObservabilitySystem(service_name)


# Example notification handler
async def log_alert_notification(alert_data: Dict[str, Any]):
    """Example alert notification handler"""
    logger.warning(f"ALERT: {alert_data['name']} - {alert_data['description']} "
                  f"(Current: {alert_data['current_value']}, Threshold: {alert_data['threshold']})")


if __name__ == "__main__":
    # Example usage
    async def test_observability():
        obs = create_observability_system()
        obs.alert_manager.add_notification_handler(log_alert_notification)
        
        await obs.start_monitoring(check_interval=10)
        
        # Simulate some operations
        span = obs.record_approval_request("req_001", "CODE_GENERATION")
        await asyncio.sleep(0.1)  # Simulate processing
        obs.record_approval_response(span, True, 0.1)
        
        # Record some metrics
        obs.record_cache_operation("get", True)
        obs.record_circuit_breaker_event("approval_processing", "closed")
        
        # Wait for monitoring
        await asyncio.sleep(15)
        
        # Get metrics
        metrics = await obs.get_comprehensive_metrics()
        print(json.dumps(metrics, indent=2))
        
        await obs.stop_monitoring()
    
    asyncio.run(test_observability())