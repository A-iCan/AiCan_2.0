"""Automated Guardrails - Preventing Regression and Enforcing Quality Gates

Guardrails enforce quality standards, prevent regressions, and block unsafe promotions.
Designed to be automated, auditable, and integration-friendly.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import json


class GuardrailSeverity(Enum):
    """Severity level for guardrail violations"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class GuardrailAction(Enum):
    """Action to take when guardrail is violated"""
    WARN = "warn"
    BLOCK = "block"
    ESCALATE = "escalate"
    ROLLBACK = "rollback"


@dataclass
class GuardrailViolation:
    """Record of a guardrail violation"""
    timestamp: str
    guardrail_id: str
    guardrail_name: str
    hypothesis_id: Optional[str]
    severity: GuardrailSeverity
    action: GuardrailAction
    message: str
    details: Dict[str, Any]
    resolution: Optional[str] = None
    escalated_to: Optional[str] = None


@dataclass
class GuardrailCheck:
    """Single guardrail check result"""
    check_id: str
    check_name: str
    passed: bool
    message: str
    severity: GuardrailSeverity
    metrics: Dict[str, Any] = field(default_factory=dict)
    recommendation: Optional[str] = None


class Guardrail:
    """Base guardrail class - enforces a single quality constraint"""

    def __init__(
        self,
        guardrail_id: str,
        name: str,
        description: str,
        severity: GuardrailSeverity = GuardrailSeverity.ERROR,
        action: GuardrailAction = GuardrailAction.BLOCK
    ):
        self.guardrail_id = guardrail_id
        self.name = name
        self.description = description
        self.severity = severity
        self.action = action
        self.violations: List[GuardrailViolation] = []

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """
        Evaluate guardrail against data.
        Subclasses override this method.
        """
        raise NotImplementedError

    def record_violation(
        self,
        hypothesis_id: Optional[str],
        message: str,
        details: Dict[str, Any]
    ) -> GuardrailViolation:
        """Record a guardrail violation"""
        violation = GuardrailViolation(
            timestamp=datetime.now(timezone.utc).isoformat(),
            guardrail_id=self.guardrail_id,
            guardrail_name=self.name,
            hypothesis_id=hypothesis_id,
            severity=self.severity,
            action=self.action,
            message=message,
            details=details
        )
        self.violations.append(violation)
        return violation

    def get_violations_for_hypothesis(self, hypothesis_id: str) -> List[GuardrailViolation]:
        """Get all violations for a hypothesis"""
        return [v for v in self.violations if v.hypothesis_id == hypothesis_id]


class BaselineGuardrail(Guardrail):
    """Enforces that metrics don't regress beyond baseline thresholds"""

    def __init__(
        self,
        guardrail_id: str,
        metric_name: str,
        baseline_value: float,
        tolerance_percent: float = 20.0,
        severity: GuardrailSeverity = GuardrailSeverity.ERROR
    ):
        """
        Args:
            guardrail_id: Unique identifier
            metric_name: Which metric to check (error_rate, latency, etc.)
            baseline_value: Baseline value to compare against
            tolerance_percent: How much regression is acceptable (%)
            severity: How severe violation is
        """
        super().__init__(
            guardrail_id,
            f"Baseline: {metric_name} ≤ {baseline_value}",
            f"Ensures {metric_name} does not regress beyond {tolerance_percent}%",
            severity,
            GuardrailAction.BLOCK
        )
        self.metric_name = metric_name
        self.baseline_value = baseline_value
        self.tolerance_percent = tolerance_percent
        self.max_allowed = baseline_value * (1 + tolerance_percent / 100)

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check if metric violates baseline"""
        actual = data.get(self.metric_name)

        if actual is None:
            return GuardrailCheck(
                check_id=self.guardrail_id,
                check_name=self.name,
                passed=False,
                message=f"Missing metric: {self.metric_name}",
                severity=GuardrailSeverity.WARNING,
                metrics={"baseline": self.baseline_value, "actual": None}
            )

        # For metrics where lower is better (error_rate, cost, etc.)
        # tolerance_percent is positive: actual <= baseline * (1 + tolerance_percent/100)
        # For metrics where higher is better (success_rate, etc.)
        # tolerance_percent is negative: actual >= baseline * (1 + tolerance_percent/100)

        if self.tolerance_percent >= 0:
            # Upper bound check (metric should not increase)
            passed = actual <= self.max_allowed
            operator = "≤"
        else:
            # Lower bound check (metric should not decrease)
            passed = actual >= self.max_allowed
            operator = "≥"

        return GuardrailCheck(
            check_id=self.guardrail_id,
            check_name=self.name,
            passed=passed,
            message=(
                f"{self.metric_name}: {actual:.4f} "
                f"{operator} {self.max_allowed:.4f}"
            ),
            severity=self.severity if not passed else GuardrailSeverity.INFO,
            metrics={
                "metric": self.metric_name,
                "baseline": self.baseline_value,
                "actual": actual,
                "max_allowed": self.max_allowed,
                "regression_percent": ((actual - self.baseline_value) / self.baseline_value * 100)
                    if self.baseline_value > 0 else 0
            },
            recommendation=(
                f"Adjust {self.metric_name} to {operator} {self.max_allowed:.4f}"
                if not passed else None
            )
        )


class RegressionGuardrail(Guardrail):
    """Detects and blocks regression patterns"""

    def __init__(
        self,
        guardrail_id: str,
        regression_type: str,
        threshold: float,
        severity: GuardrailSeverity = GuardrailSeverity.CRITICAL
    ):
        """
        Args:
            guardrail_id: Unique identifier
            regression_type: Type of regression (performance, reliability, cost, functional)
            threshold: Threshold for detection (percentage or absolute)
            severity: How severe violation is
        """
        super().__init__(
            guardrail_id,
            f"Regression Detection: {regression_type}",
            f"Detects and blocks {regression_type} regressions exceeding {threshold}%",
            severity,
            GuardrailAction.ESCALATE
        )
        self.regression_type = regression_type
        self.threshold = threshold

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check for regression"""
        regression_detected = data.get("regression_detected", False)
        regression_percent = data.get("regression_percent", 0)

        passed = not regression_detected or regression_percent <= self.threshold

        return GuardrailCheck(
            check_id=self.guardrail_id,
            check_name=self.name,
            passed=passed,
            message=(
                f"Regression: {regression_percent:.1f}% "
                f"{'<' if passed else '>'} {self.threshold:.1f}% threshold"
            ),
            severity=self.severity if not passed else GuardrailSeverity.INFO,
            metrics={
                "type": self.regression_type,
                "percent": regression_percent,
                "threshold": self.threshold
            },
            recommendation=(
                f"Investigate and fix {self.regression_type} regression"
                if not passed else None
            )
        )


class ValidationScoreGuardrail(Guardrail):
    """Enforces minimum validation score before promotion"""

    def __init__(
        self,
        guardrail_id: str,
        min_score: float = 0.7,
        severity: GuardrailSeverity = GuardrailSeverity.ERROR
    ):
        """
        Args:
            guardrail_id: Unique identifier
            min_score: Minimum validation score (0-1)
            severity: How severe violation is
        """
        super().__init__(
            guardrail_id,
            f"Validation Score ≥ {min_score:.1%}",
            f"Blocks promotion if validation score below {min_score:.1%}",
            severity,
            GuardrailAction.BLOCK
        )
        self.min_score = min_score

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check validation score"""
        score = data.get("validation_score", 0)
        passed = score >= self.min_score

        return GuardrailCheck(
            check_id=self.guardrail_id,
            check_name=self.name,
            passed=passed,
            message=f"Validation score: {score:.1%} {'≥' if passed else '<'} {self.min_score:.1%}",
            severity=self.severity if not passed else GuardrailSeverity.INFO,
            metrics={"score": score, "min_required": self.min_score},
            recommendation=(
                f"Increase validation score to ≥ {self.min_score:.1%} before promotion"
                if not passed else None
            )
        )


class SafetyGuardrail(Guardrail):
    """Generic safety check - can be customized"""

    def __init__(
        self,
        guardrail_id: str,
        name: str,
        check_fn: Callable[[Dict[str, Any]], bool],
        severity: GuardrailSeverity = GuardrailSeverity.WARNING
    ):
        """
        Args:
            guardrail_id: Unique identifier
            name: Human-readable name
            check_fn: Function that returns True if check passes
            severity: How severe violation is
        """
        super().__init__(
            guardrail_id,
            name,
            f"Custom safety check: {name}",
            severity,
            GuardrailAction.WARN
        )
        self.check_fn = check_fn

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Run custom check function"""
        try:
            passed = self.check_fn(data)
            return GuardrailCheck(
                check_id=self.guardrail_id,
                check_name=self.name,
                passed=passed,
                message=self.name,
                severity=self.severity if not passed else GuardrailSeverity.INFO,
                metrics={"passed": passed}
            )
        except Exception as e:
            return GuardrailCheck(
                check_id=self.guardrail_id,
                check_name=self.name,
                passed=False,
                message=f"Check failed with error: {str(e)}",
                severity=GuardrailSeverity.ERROR,
                metrics={"error": str(e)}
            )


class GuardrailEngine:
    """Orchestrates all guardrails and enforces quality gates"""

    def __init__(self):
        self.guardrails: Dict[str, Guardrail] = {}
        self.check_history: List[Dict[str, Any]] = []
        self.violations: List[GuardrailViolation] = []

    def register_guardrail(self, guardrail: Guardrail):
        """Register a guardrail to be enforced"""
        self.guardrails[guardrail.guardrail_id] = guardrail

    def evaluate_hypothesis(
        self,
        hypothesis_id: str,
        metrics: Dict[str, Any]
    ) -> tuple[bool, List[GuardrailCheck]]:
        """
        Evaluate all guardrails against hypothesis metrics.

        Returns:
            (all_passed: bool, check_results: list of GuardrailCheck)
        """
        results = []
        metrics_with_id = {**metrics, "hypothesis_id": hypothesis_id}

        for guardrail in self.guardrails.values():
            check = guardrail.check(metrics_with_id)
            results.append(check)

            # Record violation if check failed
            if not check.passed:
                violation = guardrail.record_violation(
                    hypothesis_id,
                    check.message,
                    check.metrics
                )
                self.violations.append(violation)

        # Record history
        self.check_history.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "hypothesis_id": hypothesis_id,
            "checks_passed": sum(1 for r in results if r.passed),
            "checks_failed": sum(1 for r in results if not r.passed),
            "total_checks": len(results),
            "results": [
                {
                    "check_id": r.check_id,
                    "check_name": r.check_name,
                    "passed": r.passed,
                    "message": r.message,
                    "severity": r.severity.value
                }
                for r in results
            ]
        })

        all_passed = all(r.passed for r in results)
        return all_passed, results

    def can_promote(
        self,
        hypothesis_id: str,
        metrics: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """
        Determine if hypothesis can be promoted to production.

        Returns:
            (can_promote: bool, blockers: list of reasons why not)
        """
        all_passed, results = self.evaluate_hypothesis(hypothesis_id, metrics)

        blockers = [
            r.message for r in results
            if not r.passed and r.severity in [GuardrailSeverity.ERROR, GuardrailSeverity.CRITICAL]
        ]

        return len(blockers) == 0, blockers

    def get_violations(
        self,
        hypothesis_id: Optional[str] = None,
        severity: Optional[GuardrailSeverity] = None
    ) -> List[GuardrailViolation]:
        """Get all violations, optionally filtered"""
        violations = self.violations

        if hypothesis_id:
            violations = [v for v in violations if v.hypothesis_id == hypothesis_id]

        if severity:
            violations = [v for v in violations if v.severity == severity]

        return violations

    def export_status(self) -> Dict[str, Any]:
        """Export guardrails status"""
        critical_violations = self.get_violations(severity=GuardrailSeverity.CRITICAL)
        error_violations = self.get_violations(severity=GuardrailSeverity.ERROR)

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_guardrails": len(self.guardrails),
            "total_violations": len(self.violations),
            "critical_violations": len(critical_violations),
            "error_violations": len(error_violations),
            "violations": [
                {
                    "timestamp": v.timestamp,
                    "guardrail_id": v.guardrail_id,
                    "hypothesis_id": v.hypothesis_id,
                    "severity": v.severity.value,
                    "message": v.message
                }
                for v in self.violations[-10:]  # Last 10
            ],
            "guardrails": [
                {
                    "guardrail_id": g.guardrail_id,
                    "name": g.name,
                    "severity": g.severity.value,
                    "action": g.action.value
                }
                for g in self.guardrails.values()
            ]
        }


def create_standard_guardrails() -> GuardrailEngine:
    """
    Create engine with standard production guardrails.

    Standard guardrails include:
    1. Error rate baseline (1% max)
    2. Latency baseline (5s P95 max)
    3. Cost baseline ($0.10 per request)
    4. Success rate baseline (99% min)
    5. Validation score (70% min)
    6. Critical regression detection
    """
    engine = GuardrailEngine()

    # Baseline guardrails
    engine.register_guardrail(
        BaselineGuardrail(
            "g-error-rate",
            "error_rate",
            baseline_value=0.01,
            tolerance_percent=50.0,  # 50% tolerance = 1.5% max
            severity=GuardrailSeverity.CRITICAL
        )
    )

    engine.register_guardrail(
        BaselineGuardrail(
            "g-latency-p95",
            "p95_latency_ms",
            baseline_value=5000,
            tolerance_percent=20.0,  # 20% tolerance = 6000ms max
            severity=GuardrailSeverity.ERROR
        )
    )

    engine.register_guardrail(
        BaselineGuardrail(
            "g-cost-per-request",
            "cost_per_request",
            baseline_value=0.10,
            tolerance_percent=50.0,  # 50% tolerance = $0.15 max
            severity=GuardrailSeverity.WARNING
        )
    )

    engine.register_guardrail(
        BaselineGuardrail(
            "g-success-rate",
            "success_rate",
            baseline_value=0.99,
            tolerance_percent=-5.0,  # Lower bound check: 94% min
            severity=GuardrailSeverity.CRITICAL
        )
    )

    # Validation score guardrail
    engine.register_guardrail(
        ValidationScoreGuardrail(
            "g-validation-score",
            min_score=0.70,
            severity=GuardrailSeverity.ERROR
        )
    )

    # Regression detection guardrails
    engine.register_guardrail(
        RegressionGuardrail(
            "g-performance-regression",
            "performance",
            threshold=20.0,  # 20% regression triggers block
            severity=GuardrailSeverity.CRITICAL
        )
    )

    engine.register_guardrail(
        RegressionGuardrail(
            "g-reliability-regression",
            "reliability",
            threshold=10.0,  # 10% regression triggers escalation
            severity=GuardrailSeverity.ERROR
        )
    )

    return engine
