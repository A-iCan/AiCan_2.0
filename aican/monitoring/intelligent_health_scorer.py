"""
Intelligent Health Scoring System

Research-backed adaptive health scoring that considers system context,
business impact, and trending patterns rather than static thresholds.
"""

import json
import logging
import math
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

logger = logging.getLogger(__name__)


@dataclass
class HealthMetric:
    """Individual health metric with context"""

    name: str
    value: float
    weight: float
    trend: float  # Rate of change
    severity_level: str  # "normal", "warning", "critical"
    business_impact: float  # 0.0-1.0


@dataclass
class SystemContext:
    """System context for intelligent scoring"""

    workload_intensity: float  # Current workload vs baseline
    time_of_day_factor: float  # Expected load based on time
    recovery_capability: float  # System's ability to recover
    external_dependencies: Dict[str, bool]  # Status of external services


class IntelligentHealthScorer:
    """Advanced health scoring using research-backed algorithms"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.history_window = 50  # Keep last 50 measurements
        self.metric_history = {}
        self.baseline_metrics = {}
        self.last_context_update = 0

        # Research-backed weights for different metrics
        self.metric_weights = {
            "memory_percent": 0.35,
            "cpu_percent": 0.25,
            "process_health": 0.25,
            "disk_percent": 0.10,
            "network_health": 0.05,
        }

        # Adaptive thresholds based on system context
        self.adaptive_thresholds = {
            "memory": {"warning": 75, "critical": 85},
            "cpu": {"warning": 70, "critical": 85},
            "disk": {"warning": 80, "critical": 90},
        }

    def calculate_intelligent_score(
        self, raw_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate intelligent health score with context awareness"""

        # Update metric history
        self._update_history(raw_metrics)

        # Get system context
        context = self._analyze_system_context(raw_metrics)

        # Calculate individual metric scores
        metric_scores = []

        # Memory health with trend analysis
        memory_metric = self._score_memory_health(raw_metrics, context)
        metric_scores.append(memory_metric)

        # CPU health with workload context
        cpu_metric = self._score_cpu_health(raw_metrics, context)
        metric_scores.append(cpu_metric)

        # Process health with dependency analysis
        process_metric = self._score_process_health(raw_metrics, context)
        metric_scores.append(process_metric)

        # Disk health
        disk_metric = self._score_disk_health(raw_metrics, context)
        metric_scores.append(disk_metric)

        # Calculate composite score using research-backed formula
        composite_score = self._calculate_composite_score(metric_scores, context)

        # Apply temporal smoothing to prevent score oscillation
        smoothed_score = self._apply_temporal_smoothing(composite_score)

        # Determine status with hysteresis
        status = self._determine_status_with_hysteresis(smoothed_score)

        return {
            "score": smoothed_score,
            "intelligent_score": smoothed_score,
            "status": status,
            "factors": {
                m.name: {
                    "score": m.value,
                    "trend": m.trend,
                    "severity": m.severity_level,
                    "business_impact": m.business_impact,
                }
                for m in metric_scores
            },
            "system_context": {
                "workload_intensity": context.workload_intensity,
                "recovery_capability": context.recovery_capability,
                "time_factor": context.time_of_day_factor,
            },
            "recommendations": self._generate_recommendations(metric_scores, context),
        }

    def _update_history(self, metrics: Dict[str, Any]):
        """Update historical metrics for trend analysis"""
        timestamp = time.time()

        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                if key not in self.metric_history:
                    self.metric_history[key] = deque(maxlen=self.history_window)

                self.metric_history[key].append(
                    {"timestamp": timestamp, "value": value}
                )

    def _analyze_system_context(self, metrics: Dict[str, Any]) -> SystemContext:
        """Analyze system context for intelligent scoring"""

        # Calculate workload intensity based on CPU and memory trends
        cpu_trend = self._calculate_trend("cpu_percent")
        memory_trend = self._calculate_trend("memory", "percent")
        workload_intensity = min(1.0, max(0.0, (cpu_trend + memory_trend) / 2 + 0.5))

        # Time-of-day factor (simplified - in production, use historical patterns)
        hour = datetime.now().hour
        if 6 <= hour <= 22:  # Business hours
            time_factor = 1.0
        else:  # Off hours
            time_factor = 0.7

        # Recovery capability based on available resources
        memory_available = metrics.get("memory", {}).get("available", 0)
        total_memory = metrics.get("memory", {}).get("total", 1)
        memory_headroom = memory_available / total_memory

        cpu_current = metrics.get("cpu_percent", 100)
        cpu_headroom = (100 - cpu_current) / 100

        recovery_capability = (memory_headroom + cpu_headroom) / 2

        # External dependencies (simplified check)
        external_deps = {
            "disk_io": metrics.get("disk", {}).get("percent", 0) < 95,
            "network": True,  # Simplified - would check actual network health
        }

        return SystemContext(
            workload_intensity=workload_intensity,
            time_of_day_factor=time_factor,
            recovery_capability=recovery_capability,
            external_dependencies=external_deps,
        )

    def _calculate_trend(
        self, metric_path: str, sub_key: Optional[str] = None
    ) -> float:
        """Calculate trend for a metric (rate of change)"""
        history_key = f"{metric_path}_{sub_key}" if sub_key else metric_path

        if (
            history_key not in self.metric_history
            or len(self.metric_history[history_key]) < 3
        ):
            return 0.0

        history = list(self.metric_history[history_key])
        recent_values = [h["value"] for h in history[-5:]]  # Last 5 measurements

        if len(recent_values) < 2:
            return 0.0

        # Simple linear trend calculation
        x = list(range(len(recent_values)))
        y = recent_values

        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(x[i] * y[i] for i in range(n))
        sum_x_squared = sum(x[i] ** 2 for i in range(n))

        if n * sum_x_squared - sum_x**2 == 0:
            return 0.0

        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x_squared - sum_x**2)
        return slope

    def _score_memory_health(
        self, metrics: Dict[str, Any], context: SystemContext
    ) -> HealthMetric:
        """Score memory health with intelligent analysis"""
        memory_percent = metrics.get("memory", {}).get("percent", 0)
        memory_trend = self._calculate_trend("memory", "percent")

        # Adaptive thresholds based on context
        if context.workload_intensity > 0.8:
            # High workload - be more lenient
            warning_threshold = 80
            critical_threshold = 90
        elif context.time_of_day_factor < 0.8:
            # Off hours - be more strict
            warning_threshold = 70
            critical_threshold = 80
        else:
            warning_threshold = 75
            critical_threshold = 85

        # Base score calculation
        if memory_percent < warning_threshold:
            base_score = 100 - (memory_percent / warning_threshold) * 30
            severity = "normal"
        elif memory_percent < critical_threshold:
            base_score = (
                70
                - (
                    (memory_percent - warning_threshold)
                    / (critical_threshold - warning_threshold)
                )
                * 40
            )
            severity = "warning"
        else:
            base_score = 30 - min(30, (memory_percent - critical_threshold) * 2)
            severity = "critical"

        # Adjust for trend
        if memory_trend > 2:  # Rising quickly
            base_score -= 15
            severity = "critical" if severity == "warning" else severity
        elif memory_trend < -1:  # Improving
            base_score += 10

        # Business impact assessment
        if severity == "critical":
            business_impact = 0.9
        elif severity == "warning":
            business_impact = 0.5
        else:
            business_impact = 0.1

        return HealthMetric(
            name="memory",
            value=max(0, min(100, base_score)),
            weight=self.metric_weights["memory_percent"],
            trend=memory_trend,
            severity_level=severity,
            business_impact=business_impact,
        )

    def _score_cpu_health(
        self, metrics: Dict[str, Any], context: SystemContext
    ) -> HealthMetric:
        """Score CPU health with workload context"""
        cpu_percent = metrics.get("cpu_percent", 0)
        cpu_trend = self._calculate_trend("cpu_percent")

        # Context-aware scoring
        expected_cpu = 50 * context.workload_intensity * context.time_of_day_factor
        cpu_deviation = abs(cpu_percent - expected_cpu)

        # Base score
        if cpu_percent < 70:
            base_score = 100 - (cpu_percent / 70) * 20
            severity = "normal"
        elif cpu_percent < 85:
            base_score = 80 - ((cpu_percent - 70) / 15) * 50
            severity = "warning"
        else:
            base_score = 30 - min(30, (cpu_percent - 85) * 3)
            severity = "critical"

        # Adjust for context
        if cpu_deviation < 10:  # CPU matches expected workload
            base_score += 10
        elif cpu_deviation > 30:  # Unexpected CPU usage
            base_score -= 15

        # Trend adjustment
        if cpu_trend > 5:  # Rapidly increasing
            base_score -= 10
        elif cpu_trend < -2:  # Decreasing
            base_score += 5

        business_impact = (
            0.8 if severity == "critical" else 0.4 if severity == "warning" else 0.1
        )

        return HealthMetric(
            name="cpu",
            value=max(0, min(100, base_score)),
            weight=self.metric_weights["cpu_percent"],
            trend=cpu_trend,
            severity_level=severity,
            business_impact=business_impact,
        )

    def _score_process_health(
        self, metrics: Dict[str, Any], context: SystemContext
    ) -> HealthMetric:
        """Score process health with dependency analysis"""
        process_status = metrics.get("process_status", {})

        critical_processes = [
            "enhanced_health_monitor",
            "start_tu_agent_simple",
            "deploy_code_improver",
            "workflow_manager",
        ]

        running_critical = sum(
            1
            for proc in critical_processes
            if process_status.get(proc, {}).get("running", False)
        )
        total_critical = len(critical_processes)

        process_health_ratio = (
            running_critical / total_critical if total_critical > 0 else 1.0
        )

        if process_health_ratio == 1.0:
            base_score = 100
            severity = "normal"
            business_impact = 0.0
        elif process_health_ratio >= 0.75:
            base_score = 85
            severity = "warning"
            business_impact = 0.3
        elif process_health_ratio >= 0.5:
            base_score = 50
            severity = "warning"
            business_impact = 0.6
        else:
            base_score = 20
            severity = "critical"
            business_impact = 0.9

        # Adjust for recovery capability
        if context.recovery_capability > 0.7 and severity != "normal":
            base_score += 15  # Good recovery chances

        return HealthMetric(
            name="processes",
            value=max(0, min(100, base_score)),
            weight=self.metric_weights["process_health"],
            trend=0.0,  # Would calculate based on process restart history
            severity_level=severity,
            business_impact=business_impact,
        )

    def _score_disk_health(
        self, metrics: Dict[str, Any], context: SystemContext
    ) -> HealthMetric:
        """Score disk health"""
        disk_percent = metrics.get("disk", {}).get("percent", 0)

        if disk_percent < 80:
            base_score = 100 - (disk_percent / 80) * 20
            severity = "normal"
            business_impact = 0.0
        elif disk_percent < 90:
            base_score = 80 - ((disk_percent - 80) / 10) * 50
            severity = "warning"
            business_impact = 0.3
        else:
            base_score = 30 - min(30, (disk_percent - 90) * 7)
            severity = "critical"
            business_impact = 0.7

        return HealthMetric(
            name="disk",
            value=max(0, min(100, base_score)),
            weight=self.metric_weights["disk_percent"],
            trend=0.0,
            severity_level=severity,
            business_impact=business_impact,
        )

    def _calculate_composite_score(
        self, metrics: List[HealthMetric], context: SystemContext
    ) -> float:
        """Calculate composite score using research-backed formula"""

        # Weighted average with business impact adjustment
        weighted_sum = 0.0
        total_weight = 0.0
        max_business_impact = 0.0

        for metric in metrics:
            # Adjust weight based on business impact
            adjusted_weight = metric.weight * (1.0 + metric.business_impact * 0.5)
            weighted_sum += metric.value * adjusted_weight
            total_weight += adjusted_weight
            max_business_impact = max(max_business_impact, metric.business_impact)

        base_score = weighted_sum / total_weight if total_weight > 0 else 50

        # Apply context adjustments
        context_multiplier = 1.0

        # Recovery capability adjustment
        if context.recovery_capability > 0.8:
            context_multiplier += 0.1  # Boost score if recovery is good
        elif context.recovery_capability < 0.3:
            context_multiplier -= 0.2  # Penalize if recovery is poor

        # Workload context
        if context.workload_intensity > 0.9:
            context_multiplier += 0.05  # Slight boost under high load

        # Business impact penalty
        business_penalty = max_business_impact * 20  # Up to 20 point penalty

        final_score = (base_score * context_multiplier) - business_penalty

        return max(0, min(100, final_score))

    def _apply_temporal_smoothing(self, current_score: float) -> float:
        """Apply temporal smoothing to prevent score oscillation"""
        smoothing_factor = 0.3  # Adjust based on requirements

        if not hasattr(self, "_last_score"):
            self._last_score = current_score
            return current_score

        smoothed = (
            smoothing_factor * current_score + (1 - smoothing_factor) * self._last_score
        )

        self._last_score = smoothed
        return smoothed

    def _determine_status_with_hysteresis(self, score: float) -> str:
        """Determine status with hysteresis to prevent flapping"""

        if not hasattr(self, "_last_status"):
            self._last_status = "healthy"

        # Hysteresis thresholds
        if self._last_status == "healthy":
            if score < 60:
                status = "degraded"
            elif score < 30:
                status = "critical"
            else:
                status = "healthy"
        elif self._last_status == "degraded":
            if score > 70:  # Higher threshold to return to healthy
                status = "healthy"
            elif score < 25:
                status = "critical"
            else:
                status = "degraded"
        else:  # critical
            if score > 40:  # Higher threshold to exit critical
                status = "degraded"
            elif score > 75:
                status = "healthy"
            else:
                status = "critical"

        self._last_status = status
        return status

    def _generate_recommendations(
        self, metrics: List[HealthMetric], context: SystemContext
    ) -> List[str]:
        """Generate actionable recommendations based on analysis"""
        recommendations = []

        # Check each metric for recommendations
        for metric in metrics:
            if metric.severity_level == "critical":
                if metric.name == "memory":
                    if metric.trend > 1:
                        recommendations.append(
                            f"Memory usage rising rapidly ({metric.trend:.1f}% trend). Consider immediate memory optimization or process restart."
                        )
                    else:
                        recommendations.append(
                            f"Critical memory usage ({metric.value:.0f}% health). Review memory-intensive processes."
                        )

                elif metric.name == "cpu":
                    recommendations.append(
                        f"Critical CPU usage. Check for runaway processes or consider load balancing."
                    )

                elif metric.name == "processes":
                    recommendations.append(
                        f"Critical processes failing. Immediate attention required for service availability."
                    )

            elif metric.severity_level == "warning":
                if metric.name == "memory" and metric.trend > 0.5:
                    recommendations.append(
                        f"Memory usage trending upward. Consider proactive optimization."
                    )

        # Context-based recommendations
        if context.recovery_capability < 0.3:
            recommendations.append(
                "Low recovery capability detected. Consider scaling resources."
            )

        if context.workload_intensity > 0.9:
            recommendations.append(
                "High workload intensity. Monitor for performance degradation."
            )

        return recommendations[:5]  # Limit to top 5 recommendations


# Global instance
intelligent_scorer = IntelligentHealthScorer()
