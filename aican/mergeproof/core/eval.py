"""
Core evaluation logic for MergeProof CI analysis.

Pure functions: no network, no disk IO beyond logging.
Takes structured CI run data and returns an analysis object.
"""

from __future__ import annotations

from typing import List

from .models import CiRunInput, CiRunAnalysis, TestCaseResult


def _partition_tests(tests: List[TestCaseResult]):
    failing = [t for t in tests if t.status.lower() == "failed"]
    flaky = [t for t in tests if t.flaky]
    return failing, flaky


def evaluate_ci_run(ci: CiRunInput) -> CiRunAnalysis:
    """
    Pure-ish function: given normalized CI run data, compute risk score
    and derived metrics.

    v0 heuristic (replace with your real logic over time):

    - Base risk from failure rate.
    - Add penalty for flake rate.
    - Add penalty for long average test time.
    """
    failing, flaky = _partition_tests(ci.tests)

    total_tests = ci.metrics.get("total_tests", float(len(ci.tests)))
    failed_tests = ci.metrics.get("failed_tests", float(len(failing)))
    flake_rate = ci.metrics.get("flake_rate", 0.0)
    avg_duration = ci.metrics.get("avg_duration_seconds", 0.0)

    failure_rate = (failed_tests / total_tests) if total_tests > 0 else 0.0

    # Simple, transparent scoring – good enough for v0 SaaS (and easy to explain)
    risk = 0.0
    risk += min(1.0, failure_rate * 2.0)       # heavy weight on failures
    risk += min(0.5, flake_rate * 1.5)         # moderate weight on flakiness
    if avg_duration > 5.0:                     # slow test suites get extra risk
        risk += 0.2

    risk = min(1.0, risk)

    recommendations: List[str] = []

    if failed_tests > 0:
        recommendations.append(
            f"{int(failed_tests)} failing tests detected; fix before merging."
        )
    if flake_rate > 0.05:
        recommendations.append(
            f"Flake rate {flake_rate:.2%} exceeds 5%; prioritize stabilizing flaky tests."
        )
    if avg_duration > 10.0:
        recommendations.append(
            f"Average test duration {avg_duration:.1f}s is high; investigate slow tests."
        )

    summary_metrics = {
        "total_tests": float(total_tests),
        "failed_tests": float(failed_tests),
        "failure_rate": float(failure_rate),
        "flake_rate": float(flake_rate),
        "avg_duration_seconds": float(avg_duration),
    }

    return CiRunAnalysis(
        repo=ci.repo,
        commit_sha=ci.commit_sha,
        branch=ci.branch,
        provider=ci.provider,
        workflow_name=ci.workflow_name,
        run_id=ci.run_id,
        failing_tests=failing,
        flaky_tests=flaky,
        summary_metrics=summary_metrics,
        risk_score=risk,
        recommendations=recommendations,
    )
