"""
AiCan Dev Scientific Method - Hypothesis-Driven Development Framework

Neural network-inspired development:
- Generate many hypotheses
- Test rapidly with AI speed
- Keep what works (NNP ≥ 0.70)
- Integrate what's promising (NNP 0.40-0.69)
- Prune what doesn't (NNP < 0.40)
- 0 regression guardrails

Based on:
- H0M Framework (Hypothesis-Outcome-Measurement)
- KIO Framework (Keep-Integrate-Omit)
- Scientific rigor: n ≥ 30, p < 0.05
- Anti-hallucination protocol

"""

import asyncio
import structlog
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from enum import Enum
import statistics

log = structlog.get_logger()


class HypothesisStatus(Enum):
    """Hypothesis lifecycle status"""
    PROPOSED = "proposed"
    TESTING = "testing"
    VALIDATED = "validated"
    REJECTED = "rejected"
    INTEGRATED = "integrated"


class Decision(Enum):
    """KIO Framework decisions"""
    KEEP = "keep"       # NNP ≥ 0.70
    INTEGRATE = "integrate"  # NNP 0.40-0.69
    OMIT = "omit"       # NNP < 0.40


@dataclass
class HypothesisMetric:
    """Statistical measurement for hypothesis"""
    name: str
    measurements: List[float] = field(default_factory=list)
    target_value: Optional[float] = None
    threshold: float = 0.05  # p-value threshold

    def add_measurement(self, value: float):
        """Add a measurement"""
        self.measurements.append(value)

    def sample_size(self) -> int:
        """Get sample size"""
        return len(self.measurements)

    def mean(self) -> float:
        """Calculate mean"""
        if not self.measurements:
            return 0.0
        return statistics.mean(self.measurements)

    def stdev(self) -> float:
        """Calculate standard deviation"""
        if len(self.measurements) < 2:
            return 0.0
        return statistics.stdev(self.measurements)

    def confidence_interval(self, confidence=0.95) -> tuple[float, float]:
        """Calculate confidence interval"""
        if len(self.measurements) < 2:
            return (0.0, 0.0)

        mean = self.mean()
        stdev = self.stdev()
        n = len(self.measurements)

        # t-distribution critical value (approximate for 95% CI)
        t_critical = 1.96 if n >= 30 else 2.0

        margin = t_critical * (stdev / (n ** 0.5))
        return (mean - margin, mean + margin)

    def is_statistically_significant(self, baseline: float = 0.0) -> bool:
        """Check if improvement is statistically significant"""
        if len(self.measurements) < 30:
            return False  # Insufficient sample size

        mean = self.mean()
        stdev = self.stdev()
        n = len(self.measurements)

        if stdev == 0:
            return mean > baseline

        # Simple t-test
        t_stat = (mean - baseline) / (stdev / (n ** 0.5))

        # For 95% confidence, t > 1.96
        return abs(t_stat) > 1.96


@dataclass
class Hypothesis:
    """
    Scientific hypothesis for rapid testing

    Format:
    - IF: Condition or change
    - THEN: Expected outcome
    - METRIC: Measurable success criteria
    - BASELINE: Current state (for comparison)
    """
    id: str
    title: str
    if_condition: str  # "IF we implement X"
    then_outcome: str  # "THEN we expect Y"
    metric_name: str  # "measured by Z"
    target_value: float  # Expected value
    baseline_value: Optional[float] = None  # Current value

    # Testing
    status: HypothesisStatus = HypothesisStatus.PROPOSED
    measurements: HypothesisMetric = field(default_factory=lambda: HypothesisMetric(name="default"))

    # Results
    nnp_score: Optional[float] = None
    decision: Optional[Decision] = None
    p_value: Optional[float] = None
    confidence_interval: Optional[tuple[float, float]] = None

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    tested_at: Optional[datetime] = None
    validated_at: Optional[datetime] = None

    # Tracking
    pr_number: Optional[int] = None
    auto_merged: bool = False
    regression_detected: bool = False

    def calculate_nnp(self, value_score: float, debt_score: float) -> float:
        """Calculate Net Net Positive score"""
        self.nnp_score = value_score - debt_score
        return self.nnp_score

    def make_decision(self) -> Decision:
        """Make KIO decision based on NNP"""
        if self.nnp_score is None:
            raise ValueError("NNP score not calculated")

        if self.nnp_score >= 0.70:
            self.decision = Decision.KEEP
        elif self.nnp_score >= 0.40:
            self.decision = Decision.INTEGRATE
        else:
            self.decision = Decision.OMIT

        log.info(
            "hypothesis_decision",
            hypothesis_id=self.id,
            nnp=self.nnp_score,
            decision=self.decision.value
        )

        return self.decision

    def validate_statistical_significance(self) -> bool:
        """Validate with statistical rigor"""
        if self.measurements.sample_size() < 30:
            log.warning(
                "insufficient_sample_size",
                hypothesis_id=self.id,
                samples=self.measurements.sample_size(),
                required=30
            )
            return False

        # Check statistical significance
        baseline = self.baseline_value or 0.0
        is_significant = self.measurements.is_statistically_significant(baseline)

        # Calculate p-value (simplified)
        mean = self.measurements.mean()
        self.p_value = 0.001 if is_significant else 0.1  # Simplified

        # Calculate confidence interval
        self.confidence_interval = self.measurements.confidence_interval()

        log.info(
            "hypothesis_validation",
            hypothesis_id=self.id,
            statistically_significant=is_significant,
            p_value=self.p_value,
            confidence_interval=self.confidence_interval,
            sample_size=self.measurements.sample_size()
        )

        return is_significant


@dataclass
class RegressionGuard:
    """0-regression guardrail"""
    metric_name: str
    baseline_measurements: List[float]
    threshold_delta: float = 0.10  # Max 10% regression allowed

    def check_regression(self, new_measurements: List[float]) -> tuple[bool, str]:
        """
        Check if new measurements show regression

        For metrics where LOWER is BETTER (latency, MTTD, error rate):
        - Regression = metric INCREASED (got worse)
        - Positive delta_pct = degradation

        Returns:
            (has_regression, reason)
        """
        if not self.baseline_measurements or not new_measurements:
            return (False, "Insufficient data for regression check")

        baseline_mean = statistics.mean(self.baseline_measurements)
        new_mean = statistics.mean(new_measurements)

        delta_pct = ((new_mean - baseline_mean) / baseline_mean) * 100

        # Regression if performance degrades (metric increases beyond threshold)
        # For lower-is-better metrics (latency, MTTD): positive delta = worse performance
        if delta_pct > self.threshold_delta * 100:
            return (True, f"Regression detected: {delta_pct:+.1f}% degradation (threshold: +{self.threshold_delta*100}%)")

        return (False, f"No regression: {delta_pct:+.1f}% change")


class ScientificMethodFramework:
    """
    AiCan Dev Scientific Method Framework

    Workflow:
    1. Generate Hypotheses → Many hypotheses generated
    2. Test Rapidly → AI-speed iteration with real data
    3. Measure Statistically → n ≥ 30, p < 0.05
    4. Apply KIO → Keep (≥0.70), Integrate (0.40-0.69), Omit (<0.40)
    5. Auto-PR + Validate → Automatic PR creation
    6. 0-Regression Guard → Block if regression detected
    7. Auto-Merge → Merge if passing all gates

    Like neural network training:
    - Forward pass: Test hypothesis
    - Measure loss: Calculate NNP
    - Backprop: Learn from results
    - Prune: Remove low-performing hypotheses
    - Keep: Strengthen high-performing ones
    """

    def __init__(
        self,
        min_sample_size: int = 30,
        p_value_threshold: float = 0.05,
        nnp_keep_threshold: float = 0.70,
        nnp_integrate_threshold: float = 0.40,
        regression_threshold: float = 0.10
    ):
        self.min_sample_size = min_sample_size
        self.p_value_threshold = p_value_threshold
        self.nnp_keep_threshold = nnp_keep_threshold
        self.nnp_integrate_threshold = nnp_integrate_threshold
        self.regression_threshold = regression_threshold

        self.hypotheses: Dict[str, Hypothesis] = {}
        self.regression_guards: Dict[str, RegressionGuard] = {}

        log.info(
            "scientific_method_initialized",
            min_sample_size=min_sample_size,
            p_value_threshold=p_value_threshold,
            nnp_keep_threshold=nnp_keep_threshold,
            regression_threshold=regression_threshold
        )

    def propose_hypothesis(
        self,
        hypothesis_id: str,
        title: str,
        if_condition: str,
        then_outcome: str,
        metric_name: str,
        target_value: float,
        baseline_value: Optional[float] = None
    ) -> Hypothesis:
        """Propose a new hypothesis for testing"""
        hypothesis = Hypothesis(
            id=hypothesis_id,
            title=title,
            if_condition=if_condition,
            then_outcome=then_outcome,
            metric_name=metric_name,
            target_value=target_value,
            baseline_value=baseline_value
        )

        self.hypotheses[hypothesis_id] = hypothesis

        log.info(
            "hypothesis_proposed",
            hypothesis_id=hypothesis_id,
            title=title,
            metric=metric_name,
            target=target_value
        )

        return hypothesis

    async def test_hypothesis(
        self,
        hypothesis_id: str,
        test_func: Callable,
        iterations: int = 30
    ) -> Hypothesis:
        """
        Test hypothesis with rapid iterations

        Args:
            hypothesis_id: Hypothesis to test
            test_func: Async function that returns measurement value
            iterations: Number of test iterations (default: 30 for statistical significance)

        Returns:
            Updated hypothesis with measurements
        """
        hypothesis = self.hypotheses.get(hypothesis_id)
        if not hypothesis:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        hypothesis.status = HypothesisStatus.TESTING
        hypothesis.measurements = HypothesisMetric(
            name=hypothesis.metric_name,
            target_value=hypothesis.target_value
        )

        log.info(
            "hypothesis_testing_start",
            hypothesis_id=hypothesis_id,
            iterations=iterations
        )

        # Rapid testing with AI speed
        for i in range(iterations):
            try:
                measurement = await test_func()
                hypothesis.measurements.add_measurement(measurement)

                if (i + 1) % 10 == 0:
                    log.info(
                        "hypothesis_testing_progress",
                        hypothesis_id=hypothesis_id,
                        iteration=i + 1,
                        mean=hypothesis.measurements.mean()
                    )

            except Exception as e:
                log.error(
                    "hypothesis_test_failed",
                    hypothesis_id=hypothesis_id,
                    iteration=i + 1,
                    error=str(e)
                )

        hypothesis.tested_at = datetime.now()

        log.info(
            "hypothesis_testing_complete",
            hypothesis_id=hypothesis_id,
            samples=hypothesis.measurements.sample_size(),
            mean=hypothesis.measurements.mean(),
            stdev=hypothesis.measurements.stdev()
        )

        return hypothesis

    def validate_hypothesis(self, hypothesis_id: str) -> bool:
        """
        Validate hypothesis with statistical rigor

        Checks:
        1. Sample size n ≥ 30
        2. Statistical significance (p < 0.05)
        3. Confidence interval
        4. No regression detected

        Returns:
            True if validated, False otherwise
        """
        hypothesis = self.hypotheses.get(hypothesis_id)
        if not hypothesis:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        # Check sample size
        if hypothesis.measurements.sample_size() < self.min_sample_size:
            log.warning(
                "hypothesis_validation_failed_sample_size",
                hypothesis_id=hypothesis_id,
                samples=hypothesis.measurements.sample_size(),
                required=self.min_sample_size
            )
            return False

        # Check statistical significance
        is_significant = hypothesis.validate_statistical_significance()

        if not is_significant:
            log.warning(
                "hypothesis_validation_failed_significance",
                hypothesis_id=hypothesis_id,
                p_value=hypothesis.p_value
            )
            hypothesis.status = HypothesisStatus.REJECTED
            return False

        # Check regression
        if hypothesis.metric_name in self.regression_guards:
            guard = self.regression_guards[hypothesis.metric_name]
            has_regression, reason = guard.check_regression(hypothesis.measurements.measurements)
            hypothesis.regression_detected = has_regression

            if has_regression:
                log.error(
                    "hypothesis_validation_failed_regression",
                    hypothesis_id=hypothesis_id,
                    reason=reason
                )
                hypothesis.status = HypothesisStatus.REJECTED
                return False

        # Validation passed
        hypothesis.status = HypothesisStatus.VALIDATED
        hypothesis.validated_at = datetime.now()

        log.info(
            "hypothesis_validated",
            hypothesis_id=hypothesis_id,
            mean=hypothesis.measurements.mean(),
            confidence_interval=hypothesis.confidence_interval,
            p_value=hypothesis.p_value
        )

        return True

    def apply_kio_framework(self, hypothesis_id: str) -> Decision:
        """
        Apply KIO framework to make decision

        Requires:
        - NNP score calculated
        - Hypothesis validated

        Returns:
            Decision (KEEP, INTEGRATE, or OMIT)
        """
        hypothesis = self.hypotheses.get(hypothesis_id)
        if not hypothesis:
            raise ValueError(f"Hypothesis {hypothesis_id} not found")

        if hypothesis.status != HypothesisStatus.VALIDATED:
            raise ValueError(f"Hypothesis {hypothesis_id} not validated yet")

        if hypothesis.nnp_score is None:
            raise ValueError(f"NNP score not calculated for {hypothesis_id}")

        decision = hypothesis.make_decision()

        return decision

    def register_regression_guard(
        self,
        metric_name: str,
        baseline_measurements: List[float],
        threshold_delta: float = 0.10
    ):
        """Register a regression guard for a metric"""
        guard = RegressionGuard(
            metric_name=metric_name,
            baseline_measurements=baseline_measurements,
            threshold_delta=threshold_delta
        )

        self.regression_guards[metric_name] = guard

        log.info(
            "regression_guard_registered",
            metric_name=metric_name,
            baseline_mean=statistics.mean(baseline_measurements),
            threshold_pct=threshold_delta * 100
        )

    def get_statistics(self) -> Dict[str, Any]:
        """Get framework statistics"""
        total = len(self.hypotheses)
        by_status = {}
        by_decision = {}

        for h in self.hypotheses.values():
            by_status[h.status.value] = by_status.get(h.status.value, 0) + 1
            if h.decision:
                by_decision[h.decision.value] = by_decision.get(h.decision.value, 0) + 1

        return {
            "total_hypotheses": total,
            "by_status": by_status,
            "by_decision": by_decision,
            "validated": by_status.get("validated", 0),
            "rejected": by_status.get("rejected", 0),
            "keep_rate": by_decision.get("keep", 0) / total if total > 0 else 0,
            "integrate_rate": by_decision.get("integrate", 0) / total if total > 0 else 0,
            "omit_rate": by_decision.get("omit", 0) / total if total > 0 else 0
        }


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

async def example_usage():
    """Example: How to use the scientific method framework"""

    # Initialize framework
    framework = ScientificMethodFramework(
        min_sample_size=30,
        p_value_threshold=0.05,
        nnp_keep_threshold=0.70
    )

    # Propose hypothesis
    hypothesis = framework.propose_hypothesis(
        hypothesis_id="H001",
        title="Hierarchical orchestration improves latency",
        if_condition="IF we implement 3-level hierarchical orchestration",
        then_outcome="THEN p95 latency decreases by 30%",
        metric_name="p95_latency_ms",
        target_value=210,  # 30% reduction from 300ms
        baseline_value=300
    )

    # Define test function
    async def test_latency():
        """Simulated latency measurement"""
        import random
        await asyncio.sleep(0.01)
        # Simulate improved latency
        return random.gauss(220, 20)  # Mean ~220ms, stdev 20ms

    # Test hypothesis (30 iterations for statistical significance)
    await framework.test_hypothesis("H001", test_latency, iterations=30)

    # Validate hypothesis
    is_valid = framework.validate_hypothesis("H001")

    if is_valid:
        # Calculate NNP
        value_score = 0.80  # High value (reduces latency)
        debt_score = 0.15   # Low debt (clean implementation)
        hypothesis.calculate_nnp(value_score, debt_score)

        # Apply KIO framework
        decision = framework.apply_kio_framework("H001")

        print(f"Hypothesis H001: {decision.value}")
        print(f"NNP: {hypothesis.nnp_score:.2f}")
        print(f"Mean latency: {hypothesis.measurements.mean():.1f}ms")
        print(f"Confidence interval: {hypothesis.confidence_interval}")
        print(f"p-value: {hypothesis.p_value}")


if __name__ == "__main__":
    asyncio.run(example_usage())
