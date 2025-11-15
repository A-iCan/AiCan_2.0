"""
Guardrail Framework for Zero-Regression Experimentation

Implements safety checks that prevent experiments from degrading
system performance or introducing regressions.

Based on best practices from:
- Google's guardrail metrics (SLIs/SLOs)
- AWS's deployment safety (CloudWatch alarms + rollback)
- Meta's automated rollback systems
- Netflix's chaos engineering guardrails
"""

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, List, Optional

from .config import ADSM_CONFIG


@dataclass
class GuardrailResult:
    """Result of a guardrail check."""

    name: str
    passed: bool
    value: Optional[float] = None  # Metric value if applicable
    threshold: Optional[float] = None  # Threshold that was checked
    message: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "passed": self.passed,
            "value": self.value,
            "threshold": self.threshold,
            "message": self.message,
            "timestamp": self.timestamp,
        }


class Guardrail:
    """
    A single guardrail check.

    Examples:
    - No error rate increase
    - No latency degradation
    - No memory leak
    - Test coverage maintained
    """

    def __init__(
        self,
        name: str,
        check_fn: Callable[[], bool],
        description: str = "",
    ):
        """
        Initialize guardrail.

        Args:
            name: Guardrail name
            check_fn: Function that returns True if guardrail passes
            description: Human-readable description
        """
        self.name = name
        self.check_fn = check_fn
        self.description = description or name

    async def run(self) -> GuardrailResult:
        """
        Run guardrail check.

        Returns:
            GuardrailResult with pass/fail status
        """
        try:
            passed = await asyncio.to_thread(self.check_fn)

            return GuardrailResult(
                name=self.name,
                passed=bool(passed),
                message="Guardrail passed" if passed else "Guardrail failed",
            )

        except Exception as e:
            return GuardrailResult(
                name=self.name,
                passed=False,
                message=f"Guardrail check raised exception: {str(e)}",
            )


class GuardrailFramework:
    """
    Framework for managing multiple guardrails.

    Follows the principle of "zero regression":
    - All guardrails must pass before deployment
    - Failing guardrails block changes
    - Guardrail failures are logged for review
    """

    def __init__(self, config: Optional["ADSMConfig"] = None):
        """
        Initialize guardrail framework.

        Args:
            config: Optional configuration (uses global if not provided)
        """
        self.config = config or ADSM_CONFIG
        self.guardrails: List[Guardrail] = []

    def add_guardrail(self, check_fn: Callable[[], bool], name: str, description: str = ""):
        """
        Add a guardrail check.

        Args:
            check_fn: Function that returns True if guardrail passes
            name: Guardrail name
            description: Human-readable description
        """
        guardrail = Guardrail(name=name, check_fn=check_fn, description=description)
        self.guardrails.append(guardrail)

    async def run_all(self) -> List[GuardrailResult]:
        """
        Run all guardrails.

        Returns:
            List of GuardrailResult (one per guardrail)
        """
        results = []

        for guardrail in self.guardrails:
            result = await guardrail.run()
            results.append(result)

            # Log result
            await self._log_result(result)

        return results

    def all_passed(self, results: List[GuardrailResult]) -> bool:
        """
        Check if all guardrails passed.

        Args:
            results: List of guardrail results

        Returns:
            True if all passed
        """
        return all(r.passed for r in results)

    async def _log_result(self, result: GuardrailResult):
        """Log guardrail result to file."""
        log_path = self.config.guardrail_log_path
        log_path.parent.mkdir(parents=True, exist_ok=True)

        with open(log_path, "a") as f:
            json.dump(result.to_dict(), f, separators=(",", ":"))
            f.write("\n")


# Pre-built common guardrails

def create_no_error_increase_guardrail(
    current_error_rate: float,
    baseline_error_rate: float,
    max_increase: float = 0.0,
) -> Guardrail:
    """
    Create guardrail that checks error rate doesn't increase.

    Args:
        current_error_rate: Current error rate
        baseline_error_rate: Baseline error rate
        max_increase: Maximum allowed increase (default 0.0 = no increase)

    Returns:
        Guardrail instance
    """

    def check():
        increase = current_error_rate - baseline_error_rate
        return increase <= max_increase

    return Guardrail(
        name="no_error_increase",
        check_fn=check,
        description=f"Error rate must not increase by more than {max_increase}",
    )


def create_latency_guardrail(
    current_latency_ms: float,
    baseline_latency_ms: float,
    max_degradation_pct: float = 0.0,
) -> Guardrail:
    """
    Create guardrail that checks latency doesn't degrade.

    Args:
        current_latency_ms: Current latency in milliseconds
        baseline_latency_ms: Baseline latency in milliseconds
        max_degradation_pct: Maximum allowed degradation percentage (default 0.0 = no degradation)

    Returns:
        Guardrail instance
    """

    def check():
        if baseline_latency_ms == 0:
            return current_latency_ms == 0

        degradation_pct = ((current_latency_ms - baseline_latency_ms) / baseline_latency_ms)
        return degradation_pct <= max_degradation_pct

    return Guardrail(
        name="latency_no_degradation",
        check_fn=check,
        description=f"Latency must not degrade by more than {max_degradation_pct * 100}%",
    )


def create_test_coverage_guardrail(
    current_coverage_pct: float,
    minimum_coverage_pct: float = 80.0,
) -> Guardrail:
    """
    Create guardrail that checks test coverage is maintained.

    Args:
        current_coverage_pct: Current test coverage percentage
        minimum_coverage_pct: Minimum required coverage (default 80%)

    Returns:
        Guardrail instance
    """

    def check():
        return current_coverage_pct >= minimum_coverage_pct

    return Guardrail(
        name="test_coverage_maintained",
        check_fn=check,
        description=f"Test coverage must be >= {minimum_coverage_pct}%",
    )
