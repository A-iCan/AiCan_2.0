"""Pruning System - Regression detection and automatic pruning"""

from dataclasses import dataclass
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class RegressionResult:
    """Result of regression analysis"""
    has_regression: bool
    regression_type: str  # "performance", "reliability"
    percentage: float
    baseline: float
    current: float
    threshold: float


class RegressionDetector:
    """Detect performance and reliability regressions"""
    
    def __init__(self, regression_threshold_percent: float = 0.2):
        self.regression_threshold = regression_threshold_percent
    
    def detect_performance_regression(
        self,
        baseline_latency_ms: float,
        current_latency_ms: float
    ) -> RegressionResult:
        """Detect latency regression"""
        regression_pct = (current_latency_ms - baseline_latency_ms) / baseline_latency_ms
        has_regression = regression_pct > self.regression_threshold
        
        return RegressionResult(
            has_regression=has_regression,
            regression_type="performance",
            percentage=regression_pct,
            baseline=baseline_latency_ms,
            current=current_latency_ms,
            threshold=self.regression_threshold,
        )
    
    def detect_reliability_regression(
        self,
        baseline_success_rate: float,
        current_success_rate: float
    ) -> RegressionResult:
        """Detect reliability regression"""
        regression_pct = (baseline_success_rate - current_success_rate) / baseline_success_rate
        has_regression = regression_pct > self.regression_threshold
        
        return RegressionResult(
            has_regression=has_regression,
            regression_type="reliability",
            percentage=regression_pct,
            baseline=baseline_success_rate,
            current=current_success_rate,
            threshold=self.regression_threshold,
        )


class AutomaticPruner:
    """Automatically prune changes with regressions"""
    
    def __init__(self, detector: RegressionDetector):
        self.detector = detector
        self.pruned_changes: Dict[str, str] = {}
    
    def evaluate_change(
        self,
        change_id: str,
        baseline_metrics: Dict[str, float],
        current_metrics: Dict[str, float]
    ) -> bool:
        """Evaluate change, return True if it should be kept"""
        perf = self.detector.detect_performance_regression(
            baseline_metrics["latency_p95_ms"],
            current_metrics["latency_p95_ms"]
        )
        
        if perf.has_regression:
            self.pruned_changes[change_id] = f"Performance regression: {perf.percentage:.1%}"
            logger.warning(f"Pruned {change_id}: {self.pruned_changes[change_id]}")
            return False
        
        return True
