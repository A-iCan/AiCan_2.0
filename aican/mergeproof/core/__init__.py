"""
MergeProof Core Evaluation Library.

This module provides the core CI evaluation logic that powers the MergeProof SaaS API.

Usage:
    from aican.mergeproof.core import evaluate_ci_run
    from aican.mergeproof.saas.models import CiRunInput

    result = evaluate_ci_run(ci_input)
    # result.decision = "allow" | "block" | "review"
    # result.confidence = 0-100
    # result.signals = [Signal(...), ...]
    # result.recommendations = [Recommendation(...), ...]
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class Decision(str, Enum):
    """Gating decision enumeration."""
    ALLOW = "allow"
    BLOCK = "block"
    REVIEW = "review"


@dataclass
class Signal:
    """A single signal/metric used in the decision."""
    name: str
    value: Any
    status: str  # "pass" | "warn" | "fail"
    message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (for JSON serialization)."""
        return {
            "name": self.name,
            "value": self.value,
            "status": self.status,
            "message": self.message,
        }


@dataclass
class Recommendation:
    """An actionable recommendation for the developer."""
    type: str  # "info" | "warning" | "critical"
    title: str
    message: str
    action: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (for JSON serialization)."""
        return {
            "type": self.type,
            "title": self.title,
            "message": self.message,
            "action": self.action,
        }


@dataclass
class EvaluationResult:
    """Result of CI evaluation."""
    decision: Decision
    confidence: int  # 0-100
    reason: str
    signals: List[Signal] = field(default_factory=list)
    recommendations: List[Recommendation] = field(default_factory=list)


def evaluate_ci_run(ci_input: "CiRunInput") -> EvaluationResult:  # noqa: F821
    """
    Evaluate a CI run and return gating decision.

    This is the core evaluation logic that:
    1. Analyzes test pass rate
    2. Evaluates test reliability (flakiness)
    3. Checks code coverage
    4. Considers change scope (lines/files changed)
    5. Returns decision + recommendations

    Args:
        ci_input: CiRunInput with test results and metrics

    Returns:
        EvaluationResult with decision, confidence, signals, and recommendations

    Decision Logic:
        - ALLOW: Test pass rate ≥ 90% AND low flakiness
        - BLOCK: Test pass rate < 70% OR very high flakiness
        - REVIEW: Everything else (needs human judgment)
    """

    # Calculate test pass rate
    test_pass_rate = (
        (ci_input.test_passed / ci_input.test_count * 100)
        if ci_input.test_count > 0
        else 0
    )

    # Collect signals
    signals = []

    # Signal 1: Test Pass Rate (critical)
    if test_pass_rate >= 90:
        pass_rate_status = "pass"
    elif test_pass_rate >= 70:
        pass_rate_status = "warn"
    else:
        pass_rate_status = "fail"

    signals.append(
        Signal(
            name="test_pass_rate",
            value=round(test_pass_rate, 1),
            status=pass_rate_status,
            message=f"{ci_input.test_passed}/{ci_input.test_count} tests passed "
            f"({round(test_pass_rate, 1)}%)",
        )
    )

    # Signal 2: Test Reliability / Flakiness
    flake_score = ci_input.flake_score or 0.0
    if flake_score < 0.2:
        flake_status = "pass"
        flake_message = "Tests are reliable (low flakiness)"
    elif flake_score < 0.5:
        flake_status = "warn"
        flake_message = f"Some test flakiness detected (score: {flake_score:.2f})"
    else:
        flake_status = "fail"
        flake_message = f"High test flakiness (score: {flake_score:.2f})"

    signals.append(
        Signal(
            name="test_reliability",
            value=round(1 - flake_score, 2),  # Convert to reliability score
            status=flake_status,
            message=flake_message,
        )
    )

    # Signal 3: Code Coverage
    if ci_input.coverage_percent is not None:
        coverage = ci_input.coverage_percent
        if coverage >= 80:
            coverage_status = "pass"
        elif coverage >= 60:
            coverage_status = "warn"
        else:
            coverage_status = "fail"

        signals.append(
            Signal(
                name="code_coverage",
                value=coverage,
                status=coverage_status,
                message=f"Code coverage: {coverage:.1f}%",
            )
        )

    # Signal 4: Change Scope
    total_files_changed = ci_input.files_changed or 0
    total_lines_changed = ci_input.lines_changed or 0
    if total_files_changed > 0 or total_lines_changed > 0:
        # Heuristic: large changes require higher test coverage
        if total_files_changed > 20 or total_lines_changed > 1000:
            scope_status = "warn"
            scope_message = f"Large change: {total_files_changed} files, {total_lines_changed} lines"
        else:
            scope_status = "pass"
            scope_message = f"Reasonable scope: {total_files_changed} files, {total_lines_changed} lines"

        signals.append(
            Signal(
                name="change_scope",
                value={"files": total_files_changed, "lines": total_lines_changed},
                status=scope_status,
                message=scope_message,
            )
        )

    # Determine decision and confidence
    recommendations = []

    if test_pass_rate >= 90 and flake_score < 0.2:
        # Good test results and reliable tests
        decision = Decision.ALLOW
        confidence = 95
        reason = "Test pass rate is good and tests are reliable"

    elif test_pass_rate >= 70 and test_pass_rate < 90:
        # Acceptable but could be better
        decision = Decision.REVIEW
        confidence = 70
        reason = "Test pass rate is acceptable but could be improved; manual review recommended"
        recommendations.append(
            Recommendation(
                type="warning",
                title="Improve test pass rate",
                message=f"Only {test_pass_rate:.1f}% of tests passed. "
                "While this is acceptable, aim for >90% to avoid merge conflicts.",
                action="Review and debug failing tests",
            )
        )

    elif test_pass_rate < 70:
        # Poor test results - block merge
        decision = Decision.BLOCK
        confidence = 95
        reason = "Test pass rate is too low; fix failing tests before merge"
        recommendations.append(
            Recommendation(
                type="critical",
                title="Fix failing tests",
                message=f"Only {test_pass_rate:.1f}% of tests passed. "
                "This is below the acceptable threshold. Fix failures and rerun tests.",
                action="Debug and fix failing tests, then rerun the test suite",
            )
        )

    else:
        # Edge case: good pass rate but high flakiness
        decision = Decision.REVIEW
        confidence = 60
        reason = "Test pass rate is good but tests show signs of flakiness"
        recommendations.append(
            Recommendation(
                type="warning",
                title="Investigate test flakiness",
                message="Tests are passing but show signs of unreliability. "
                "This could indicate timing issues, race conditions, or external dependencies.",
                action="Run tests multiple times to confirm results are consistent",
            )
        )

    # Add recommendation for low coverage if applicable
    if ci_input.coverage_percent is not None and ci_input.coverage_percent < 60:
        recommendations.append(
            Recommendation(
                type="warning",
                title="Improve code coverage",
                message=f"Code coverage is {ci_input.coverage_percent:.1f}%. "
                "Aim for >80% to ensure good test quality.",
                action="Add more test cases for uncovered code paths",
            )
        )

    return EvaluationResult(
        decision=decision,
        confidence=confidence,
        reason=reason,
        signals=signals,
        recommendations=recommendations,
    )
