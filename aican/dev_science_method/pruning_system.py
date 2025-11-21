"""Automated Pruning System - Zero Regression Enforcement

Automatically detects and removes failing/regression experiments.
Like neural network pruning but for code: remove dead weight, keep what works.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class RegressionType(Enum):
    """Type of regression detected"""
    PERFORMANCE = "performance"  # Slower than baseline
    RELIABILITY = "reliability"  # Higher error rate
    COST = "cost"  # Higher cost than baseline
    FUNCTIONAL = "functional"  # Fails tests
    SECURITY = "security"  # Security vulnerability


@dataclass
class RegressionAlert:
    """Alert when regression is detected"""
    timestamp: str
    hypothesis_id: str
    experiment_id: str
    regression_type: RegressionType
    baseline_value: float
    current_value: float
    severity: str  # "warning", "critical"
    recommendation: str


class RegressionDetector:
    """Detects regressions by comparing against baseline"""

    def __init__(self, baseline_metrics: Dict[str, float] = None):
        self.baseline_metrics = baseline_metrics or {
            "error_rate": 0.01,  # 1% acceptable error
            "p95_latency_ms": 5000,  # 5 second P95
            "cost_per_request": 0.10,
            "success_rate": 0.99  # 99% minimum
        }
        self.alerts: List[RegressionAlert] = []

    def check_for_regression(
        self,
        hypothesis_id: str,
        experiment_id: str,
        actual_metrics: Dict[str, float]
    ) -> List[RegressionAlert]:
        """Check if experiment results show regression"""

        regressions = []

        # Check error rate
        if "error_rate" in actual_metrics:
            actual_error = actual_metrics["error_rate"]
            baseline_error = self.baseline_metrics["error_rate"]
            if actual_error > baseline_error * 1.5:  # 50% worse = regression
                regressions.append(
                    RegressionAlert(
                        timestamp=datetime.utcnow().isoformat(),
                        hypothesis_id=hypothesis_id,
                        experiment_id=experiment_id,
                        regression_type=RegressionType.RELIABILITY,
                        baseline_value=baseline_error,
                        current_value=actual_error,
                        severity="critical" if actual_error > 0.05 else "warning",
                        recommendation="Rollback or fix error handling"
                    )
                )

        # Check latency
        if "p95_latency_ms" in actual_metrics:
            actual_latency = actual_metrics["p95_latency_ms"]
            baseline_latency = self.baseline_metrics["p95_latency_ms"]
            if actual_latency > baseline_latency * 1.2:  # 20% slower = regression
                regressions.append(
                    RegressionAlert(
                        timestamp=datetime.utcnow().isoformat(),
                        hypothesis_id=hypothesis_id,
                        experiment_id=experiment_id,
                        regression_type=RegressionType.PERFORMANCE,
                        baseline_value=baseline_latency,
                        current_value=actual_latency,
                        severity="warning",
                        recommendation="Optimize critical path or revert changes"
                    )
                )

        # Check cost
        if "cost_per_request" in actual_metrics:
            actual_cost = actual_metrics["cost_per_request"]
            baseline_cost = self.baseline_metrics["cost_per_request"]
            if actual_cost > baseline_cost * 1.5:  # 50% more expensive
                regressions.append(
                    RegressionAlert(
                        timestamp=datetime.utcnow().isoformat(),
                        hypothesis_id=hypothesis_id,
                        experiment_id=experiment_id,
                        regression_type=RegressionType.COST,
                        baseline_value=baseline_cost,
                        current_value=actual_cost,
                        severity="warning",
                        recommendation="Reduce computational complexity"
                    )
                )

        # Check success rate
        if "success_rate" in actual_metrics:
            actual_success = actual_metrics["success_rate"]
            baseline_success = self.baseline_metrics["success_rate"]
            if actual_success < baseline_success * 0.95:  # >5% reduction
                regressions.append(
                    RegressionAlert(
                        timestamp=datetime.utcnow().isoformat(),
                        hypothesis_id=hypothesis_id,
                        experiment_id=experiment_id,
                        regression_type=RegressionType.FUNCTIONAL,
                        baseline_value=baseline_success,
                        current_value=actual_success,
                        severity="critical",
                        recommendation="Investigate failure root cause immediately"
                    )
                )

        # Store alerts
        self.alerts.extend(regressions)
        return regressions

    def has_critical_regression(self, regressions: List[RegressionAlert]) -> bool:
        """Check if any regressions are critical"""
        return any(r.severity == "critical" for r in regressions)

    def get_alerts_for_hypothesis(self, hypothesis_id: str) -> List[RegressionAlert]:
        """Get all regression alerts for a hypothesis"""
        return [a for a in self.alerts if a.hypothesis_id == hypothesis_id]


class AutomaticPruner:
    """Automatically prunes failing experiments and blocks promotion"""

    def __init__(self, regression_detector: RegressionDetector = None):
        self.regression_detector = regression_detector or RegressionDetector()
        self.pruned_hypotheses: List[str] = []
        self.pruning_log: List[Dict[str, Any]] = []

    def evaluate_hypothesis(
        self,
        hypothesis_id: str,
        experiment_id: str,
        metrics: Dict[str, float],
        validation_score: float
    ) -> tuple[bool, List[str]]:
        """Evaluate if hypothesis should be pruned"""

        reasons = []

        # Check for regressions
        regressions = self.regression_detector.check_for_regression(
            hypothesis_id, experiment_id, metrics
        )

        if self.regression_detector.has_critical_regression(regressions):
            reasons.append("Critical regression detected")

        # Check validation score
        if validation_score < 0.5:  # Less than 50% validated
            reasons.append(f"Low validation score: {validation_score}")

        # Check success rate
        if metrics.get("success_rate", 1.0) < 0.8:
            reasons.append(f"Success rate too low: {metrics.get('success_rate', 0)}")

        should_prune = len(reasons) > 0

        if should_prune:
            self.prune_hypothesis(hypothesis_id, experiment_id, reasons)

        return should_prune, reasons

    def prune_hypothesis(
        self,
        hypothesis_id: str,
        experiment_id: str,
        reasons: List[str]
    ):
        """Prune (remove) a hypothesis"""

        self.pruned_hypotheses.append(hypothesis_id)

        self.pruning_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "action": "pruned",
            "hypothesis_id": hypothesis_id,
            "experiment_id": experiment_id,
            "reasons": reasons
        })

    def can_promote_to_production(
        self,
        hypothesis_id: str
    ) -> tuple[bool, str]:
        """Check if hypothesis can be promoted to production"""

        if hypothesis_id in self.pruned_hypotheses:
            return False, "Hypothesis was pruned due to regression"

        # Check if we have evidence of success
        regressions = self.regression_detector.get_alerts_for_hypothesis(hypothesis_id)
        if regressions:
            critical = [r for r in regressions if r.severity == "critical"]
            if critical:
                return False, f"Unresolved critical regressions: {len(critical)}"

        return True, "Safe to promote - no regressions detected"

    def export_pruning_report(self) -> Dict[str, Any]:
        """Export pruning decisions and log"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_pruned": len(self.pruned_hypotheses),
            "pruned_hypotheses": self.pruned_hypotheses,
            "pruning_log": self.pruning_log,
            "regression_alerts": [
                {
                    "timestamp": a.timestamp,
                    "hypothesis_id": a.hypothesis_id,
                    "regression_type": a.regression_type.value,
                    "severity": a.severity
                }
                for a in self.regression_detector.alerts
            ]
        }
