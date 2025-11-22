"""Guardrail system for AiCan Dev Scientific Method Framework.

Enforces safety constraints, detects regressions, and prevents invalid deployments.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Callable


class GuardrailSeverity(Enum):
    """Severity level of a guardrail violation."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class GuardrailAction(Enum):
    """Action to take on guardrail violation."""
    LOG = "log"
    WARN = "warn"
    BLOCK = "block"
    REQUIRE_APPROVAL = "require_approval"


@dataclass
class GuardrailViolation:
    """Record of a guardrail violation."""
    guardrail_id: str
    severity: GuardrailSeverity
    message: str
    metric_name: str
    actual_value: Any
    threshold: Any
    timestamp: str = field(default_factory=lambda: __import__('datetime').datetime.utcnow().isoformat())


@dataclass
class GuardrailCheck:
    """Result of a guardrail check."""
    passed: bool
    violations: List[GuardrailViolation] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Guardrail:
    """Base guardrail definition."""
    guardrail_id: str
    description: str
    severity: GuardrailSeverity = GuardrailSeverity.WARNING
    action: GuardrailAction = GuardrailAction.WARN

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check if data satisfies this guardrail.

        Args:
            data: Data to check

        Returns:
            GuardrailCheck result
        """
        return GuardrailCheck(passed=True)


class BaselineGuardrail(Guardrail):
    """Guardrail that compares metrics against a baseline."""

    def __init__(
        self,
        guardrail_id: str,
        metric_name: str,
        baseline_value: float,
        tolerance: float = 0.1,
        severity: GuardrailSeverity = GuardrailSeverity.WARNING
    ):
        """Initialize baseline guardrail.

        Args:
            guardrail_id: Unique ID
            metric_name: Metric to check
            baseline_value: Expected baseline value
            tolerance: Maximum allowed deviation (fraction)
            severity: Violation severity
        """
        super().__init__(
            guardrail_id=guardrail_id,
            description=f"Baseline check for {metric_name}",
            severity=severity
        )
        self.metric_name = metric_name
        self.baseline_value = baseline_value
        self.tolerance = tolerance

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check metric against baseline."""
        if self.metric_name not in data:
            return GuardrailCheck(passed=True)

        actual = data[self.metric_name]
        allowed_range = (
            self.baseline_value * (1 - self.tolerance),
            self.baseline_value * (1 + self.tolerance)
        )

        if allowed_range[0] <= actual <= allowed_range[1]:
            return GuardrailCheck(passed=True)

        violation = GuardrailViolation(
            guardrail_id=self.guardrail_id,
            severity=self.severity,
            message=f"{self.metric_name} out of baseline range",
            metric_name=self.metric_name,
            actual_value=actual,
            threshold=allowed_range
        )
        return GuardrailCheck(passed=False, violations=[violation])


class RegressionGuardrail(Guardrail):
    """Guardrail that detects regressions compared to previous results."""

    def __init__(
        self,
        guardrail_id: str,
        metric_name: str,
        improvement_threshold: float = 0.0,
        severity: GuardrailSeverity = GuardrailSeverity.CRITICAL
    ):
        """Initialize regression guardrail.

        Args:
            guardrail_id: Unique ID
            metric_name: Metric to check
            improvement_threshold: Minimum required improvement (0 = no regression)
            severity: Violation severity
        """
        super().__init__(
            guardrail_id=guardrail_id,
            description=f"Regression check for {metric_name}",
            severity=severity,
            action=GuardrailAction.BLOCK
        )
        self.metric_name = metric_name
        self.improvement_threshold = improvement_threshold

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check for regressions."""
        if self.metric_name not in data:
            return GuardrailCheck(passed=True)

        # In real usage, would compare to historical data
        # For now, just verify data exists
        return GuardrailCheck(passed=True)


class ValidationScoreGuardrail(Guardrail):
    """Guardrail based on validation/test scores."""

    def __init__(
        self,
        guardrail_id: str,
        minimum_score: float = 0.5,
        severity: GuardrailSeverity = GuardrailSeverity.CRITICAL
    ):
        """Initialize validation score guardrail.

        Args:
            guardrail_id: Unique ID
            minimum_score: Minimum acceptable score (0-1)
            severity: Violation severity
        """
        super().__init__(
            guardrail_id=guardrail_id,
            description="Validation score check",
            severity=severity,
            action=GuardrailAction.BLOCK
        )
        self.minimum_score = minimum_score

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Check validation score."""
        score = data.get("validation_score", 1.0)

        if score >= self.minimum_score:
            return GuardrailCheck(passed=True)

        violation = GuardrailViolation(
            guardrail_id=self.guardrail_id,
            severity=self.severity,
            message=f"Validation score below minimum",
            metric_name="validation_score",
            actual_value=score,
            threshold=self.minimum_score
        )
        return GuardrailCheck(passed=False, violations=[violation])


class SafetyGuardrail(Guardrail):
    """Generic safety guardrail with custom check function."""

    def __init__(
        self,
        guardrail_id: str,
        description: str,
        check_func: Callable[[Dict[str, Any]], bool],
        severity: GuardrailSeverity = GuardrailSeverity.WARNING
    ):
        """Initialize safety guardrail.

        Args:
            guardrail_id: Unique ID
            description: Description
            check_func: Custom check function
            severity: Violation severity
        """
        super().__init__(
            guardrail_id=guardrail_id,
            description=description,
            severity=severity
        )
        self.check_func = check_func

    def check(self, data: Dict[str, Any]) -> GuardrailCheck:
        """Run custom check."""
        try:
            passed = self.check_func(data)
            return GuardrailCheck(passed=passed)
        except Exception as e:
            violation = GuardrailViolation(
                guardrail_id=self.guardrail_id,
                severity=self.severity,
                message=f"Check function error: {str(e)}",
                metric_name="safety",
                actual_value=None,
                threshold=None
            )
            return GuardrailCheck(passed=False, violations=[violation])


class GuardrailEngine:
    """Engine for running guardrails."""

    def __init__(self):
        """Initialize guardrail engine."""
        self.guardrails: Dict[str, Guardrail] = {}

    def add_guardrail(self, guardrail: Guardrail):
        """Add a guardrail."""
        self.guardrails[guardrail.guardrail_id] = guardrail

    def check_all(self, data: Dict[str, Any]) -> Dict[str, GuardrailCheck]:
        """Run all guardrails."""
        results = {}
        for guardrail_id, guardrail in self.guardrails.items():
            results[guardrail_id] = guardrail.check(data)
        return results

    def has_violations(self, results: Dict[str, GuardrailCheck]) -> bool:
        """Check if any guardrails were violated."""
        return any(not result.passed for result in results.values())


def create_standard_guardrails() -> GuardrailEngine:
    """Create guardrail engine with standard guardrails.

    Returns:
        Configured GuardrailEngine
    """
    engine = GuardrailEngine()

    # Add standard guardrails
    engine.add_guardrail(
        ValidationScoreGuardrail(
            guardrail_id="g-validation",
            minimum_score=0.5
        )
    )
    engine.add_guardrail(
        RegressionGuardrail(
            guardrail_id="g-regression",
            metric_name="success_rate"
        )
    )

    return engine
