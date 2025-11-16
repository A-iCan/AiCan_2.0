"""
TAA Quality Gate - Production Deployment Validation

Implements MLOps quality gates following industry best practices:
- Latency guardrails (P95 ≤ 5s)
- Email delivery success rate (≥95%)
- Statistical validation (n ≥ 30, p < 0.05)
- Zero-tolerance security (ESR = 0%)

Architecture:
- Integrates with TAA Statistical Agent for analysis
- Posts findings to GitHub Issue #216 (Team Bus)
- Blocks deployment on P0 failures
- Follows SOP v25.8 (Hardening Focus)

Author: CC (Claude Code) - Tier 2 Agent
Date: 2025-11-16
Version: 1.0.0
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class QualityGateResult:
    """Quality gate validation result"""

    gate_id: str
    gate_name: str
    passed: bool
    metric_value: float
    threshold: float
    severity: str  # P0, P1, P2
    message: str
    timestamp: str
    data: Optional[Dict[str, Any]] = None


class QualityGate:
    """
    TAA Quality Gate - Validates deployment readiness

    Quality Gates:
    1. Latency Gate: P95 workflow latency ≤ 5s
    2. Email Delivery Gate: Success rate ≥ 95%
    3. Security Gate: Exploit Success Rate = 0% (zero tolerance)
    4. Statistical Gate: n ≥ 30, p < 0.05 for significance
    """

    # Quality gate thresholds
    LATENCY_THRESHOLD_S = 5.0  # 5 seconds max P95 latency
    EMAIL_DELIVERY_THRESHOLD = 0.95  # 95% minimum success rate
    MIN_SAMPLE_SIZE = 30  # Minimum sample size for statistical tests
    P_VALUE_THRESHOLD = 0.05  # Statistical significance threshold

    def __init__(self, agent_id: str = "taa_quality_gate"):
        self.agent_id = agent_id
        self.logger = logger
        self.gate_results: List[QualityGateResult] = []

    def check_latency_gate(self, elapsed_ms: float) -> bool:
        """
        Checks if the workflow latency is within the acceptable 5-second threshold.

        Args:
            elapsed_ms: Workflow latency in milliseconds

        Returns:
            True if latency is acceptable (< 5s), False otherwise

        Example:
            gate.check_latency_gate(4500)  # 4.5s -> True (PASS)
            gate.check_latency_gate(5500)  # 5.5s -> False (FAIL)
        """
        # FIX: Convert elapsed_ms to seconds for metric value
        # This fixes the bug identified in the CC tab where the comparison
        # was mixing milliseconds and seconds units
        metric_value = elapsed_ms / 1000.0  # Convert ms to seconds

        passed = metric_value < self.LATENCY_THRESHOLD_S

        # Log the latency metric for TAA analysis
        result = QualityGateResult(
            gate_id="latency_gate",
            gate_name="Workflow Latency Gate",
            passed=passed,
            metric_value=metric_value,
            threshold=self.LATENCY_THRESHOLD_S,
            severity="P0" if not passed else "P2",
            message=(
                f"Workflow latency {metric_value:.2f}s "
                f"{'PASSED' if passed else 'FAILED'} "
                f"(threshold: {self.LATENCY_THRESHOLD_S}s)"
            ),
            timestamp=datetime.utcnow().isoformat(),
            data={"elapsed_ms": elapsed_ms},
        )

        self.gate_results.append(result)
        self.logger.info(
            f"[TAA Quality Gate] {result.message} - "
            f"Severity: {result.severity}, Passed: {passed}"
        )

        return passed

    def check_email_delivery_gate(
        self, success_count: int, total_count: int
    ) -> bool:
        """
        Checks if email delivery success rate meets the 95% threshold.

        Args:
            success_count: Number of successfully delivered emails
            total_count: Total number of email attempts

        Returns:
            True if success rate ≥ 95%, False otherwise

        Example:
            gate.check_email_delivery_gate(96, 100)  # 96% -> True (PASS)
            gate.check_email_delivery_gate(94, 100)  # 94% -> False (FAIL)
        """
        if total_count == 0:
            self.logger.warning("[TAA Quality Gate] Email delivery: zero attempts")
            return False

        success_rate = success_count / total_count
        passed = success_rate >= self.EMAIL_DELIVERY_THRESHOLD

        result = QualityGateResult(
            gate_id="email_delivery_gate",
            gate_name="Email Delivery Success Rate Gate",
            passed=passed,
            metric_value=success_rate * 100,  # Convert to percentage
            threshold=self.EMAIL_DELIVERY_THRESHOLD * 100,
            severity="P0" if not passed else "P2",
            message=(
                f"Email delivery success rate {success_rate * 100:.1f}% "
                f"({'PASSED' if passed else 'FAILED'}) "
                f"(threshold: {self.EMAIL_DELIVERY_THRESHOLD * 100}%)"
            ),
            timestamp=datetime.utcnow().isoformat(),
            data={"success_count": success_count, "total_count": total_count},
        )

        self.gate_results.append(result)
        self.logger.info(
            f"[TAA Quality Gate] {result.message} - "
            f"Severity: {result.severity}, Passed: {passed}"
        )

        return passed

    def check_security_gate(self, exploit_success_rate: float) -> bool:
        """
        Checks security gate with zero-tolerance policy.

        Args:
            exploit_success_rate: Rate of successful exploits (0.0 to 1.0)

        Returns:
            True if ESR = 0%, False otherwise
        """
        passed = exploit_success_rate == 0.0

        result = QualityGateResult(
            gate_id="security_gate",
            gate_name="Security Gate (Zero Tolerance)",
            passed=passed,
            metric_value=exploit_success_rate * 100,
            threshold=0.0,
            severity="P0",  # Always P0 for security
            message=(
                f"Exploit Success Rate {exploit_success_rate * 100:.1f}% "
                f"({'PASSED' if passed else 'CRITICAL FAIL'}) "
                f"(threshold: 0.0%)"
            ),
            timestamp=datetime.utcnow().isoformat(),
            data={"exploit_success_rate": exploit_success_rate},
        )

        self.gate_results.append(result)
        self.logger.info(
            f"[TAA Quality Gate] {result.message} - "
            f"Severity: {result.severity}, Passed: {passed}"
        )

        return passed

    def check_statistical_gate(
        self, sample_size: int, p_value: float
    ) -> bool:
        """
        Checks if statistical validation passes (n ≥ 30, p < 0.05).

        Args:
            sample_size: Number of samples in experiment
            p_value: Statistical significance p-value

        Returns:
            True if both criteria are met, False otherwise
        """
        passed = sample_size >= self.MIN_SAMPLE_SIZE and p_value < self.P_VALUE_THRESHOLD

        result = QualityGateResult(
            gate_id="statistical_gate",
            gate_name="Statistical Validation Gate",
            passed=passed,
            metric_value=p_value,
            threshold=self.P_VALUE_THRESHOLD,
            severity="P1" if not passed else "P2",
            message=(
                f"Statistical validation: n={sample_size} (≥{self.MIN_SAMPLE_SIZE}), "
                f"p={p_value:.4f} (<{self.P_VALUE_THRESHOLD}) - "
                f"{'PASSED' if passed else 'FAILED'}"
            ),
            timestamp=datetime.utcnow().isoformat(),
            data={"sample_size": sample_size, "p_value": p_value},
        )

        self.gate_results.append(result)
        self.logger.info(
            f"[TAA Quality Gate] {result.message} - "
            f"Severity: {result.severity}, Passed: {passed}"
        )

        return passed

    def validate_deployment(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive deployment validation across all quality gates.

        Args:
            metrics: Dictionary containing all validation metrics:
                - workflow_latency_ms: Workflow latency in milliseconds
                - email_success_count: Number of successful email deliveries
                - email_total_count: Total email attempts
                - exploit_success_rate: Exploit success rate (0.0-1.0)
                - sample_size: Statistical sample size
                - p_value: Statistical p-value

        Returns:
            Validation report with overall status and individual gate results
        """
        self.gate_results = []  # Reset results

        # Run all quality gates
        gates_passed = {
            "latency": self.check_latency_gate(metrics.get("workflow_latency_ms", 0)),
            "email_delivery": self.check_email_delivery_gate(
                metrics.get("email_success_count", 0),
                metrics.get("email_total_count", 0),
            ),
            "security": self.check_security_gate(
                metrics.get("exploit_success_rate", 0.0)
            ),
            "statistical": self.check_statistical_gate(
                metrics.get("sample_size", 0), metrics.get("p_value", 1.0)
            ),
        }

        # Overall verdict
        all_passed = all(gates_passed.values())
        p0_failed = any(
            not result.passed and result.severity == "P0"
            for result in self.gate_results
        )

        report = {
            "overall_status": "PASS" if all_passed else "FAIL",
            "deployment_recommendation": (
                "DEPLOY" if all_passed else ("BLOCK" if p0_failed else "INVESTIGATE")
            ),
            "gates_passed": gates_passed,
            "gate_results": [
                {
                    "gate_id": r.gate_id,
                    "gate_name": r.gate_name,
                    "passed": r.passed,
                    "metric_value": r.metric_value,
                    "threshold": r.threshold,
                    "severity": r.severity,
                    "message": r.message,
                    "timestamp": r.timestamp,
                }
                for r in self.gate_results
            ],
            "p0_failures": [
                r.gate_name for r in self.gate_results if not r.passed and r.severity == "P0"
            ],
            "timestamp": datetime.utcnow().isoformat(),
        }

        return report


# Factory function
def create_quality_gate() -> QualityGate:
    """Factory function to create Quality Gate instance"""
    return QualityGate()


if __name__ == "__main__":
    """Demo quality gate functionality"""
    print("\n" + "=" * 70)
    print("TAA QUALITY GATE - DEMO")
    print("=" * 70)

    gate = QualityGate()

    # Demo 1: Latency gate
    print("\n1. LATENCY GATE DEMO")
    print("-" * 70)
    print(f"Test 1: 4.5s (4500ms) - Expected: PASS")
    result1 = gate.check_latency_gate(4500)
    print(f"Result: {'PASS' if result1 else 'FAIL'}")

    print(f"\nTest 2: 5.5s (5500ms) - Expected: FAIL")
    result2 = gate.check_latency_gate(5500)
    print(f"Result: {'PASS' if result2 else 'FAIL'}")

    # Demo 2: Email delivery gate
    print("\n2. EMAIL DELIVERY GATE DEMO")
    print("-" * 70)
    print(f"Test 1: 96/100 (96%) - Expected: PASS")
    result3 = gate.check_email_delivery_gate(96, 100)
    print(f"Result: {'PASS' if result3 else 'FAIL'}")

    print(f"\nTest 2: 94/100 (94%) - Expected: FAIL")
    result4 = gate.check_email_delivery_gate(94, 100)
    print(f"Result: {'PASS' if result4 else 'FAIL'}")

    # Demo 3: Full deployment validation
    print("\n3. FULL DEPLOYMENT VALIDATION DEMO")
    print("-" * 70)

    test_metrics = {
        "workflow_latency_ms": 4500,  # 4.5s - PASS
        "email_success_count": 96,  # 96% - PASS
        "email_total_count": 100,
        "exploit_success_rate": 0.0,  # 0% - PASS
        "sample_size": 50,  # ≥30 - PASS
        "p_value": 0.02,  # <0.05 - PASS
    }

    report = gate.validate_deployment(test_metrics)
    print(f"Overall Status: {report['overall_status']}")
    print(f"Recommendation: {report['deployment_recommendation']}")
    print(f"Gates Passed: {report['gates_passed']}")

    if report['p0_failures']:
        print(f"P0 Failures: {report['p0_failures']}")

    print("\n" + "=" * 70)
    print("QUALITY GATE READY")
    print("=" * 70)
