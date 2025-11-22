"""
Core evaluation logic for MergeProof CI analysis.

Pure functions: no network, no disk IO beyond logging.
Takes structured CI run data and returns an analysis object.
"""

from typing import Dict, Any
from aican.mergeproof.core.models import (
    CiRunInput,
    CiRunAnalysis,
    CiMetrics,
    DeltaAnalysis,
    Recommendation,
)


def evaluate_ci_run(ci_inputs: CiRunInput) -> CiRunAnalysis:
    """
    Evaluate a CI run and return structured analysis.

    Pure function: no network, no disk IO beyond logging.
    Takes structured CI run data and returns an analysis object.

    Args:
        ci_inputs: Structured input data for CI run evaluation

    Returns:
        Complete analysis of the CI run
    """
    # Extract current metrics
    current = ci_inputs.current_metrics

    # Compute derived signals
    signals = _compute_signals(current)

    # Compute delta if baseline provided
    delta = None
    if ci_inputs.baseline_metrics is not None:
        delta = _compute_delta_analysis(ci_inputs.baseline_metrics, current)

    # Generate recommendations
    recommendations = _generate_recommendations(current, delta, signals)

    # Build analysis
    analysis = CiRunAnalysis(
        repo_name=ci_inputs.repo_name,
        commit_sha=ci_inputs.commit_sha,
        current_metrics=current,
        delta=delta,
        signals=signals,
        recommendations=recommendations,
    )

    return analysis


def _compute_signals(metrics: CiMetrics) -> Dict[str, Any]:
    """Compute derived signals from raw metrics."""
    signals = {}

    # Pass rate
    if metrics.total_tests > 0:
        signals["pass_rate"] = metrics.passed_tests / metrics.total_tests
    else:
        signals["pass_rate"] = None

    # Failure rate
    if metrics.total_tests > 0:
        signals["failure_rate"] = metrics.failed_tests / metrics.total_tests
    else:
        signals["failure_rate"] = None

    # Flakiness rate
    if metrics.total_tests > 0:
        signals["flakiness_rate"] = metrics.flaky_tests / metrics.total_tests
    else:
        signals["flakiness_rate"] = None

    # Test suite health (composite score)
    health_score = 1.0
    if signals.get("pass_rate") is not None:
        health_score *= signals["pass_rate"]
    if signals.get("flakiness_rate") is not None:
        health_score *= (1.0 - signals["flakiness_rate"])
    signals["health_score"] = health_score

    # Performance signals
    if metrics.total_duration_seconds is not None:
        signals["total_duration_seconds"] = metrics.total_duration_seconds
        if metrics.average_test_duration_seconds is not None:
            signals["average_test_duration_seconds"] = metrics.average_test_duration_seconds

    # Coverage signals
    if metrics.test_coverage_percent is not None:
        signals["coverage_percent"] = metrics.test_coverage_percent

    # Code quality signals
    if metrics.code_quality_score is not None:
        signals["code_quality_score"] = metrics.code_quality_score

    return signals


def _compute_delta_analysis(baseline: CiMetrics, current: CiMetrics) -> DeltaAnalysis:
    """Compute delta analysis between baseline and current metrics."""
    delta = DeltaAnalysis()

    # Test count changes
    delta.tests_net_change = current.total_tests - baseline.total_tests
    if delta.tests_net_change > 0:
        delta.tests_added = delta.tests_net_change
    elif delta.tests_net_change < 0:
        delta.tests_removed = abs(delta.tests_net_change)

    # Pass rate delta
    baseline_pass_rate = (
        baseline.passed_tests / baseline.total_tests
        if baseline.total_tests > 0
        else None
    )
    current_pass_rate = (
        current.passed_tests / current.total_tests
        if current.total_tests > 0
        else None
    )
    if baseline_pass_rate is not None and current_pass_rate is not None:
        delta.pass_rate_delta = current_pass_rate - baseline_pass_rate

    # Duration delta
    if baseline.total_duration_seconds is not None and current.total_duration_seconds is not None:
        delta.duration_delta_seconds = current.total_duration_seconds - baseline.total_duration_seconds
        if baseline.total_duration_seconds > 0:
            delta.duration_delta_percent = (
                delta.duration_delta_seconds / baseline.total_duration_seconds
            ) * 100.0

    # Coverage delta
    if baseline.test_coverage_percent is not None and current.test_coverage_percent is not None:
        delta.coverage_delta_percent = current.test_coverage_percent - baseline.test_coverage_percent

    # Flakiness delta
    baseline_flakiness = (
        baseline.flaky_tests / baseline.total_tests
        if baseline.total_tests > 0
        else None
    )
    current_flakiness = (
        current.flaky_tests / current.total_tests
        if current.total_tests > 0
        else None
    )
    if baseline_flakiness is not None and current_flakiness is not None:
        delta.flakiness_delta = current_flakiness - baseline_flakiness

    # Regression detection
    regressions = []
    if delta.pass_rate_delta is not None and delta.pass_rate_delta < -0.05:  # 5% drop
        regressions.append(f"Pass rate dropped by {delta.pass_rate_delta*100:.1f}%")
    if delta.duration_delta_percent is not None and delta.duration_delta_percent > 20.0:  # 20% slower
        regressions.append(f"Test duration increased by {delta.duration_delta_percent:.1f}%")
    if delta.flakiness_delta is not None and delta.flakiness_delta > 0.05:  # 5% more flaky
        regressions.append(f"Flakiness increased by {delta.flakiness_delta*100:.1f}%")
    if delta.coverage_delta_percent is not None and delta.coverage_delta_percent < -2.0:  # 2% coverage drop
        regressions.append(f"Coverage dropped by {delta.coverage_delta_percent:.1f}%")

    delta.has_regressions = len(regressions) > 0
    delta.regression_details = regressions

    return delta


def _generate_recommendations(
    metrics: CiMetrics,
    delta: DeltaAnalysis | None,
    signals: Dict[str, Any],
) -> list[Recommendation]:
    """Generate recommendations based on metrics, delta, and signals."""
    recommendations = []

    # Check pass rate
    pass_rate = signals.get("pass_rate")
    if pass_rate is not None:
        if pass_rate < 0.95:
            recommendations.append(
                Recommendation(
                    type="warning",
                    message=f"Pass rate is {pass_rate*100:.1f}% (target: ≥95%)",
                    priority="high" if pass_rate < 0.90 else "medium",
                    action="Investigate failing tests and fix or remove flaky tests",
                )
            )

    # Check flakiness
    flakiness_rate = signals.get("flakiness_rate")
    if flakiness_rate is not None and flakiness_rate > 0.05:
        recommendations.append(
            Recommendation(
                type="optimization",
                message=f"Flakiness rate is {flakiness_rate*100:.1f}% (target: <5%)",
                priority="high" if flakiness_rate > 0.10 else "medium",
                action="Identify and fix flaky tests",
            )
        )

    # Check test duration
    if metrics.total_duration_seconds is not None:
        if metrics.total_duration_seconds > 600:  # 10 minutes
            recommendations.append(
                Recommendation(
                    type="optimization",
                    message=f"Total test duration is {metrics.total_duration_seconds:.0f}s (consider parallelization)",
                    priority="medium",
                    action="Parallelize tests or optimize slow tests",
                )
            )

    # Check coverage
    if metrics.test_coverage_percent is not None:
        if metrics.test_coverage_percent < 70.0:
            recommendations.append(
                Recommendation(
                    type="optimization",
                    message=f"Test coverage is {metrics.test_coverage_percent:.1f}% (target: ≥70%)",
                    priority="medium",
                    action="Add tests for uncovered code paths",
                )
            )

    # Check delta regressions
    if delta is not None and delta.has_regressions:
        for detail in delta.regression_details:
            recommendations.append(
                Recommendation(
                    type="blocker",
                    message=f"Regression detected: {detail}",
                    priority="critical",
                    action="Review changes and fix regressions before merging",
                )
            )

    return recommendations

