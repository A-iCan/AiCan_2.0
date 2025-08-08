#!/usr/bin/env python3
"""
Performance Tracker Module
Tracks and analyzes system performance metrics for optimization
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import numpy as np
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetric:
    """Individual performance metric"""
    name: str
    value: float
    timestamp: datetime
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class PerformanceSnapshot:
    """Snapshot of system performance at a point in time"""
    timestamp: datetime
    metrics: Dict[str, float]
    system_health: str
    alerts: List[str] = field(default_factory=list)

class PerformanceTracker:
    """
    Comprehensive performance tracking system for monitoring
    agent efficiency, resource usage, and system health
    """
    
    def __init__(self, max_history_size: int = 10000):
        self.max_history_size = max_history_size
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_history_size))
        self.performance_snapshots: deque = deque(maxlen=1000)
        self.alert_thresholds: Dict[str, Dict[str, float]] = {
            'cpu_usage': {'warning': 80.0, 'critical': 95.0},
            'memory_usage': {'warning': 85.0, 'critical': 95.0},
            'response_time': {'warning': 1000.0, 'critical': 5000.0},
            'error_rate': {'warning': 5.0, 'critical': 10.0},
            'agent_efficiency': {'warning': 70.0, 'critical': 50.0}
        }
        
    async def record_metric(self, name: str, value: float, unit: str = "", tags: Dict[str, str] = None):
        """Record a performance metric"""
        metric = PerformanceMetric(
            name=name,
            value=value,
            timestamp=datetime.now(),
            unit=unit,
            tags=tags or {}
        )
        
        self.metrics_history[name].append(metric)
        
        # Check for alerts
        await self._check_alerts(metric)
    
    async def get_metric_summary(self, metric_name: str, time_window: timedelta = None) -> Dict[str, float]:
        """Get summary statistics for a metric"""
        if metric_name not in self.metrics_history:
            return {}
        
        metrics = list(self.metrics_history[metric_name])
        
        if time_window:
            cutoff_time = datetime.now() - time_window
            metrics = [m for m in metrics if m.timestamp >= cutoff_time]
        
        if not metrics:
            return {}
        
        values = [m.value for m in metrics]
        
        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'mean': np.mean(values),
            'median': np.median(values),
            'std': np.std(values),
            'p90': np.percentile(values, 90),
            'p95': np.percentile(values, 95),
            'p99': np.percentile(values, 99)
        }
    
    async def create_performance_snapshot(self) -> PerformanceSnapshot:
        """Create a comprehensive performance snapshot"""
        current_metrics = {}
        alerts = []
        
        # Collect latest metrics
        for metric_name, history in self.metrics_history.items():
            if history:
                current_metrics[metric_name] = history[-1].value
                
                # Check for alerts
                if metric_name in self.alert_thresholds:
                    thresholds = self.alert_thresholds[metric_name]
                    value = history[-1].value
                    
                    if value >= thresholds.get('critical', float('inf')):
                        alerts.append(f"CRITICAL: {metric_name} is {value:.1f}")
                    elif value >= thresholds.get('warning', float('inf')):
                        alerts.append(f"WARNING: {metric_name} is {value:.1f}")
        
        # Determine system health
        system_health = "excellent"
        if any("CRITICAL" in alert for alert in alerts):
            system_health = "critical"
        elif any("WARNING" in alert for alert in alerts):
            system_health = "warning"
        elif len(current_metrics) < 5:
            system_health = "unknown"
        
        snapshot = PerformanceSnapshot(
            timestamp=datetime.now(),
            metrics=current_metrics,
            system_health=system_health,
            alerts=alerts
        )
        
        self.performance_snapshots.append(snapshot)
        return snapshot
    
    async def _check_alerts(self, metric: PerformanceMetric):
        """Check if metric triggers any alerts"""
        if metric.name in self.alert_thresholds:
            thresholds = self.alert_thresholds[metric.name]
            
            if metric.value >= thresholds.get('critical', float('inf')):
                logger.critical(f"CRITICAL ALERT: {metric.name} = {metric.value:.1f}{metric.unit}")
            elif metric.value >= thresholds.get('warning', float('inf')):
                logger.warning(f"WARNING: {metric.name} = {metric.value:.1f}{metric.unit}")
    
    async def get_performance_trend(self, metric_name: str, time_window: timedelta = None) -> Dict[str, Any]:
        """Analyze performance trend for a metric"""
        if metric_name not in self.metrics_history:
            return {'trend': 'no_data', 'confidence': 0.0}
        
        metrics = list(self.metrics_history[metric_name])
        
        if time_window:
            cutoff_time = datetime.now() - time_window
            metrics = [m for m in metrics if m.timestamp >= cutoff_time]
        
        if len(metrics) < 3:
            return {'trend': 'insufficient_data', 'confidence': 0.0}
        
        # Calculate trend using linear regression
        values = [m.value for m in metrics]
        x = np.arange(len(values))
        
        # Simple linear regression
        slope, intercept = np.polyfit(x, values, 1)
        
        # Determine trend direction
        if abs(slope) < 0.01:  # Very small slope
            trend = 'stable'
        elif slope > 0:
            trend = 'increasing'
        else:
            trend = 'decreasing'
        
        # Calculate confidence based on R-squared
        y_pred = slope * x + intercept
        ss_res = np.sum((values - y_pred) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
        
        return {
            'trend': trend,
            'slope': slope,
            'confidence': max(0, min(r_squared, 1.0)),
            'data_points': len(values),
            'time_span': (metrics[-1].timestamp - metrics[0].timestamp).total_seconds()
        }