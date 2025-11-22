"""Pruning System - Automatic regression detection and pruning"""

from dataclasses import dataclass
from typing import Dict, Any
from .metrics_engine import GoldenSignals


@dataclass
class RegressionResult:
    """Result of regression analysis"""
    is_regression: bool
    metrics_checked: int
    metrics_failed: int
    details: Dict[str, Any]


class RegressionDetector:
    """Detect performance regressions"""

    def __init__(
        self,
        error_rate_threshold: float = 1.5,
        latency_threshold_ms: float = 6000,
        cost_threshold: float = 0.15
    ):
        """Initialize detector"""
        self.error_rate_threshold = error_rate_threshold
        self.latency_threshold = latency_threshold_ms
        self.cost_threshold = cost_threshold

    def detect(self, signals: GoldenSignals) -> RegressionResult:
        """Detect regressions"""
        result = RegressionResult(
            is_regression=False,
            metrics_checked=0,
            metrics_failed=0,
            details={}
        )

        # Check error rate
        result.metrics_checked += 1
        if signals.error_rate > self.error_rate_threshold:
            result.metrics_failed += 1
            result.details["error_rate"] = f"{signals.error_rate:.2f}% > {self.error_rate_threshold}%"

        # Check latency
        result.metrics_checked += 1
        if signals.latency_p95_ms > self.latency_threshold:
            result.metrics_failed += 1
            result.details["latency"] = f"{signals.latency_p95_ms}ms > {self.latency_threshold}ms"

        result.is_regression = result.metrics_failed > 0
        return result


class AutomaticPruner:
    """Automatically prune experiments with regressions"""

    def __init__(self, regression_detector: RegressionDetector):
        """Initialize pruner"""
        self.detector = regression_detector
        self.pruned_count = 0

    def evaluate(self, signals: GoldenSignals) -> bool:
        """
        Evaluate if experiment should be pruned

        Returns:
            True if should keep, False if should prune
        """
        result = self.detector.detect(signals)

        if result.is_regression:
            self.pruned_count += 1
            return False

        return True
