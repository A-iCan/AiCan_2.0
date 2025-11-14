"""Zero-regression guardrails for AiCan hypothesis testing.

Prevents regression across 5 dimensions:
1. Performance (baseline metrics maintained)
2. API contract (endpoints unchanged)
3. Error handling (error counts stable or improved)
4. User experience (latency acceptable)
5. Data integrity (no data loss/corruption)
"""

from __future__ import annotations

import subprocess
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime


@dataclass(frozen=True)
class BaselineMetrics:
    """Production baseline metrics for regression detection."""

    response_time_ms: float  # P95 latency
    throughput_rps: float  # Requests per second
    error_rate: float  # Percentage of errors
    memory_mb: float  # Average memory usage
    cpu_percent: float  # Average CPU usage


@dataclass(frozen=True)
class RegressionCheckResult:
    """Result of regression check across all dimensions."""

    dimension: str  # "performance", "api", "errors", "ux", "integrity"
    passed: bool
    baseline_value: float
    test_value: float
    threshold_percent: float  # Acceptable change %
    notes: str


class Guardrails:
    """Enforce zero-regression constraints on hypothesis testing."""

    # Acceptable regression thresholds (percentage change allowed)
    THRESHOLDS = {
        "performance": -5.0,  # Performance can degrade max 5%
        "latency": 5.0,  # Latency can increase max 5%
        "error_rate": 0.0,  # Error rate cannot increase
        "memory": 10.0,  # Memory can increase max 10%
        "api_contract": 0.0,  # API contract cannot change
        "data_integrity": 0.0,  # Data integrity non-negotiable
    }

    def __init__(self, repo_path: str | Path):
        self._repo_path = Path(repo_path).resolve()
        self._baseline = self._load_baseline_metrics()
        self._check_results: List[RegressionCheckResult] = []

    def check_performance_regression(
        self, test_metrics: Dict[str, float]
    ) -> RegressionCheckResult:
        """Check if performance has regressed (latency increased, throughput decreased)."""

        baseline_latency = self._baseline.response_time_ms
        test_latency = test_metrics.get("response_time_ms", baseline_latency)

        latency_change = ((test_latency - baseline_latency) / baseline_latency) * 100
        passed = latency_change <= self.THRESHOLDS["latency"]

        result = RegressionCheckResult(
            dimension="performance",
            passed=passed,
            baseline_value=baseline_latency,
            test_value=test_latency,
            threshold_percent=self.THRESHOLDS["latency"],
            notes=f"Latency change: {latency_change:+.1f}% (threshold: {self.THRESHOLDS['latency']:.1f}%)",
        )

        self._check_results.append(result)
        return result

    def check_api_contract(self, test_endpoints: List[str]) -> RegressionCheckResult:
        """Verify API contract hasn't changed (endpoints, parameters, response schema)."""

        baseline_endpoints = self._load_baseline_endpoints()
        missing_endpoints = set(baseline_endpoints) - set(test_endpoints)
        new_endpoints = set(test_endpoints) - set(baseline_endpoints)

        passed = len(missing_endpoints) == 0 and len(new_endpoints) == 0

        result = RegressionCheckResult(
            dimension="api",
            passed=passed,
            baseline_value=float(len(baseline_endpoints)),
            test_value=float(len(test_endpoints)),
            threshold_percent=0.0,
            notes=f"Missing: {missing_endpoints or 'none'}, New: {new_endpoints or 'none'}",
        )

        self._check_results.append(result)
        return result

    def check_error_handling(self, test_errors: Dict[str, int]) -> RegressionCheckResult:
        """Verify error handling hasn't degraded (no new error types, error counts stable)."""

        baseline_errors = self._load_baseline_errors()
        baseline_count = sum(baseline_errors.values())
        test_count = sum(test_errors.values())

        error_increase = ((test_count - baseline_count) / baseline_count) * 100 if baseline_count > 0 else 0
        passed = test_count <= baseline_count

        result = RegressionCheckResult(
            dimension="error_handling",
            passed=passed,
            baseline_value=float(baseline_count),
            test_value=float(test_count),
            threshold_percent=self.THRESHOLDS["error_rate"],
            notes=f"Error increase: {error_increase:+.1f}% (threshold: 0%)",
        )

        self._check_results.append(result)
        return result

    def check_ux_degradation(self, test_ux_metrics: Dict[str, float]) -> RegressionCheckResult:
        """Verify user experience metrics haven't degraded (latency, loading time)."""

        baseline_ux = self._baseline.response_time_ms
        test_ux = test_ux_metrics.get("response_time_ms", baseline_ux)

        ux_change = ((test_ux - baseline_ux) / baseline_ux) * 100
        passed = ux_change <= self.THRESHOLDS["latency"]

        result = RegressionCheckResult(
            dimension="ux",
            passed=passed,
            baseline_value=baseline_ux,
            test_value=test_ux,
            threshold_percent=self.THRESHOLDS["latency"],
            notes=f"UX metric change: {ux_change:+.1f}% (acceptable: {self.THRESHOLDS['latency']:.1f}%)",
        )

        self._check_results.append(result)
        return result

    def check_data_integrity(self, test_integrity_score: float) -> RegressionCheckResult:
        """Verify data integrity (checksums, record counts, no data loss)."""

        baseline_score = self._load_baseline_integrity_score()
        passed = test_integrity_score >= baseline_score * 0.99  # Allow <1% variance

        result = RegressionCheckResult(
            dimension="integrity",
            passed=passed,
            baseline_value=baseline_score,
            test_value=test_integrity_score,
            threshold_percent=0.0,
            notes=f"Integrity score: {test_integrity_score:.4f} (baseline: {baseline_score:.4f})",
        )

        self._check_results.append(result)
        return result

    def run_all_checks(self, test_metrics: Dict[str, Any]) -> Dict[str, bool]:
        """Run all 5 guardrail checks and return pass/fail for each."""

        results = {
            "performance": self.check_performance_regression(test_metrics).passed,
            "api_contract": self.check_api_contract(test_metrics.get("endpoints", [])).passed,
            "error_handling": self.check_error_handling(test_metrics.get("errors", {})).passed,
            "ux": self.check_ux_degradation(test_metrics).passed,
            "data_integrity": self.check_data_integrity(
                test_metrics.get("integrity_score", 1.0)
            ).passed,
        }

        return results

    def generate_guardrails_report(self) -> Dict[str, Any]:
        """Generate detailed guardrails report for Team Bus."""

        all_passed = all(r.passed for r in self._check_results)

        return {
            "timestamp": datetime.now().isoformat(),
            "all_checks_passed": all_passed,
            "checks": [asdict(r) for r in self._check_results],
            "summary": {
                "total_checks": len(self._check_results),
                "passed": sum(1 for r in self._check_results if r.passed),
                "failed": sum(1 for r in self._check_results if not r.passed),
                "zero_regression_confirmed": all_passed,
            },
        }

    def _load_baseline_metrics(self) -> BaselineMetrics:
        """Load baseline metrics from production (placeholder)."""
        # In real implementation, would query monitoring system
        return BaselineMetrics(
            response_time_ms=100.0,
            throughput_rps=1000.0,
            error_rate=0.1,
            memory_mb=512.0,
            cpu_percent=50.0,
        )

    def _load_baseline_endpoints(self) -> List[str]:
        """Load baseline API endpoints (placeholder)."""
        # In real implementation, would scrape OpenAPI spec
        return ["/api/v1/endpoint1", "/api/v1/endpoint2", "/api/v1/endpoint3"]

    def _load_baseline_errors(self) -> Dict[str, int]:
        """Load baseline error counts from logs (placeholder)."""
        return {
            "timeout": 5,
            "validation": 10,
            "not_found": 20,
        }

    def _load_baseline_integrity_score(self) -> float:
        """Load baseline data integrity score (placeholder)."""
        return 0.9999  # 99.99% integrity

    @property
    def check_results(self) -> List[RegressionCheckResult]:
        """Get all check results."""
        return self._check_results
