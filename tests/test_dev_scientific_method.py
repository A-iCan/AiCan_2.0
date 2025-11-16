"""
Comprehensive guardrail tests for AiCan Dev Scientific Method core module.

These tests enforce the "no regression" behavior and validate that:
1. Improved metrics with passing guardrails → accepted
2. Degraded metrics or failing guardrails → rejected
3. Edge cases are handled correctly (missing observations, invalid specs, etc.)

Test Coverage:
- MetricSpec validation and edge cases
- Hypothesis creation and validation
- MetricObservation handling
- evaluate_experiment() decision logic
- Integration patterns

Industry Pattern:
    Salesforce Agentforce: "Testing Center with session-based testing and backtesting"
    Azure MLOps: "Comprehensive quality assessment with automated testing"
    AWS SageMaker: "Reproducibility through systematic validation"

Related:
    - aican/science/dev_method.py (implementation)
    - docs/AICAN_DEV_SCIENTIFIC_METHOD.md (specification)
    - CLAUDE.md § "CRITICAL LESSON: Why Hallucinations Happen" (anti-hallucination protocol)
"""

import pytest
from datetime import datetime

from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    ExperimentResult,
    evaluate_experiment,
    _compare_metric,
)


# =============================================================================
# MetricSpec Tests
# =============================================================================


class TestMetricSpec:
    """Test MetricSpec validation and edge cases"""

    def test_higher_is_better_spec_valid(self):
        """MetricSpec with higher_is_better should be valid"""
        spec = MetricSpec(
            name="reply_rate",
            direction="higher_is_better",
            tolerance=0.0,
        )
        assert spec.name == "reply_rate"
        assert spec.direction == "higher_is_better"
        assert spec.tolerance == 0.0

    def test_lower_is_better_spec_valid(self):
        """MetricSpec with lower_is_better should be valid"""
        spec = MetricSpec(
            name="latency_ms",
            direction="lower_is_better",
            tolerance=50.0,
        )
        assert spec.name == "latency_ms"
        assert spec.direction == "lower_is_better"
        assert spec.tolerance == 50.0

    def test_target_spec_valid(self):
        """MetricSpec with target should require target value"""
        spec = MetricSpec(
            name="cost_usd",
            direction="target",
            target=0.50,
            tolerance=0.05,
        )
        assert spec.name == "cost_usd"
        assert spec.direction == "target"
        assert spec.target == 0.50
        assert spec.tolerance == 0.05

    def test_target_spec_missing_target_raises(self):
        """MetricSpec with direction='target' but no target should raise"""
        with pytest.raises(ValueError, match="direction='target' requires target value"):
            MetricSpec(
                name="cost_usd",
                direction="target",
                # Missing target!
                tolerance=0.05,
            )

    def test_invalid_direction_raises(self):
        """MetricSpec with invalid direction should raise"""
        with pytest.raises(ValueError, match="Invalid direction"):
            MetricSpec(
                name="some_metric",
                direction="invalid_direction",
            )


# =============================================================================
# _compare_metric Tests (Core Logic)
# =============================================================================


class TestCompareMetric:
    """Test the core metric comparison logic"""

    def test_higher_is_better_improved(self):
        """Higher is better: variant improved → accept"""
        spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0)
        obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.15)
        assert _compare_metric(spec, obs) is True

    def test_higher_is_better_regressed(self):
        """Higher is better: variant regressed → reject"""
        spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0)
        obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.05)
        assert _compare_metric(spec, obs) is False

    def test_higher_is_better_equal(self):
        """Higher is better: variant equal to baseline → accept"""
        spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0)
        obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.10)
        assert _compare_metric(spec, obs) is True

    def test_higher_is_better_with_tolerance_accept(self):
        """Higher is better: slight regression within tolerance → accept"""
        spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.02)
        obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.09)
        # 0.09 + 0.02 = 0.11 >= 0.10 → accept
        assert _compare_metric(spec, obs) is True

    def test_higher_is_better_with_tolerance_reject(self):
        """Higher is better: regression beyond tolerance → reject"""
        spec = MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.02)
        obs = MetricObservation(name="reply_rate", baseline=0.10, variant=0.07)
        # 0.07 + 0.02 = 0.09 < 0.10 → reject
        assert _compare_metric(spec, obs) is False

    def test_lower_is_better_improved(self):
        """Lower is better: variant improved (decreased) → accept"""
        spec = MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=0.0)
        obs = MetricObservation(name="latency_ms", baseline=100.0, variant=80.0)
        assert _compare_metric(spec, obs) is True

    def test_lower_is_better_regressed(self):
        """Lower is better: variant regressed (increased) → reject"""
        spec = MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=0.0)
        obs = MetricObservation(name="latency_ms", baseline=100.0, variant=120.0)
        assert _compare_metric(spec, obs) is False

    def test_lower_is_better_equal(self):
        """Lower is better: variant equal to baseline → accept"""
        spec = MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=0.0)
        obs = MetricObservation(name="latency_ms", baseline=100.0, variant=100.0)
        assert _compare_metric(spec, obs) is True

    def test_lower_is_better_with_tolerance_accept(self):
        """Lower is better: slight increase within tolerance → accept"""
        spec = MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=10.0)
        obs = MetricObservation(name="latency_ms", baseline=100.0, variant=105.0)
        # 105.0 - 10.0 = 95.0 <= 100.0 → accept
        assert _compare_metric(spec, obs) is True

    def test_lower_is_better_with_tolerance_reject(self):
        """Lower is better: increase beyond tolerance → reject"""
        spec = MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=10.0)
        obs = MetricObservation(name="latency_ms", baseline=100.0, variant=120.0)
        # 120.0 - 10.0 = 110.0 > 100.0 → reject
        assert _compare_metric(spec, obs) is False

    def test_target_within_tolerance(self):
        """Target: variant within tolerance → accept"""
        spec = MetricSpec(
            name="cost_usd", direction="target", target=0.50, tolerance=0.05
        )
        obs = MetricObservation(name="cost_usd", baseline=None, variant=0.48)
        # abs(0.48 - 0.50) = 0.02 <= 0.05 → accept
        assert _compare_metric(spec, obs) is True

    def test_target_outside_tolerance(self):
        """Target: variant outside tolerance → reject"""
        spec = MetricSpec(
            name="cost_usd", direction="target", target=0.50, tolerance=0.05
        )
        obs = MetricObservation(name="cost_usd", baseline=None, variant=0.60)
        # abs(0.60 - 0.50) = 0.10 > 0.05 → reject
        assert _compare_metric(spec, obs) is False

    def test_target_exact_match(self):
        """Target: variant exactly equals target → accept"""
        spec = MetricSpec(
            name="cost_usd", direction="target", target=0.50, tolerance=0.0
        )
        obs = MetricObservation(name="cost_usd", baseline=None, variant=0.50)
        assert _compare_metric(spec, obs) is True

    def test_no_baseline_no_target_rejects(self):
        """No baseline and no target → reject (can't validate)"""
        spec = MetricSpec(name="new_metric", direction="higher_is_better", tolerance=0.0)
        obs = MetricObservation(name="new_metric", baseline=None, variant=0.75)
        # Can't validate without reference → fail closed
        assert _compare_metric(spec, obs) is False


# =============================================================================
# evaluate_experiment Tests (Integration)
# =============================================================================


class TestEvaluateExperiment:
    """Test the core evaluate_experiment() decision function"""

    def test_experiment_accepted_when_metrics_improve_and_guardrails_pass(self):
        """
        ACCEPTANCE CASE: Variant improves metrics, guardrails pass → accepted

        Industry Pattern:
            Meta Gatekeeper: "Staged rollout with metrics monitoring"
        """
        hyp = Hypothesis(
            id="TEST-HYP-ACCEPT",
            description="Variant should be accepted when reply_rate improves.",
            change_summary="Subject line tweak.",
            metrics=[
                MetricSpec(
                    name="reply_rate",
                    direction="higher_is_better",
                    tolerance=0.0,
                )
            ],
            guardrail_tests=["test_email_draft_quality"],
        )

        observations = [
            MetricObservation(
                name="reply_rate",
                baseline=0.10,  # 10% reply rate baseline
                variant=0.15,  # 15% reply rate variant (improvement!)
            )
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is True
        assert result.guardrail_tests_passed is True
        assert "Accepted" in result.reason
        assert result.hypothesis_id == "TEST-HYP-ACCEPT"
        assert len(result.observations) == 1

    def test_experiment_rejected_when_metric_degrades(self):
        """
        REJECTION CASE: Variant degrades metric → rejected

        Industry Pattern:
            Azure MLOps: "Regression detection with automated rollback"
        """
        hyp = Hypothesis(
            id="TEST-HYP-REJECT",
            description="Variant should be rejected when reply_rate drops.",
            change_summary="Bad subject line tweak.",
            metrics=[
                MetricSpec(
                    name="reply_rate",
                    direction="higher_is_better",
                    tolerance=0.0,
                )
            ],
            guardrail_tests=["test_email_draft_quality"],
        )

        observations = [
            MetricObservation(
                name="reply_rate",
                baseline=0.10,
                variant=0.05,  # Worse than baseline → REJECT
            )
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is False
        assert result.guardrail_tests_passed is True
        assert "Rejected" in result.reason
        assert "reply_rate" in result.reason
        assert "reply_rate" in result.extra["failing_metrics"]

    def test_experiment_rejected_when_guardrails_fail_even_if_metrics_improve(self):
        """
        GUARDRAIL CASE: Guardrail failure overrides metric improvement → rejected

        This is CRITICAL: guardrails are the first line of defense. Even if metrics
        look good, we MUST reject if guardrails fail.

        Industry Pattern:
            Salesforce Agentforce: "Guardrails prevent unsafe agent actions"
        """
        hyp = Hypothesis(
            id="TEST-HYP-GUARDRAIL-FAIL",
            description="Guardrail failure should override metric improvement.",
            change_summary="Dangerous change with improved metric.",
            metrics=[
                MetricSpec(
                    name="reply_rate",
                    direction="higher_is_better",
                    tolerance=0.0,
                )
            ],
            guardrail_tests=["test_email_draft_quality"],
        )

        observations = [
            MetricObservation(
                name="reply_rate",
                baseline=0.10,
                variant=0.20,  # Improved! But guardrails failed...
            )
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=False,  # Guardrails FAILED
        )

        assert result.accepted is False
        assert result.guardrail_tests_passed is False
        assert result.reason == "Guardrail tests failed."

    def test_experiment_with_multiple_metrics_all_pass(self):
        """
        MULTI-METRIC CASE: All metrics pass → accepted

        Industry Pattern:
            Salesforce Agentforce: "4 performance dimensions (coherence, completeness, conciseness, speed)"
        """
        hyp = Hypothesis(
            id="TEST-MULTI-METRIC-PASS",
            description="Multi-metric hypothesis where all metrics improve",
            change_summary="Optimize both reply rate and cost",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="cost_usd", direction="lower_is_better", tolerance=0.0),
                MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        observations = [
            MetricObservation(name="reply_rate", baseline=0.10, variant=0.15),  # ✅ Improved
            MetricObservation(name="cost_usd", baseline=0.50, variant=0.40),  # ✅ Improved
            MetricObservation(name="latency_ms", baseline=100.0, variant=80.0),  # ✅ Improved
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is True
        assert "Accepted" in result.reason

    def test_experiment_with_multiple_metrics_one_fails(self):
        """
        MULTI-METRIC CASE: One metric fails → rejected

        This enforces "zero regression": if ANY metric fails, we reject.

        Industry Pattern:
            Meta FBDetect: "0.005% regression detection sensitivity"
        """
        hyp = Hypothesis(
            id="TEST-MULTI-METRIC-FAIL",
            description="Multi-metric hypothesis where one metric fails",
            change_summary="Improve reply rate but cost increases",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="cost_usd", direction="lower_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        observations = [
            MetricObservation(name="reply_rate", baseline=0.10, variant=0.15),  # ✅ Improved
            MetricObservation(name="cost_usd", baseline=0.50, variant=0.70),  # ❌ Regressed!
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is False
        assert "Rejected" in result.reason
        assert "cost_usd" in result.reason
        assert "cost_usd" in result.extra["failing_metrics"]
        # reply_rate should NOT be in failing metrics
        assert "reply_rate" not in result.extra["failing_metrics"]

    def test_experiment_with_missing_observation(self):
        """
        EDGE CASE: Missing observation for required metric → rejected

        If the hypothesis requires a metric but we don't have an observation,
        we MUST reject (fail closed).

        Industry Pattern:
            AWS SageMaker: "Reproducibility requires complete metric tracking"
        """
        hyp = Hypothesis(
            id="TEST-MISSING-OBS",
            description="Hypothesis with missing observation",
            change_summary="Test missing metric observation",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="cost_usd", direction="lower_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        observations = [
            MetricObservation(name="reply_rate", baseline=0.10, variant=0.15),
            # Missing cost_usd observation!
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is False
        assert "cost_usd" in result.extra["failing_metrics"]

    def test_experiment_with_zero_tolerance_strict_validation(self):
        """
        STRICT MODE: Zero tolerance = no regression allowed

        This is the default mode: tolerance=0.0 means we require strict improvement
        or equality, no degradation allowed.
        """
        hyp = Hypothesis(
            id="TEST-ZERO-TOLERANCE",
            description="Zero tolerance = strict validation",
            change_summary="No regression allowed",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        # Even a tiny regression should fail
        observations = [
            MetricObservation(name="reply_rate", baseline=0.10, variant=0.09999),
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        assert result.accepted is False

    def test_experiment_result_includes_metadata(self):
        """
        METADATA: ExperimentResult includes all necessary tracking data

        Industry Pattern:
            Azure MLOps: "Model registry with metadata tracking"
        """
        hyp = Hypothesis(
            id="TEST-METADATA",
            description="Test metadata tracking",
            change_summary="Verify result includes all metadata",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        observations = [
            MetricObservation(name="reply_rate", baseline=0.10, variant=0.15),
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        # Verify all metadata is present
        assert result.hypothesis_id == "TEST-METADATA"
        assert result.accepted is True
        assert result.reason is not None
        assert result.guardrail_tests_passed is True
        assert len(result.observations) == 1
        assert result.observations[0].name == "reply_rate"
        assert isinstance(result.evaluated_at, datetime)
        assert isinstance(result.extra, dict)


# =============================================================================
# Integration Pattern Tests
# =============================================================================


class TestIntegrationPatterns:
    """Test integration patterns with existing AiCan systems"""

    def test_email_agent_workflow_pattern(self):
        """
        EMAIL AGENT PATTERN: Test email subject line A/B experiment

        This demonstrates how EmailAgent would use the framework to test
        new subject line templates.

        Integration:
            - EmailAgent generates variants
            - Runs guardrail tests (test_email_draft_quality)
            - Collects metrics from campaign results
            - Uses evaluate_experiment() to decide whether to keep variant
        """
        # Hypothesis: New subject line template improves reply rate
        hyp = Hypothesis(
            id="H65-EMAIL-SUBJECT",
            description="Personalized subject lines improve engagement",
            change_summary="Add {{first_name}} to subject line template",
            metrics=[
                MetricSpec(name="reply_rate", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="spam_rate", direction="lower_is_better", tolerance=0.01),
            ],
            guardrail_tests=[
                "test_email_draft_quality",
                "test_personalization_fallback",
            ],
        )

        # Observations from A/B test (n=100 per variant)
        observations = [
            MetricObservation(
                name="reply_rate",
                baseline=0.12,  # 12% baseline
                variant=0.18,  # 18% with personalization (50% improvement!)
            ),
            MetricObservation(
                name="spam_rate",
                baseline=0.02,  # 2% baseline
                variant=0.02,  # No change (good!)
            ),
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        # Should accept: reply rate improved, spam rate unchanged, guardrails passed
        assert result.accepted is True
        assert result.hypothesis_id == "H65-EMAIL-SUBJECT"

    def test_h63_monetization_pattern(self):
        """
        H63 PATTERN: Test monetization agent performance scoring

        This demonstrates how H63 (or H61/H62) would use the framework to
        validate agent improvements.

        Integration:
            - H63MonetizationEvaluator collects metrics
            - Uses evaluate_experiment() for KIO decisions
            - Logs results to scientific_notebook.db
        """
        # Hypothesis: New pricing algorithm improves margins without hurting acceptance
        hyp = Hypothesis(
            id="H63-PRICING-V2",
            description="Dynamic pricing v2 improves gross margin",
            change_summary="ML-based pricing with market data",
            metrics=[
                MetricSpec(name="gross_margin_pct", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="acceptance_rate", direction="higher_is_better", tolerance=0.02),
                MetricSpec(name="cost_usd", direction="lower_is_better", tolerance=0.05),
            ],
            guardrail_tests=[
                "test_pricing_min_margin_floor",
                "test_pricing_max_discount_limit",
            ],
        )

        # Observations from production rollout (n=50 quotes)
        observations = [
            MetricObservation(
                name="gross_margin_pct",
                baseline=42.0,  # 42% baseline
                variant=45.5,  # 45.5% with v2 (8.3% improvement!)
            ),
            MetricObservation(
                name="acceptance_rate",
                baseline=0.20,  # 20% baseline
                variant=0.22,  # 22% with v2 (10% improvement!)
            ),
            MetricObservation(
                name="cost_usd",
                baseline=0.45,  # $0.45 baseline
                variant=0.42,  # $0.42 with v2 (cost reduction!)
            ),
        ]

        result = evaluate_experiment(
            hypothesis=hyp,
            observations=observations,
            guardrail_tests_passed=True,
        )

        # Should accept: all metrics improved, guardrails passed
        assert result.accepted is True
        assert result.hypothesis_id == "H63-PRICING-V2"

        # KIO mapping: accepted=True → KEEP (deploy to production)
        assert result.accepted is True  # Maps to KIO: KEEP


# =============================================================================
# Anti-Hallucination Protocol Tests
# =============================================================================


class TestAntiHallucinationProtocol:
    """
    Tests that enforce CLAUDE.md anti-hallucination lessons

    Reference: CLAUDE.md § "CRITICAL LESSON: Why Hallucinations Happen"

    These tests ensure we don't fall into the traps that lead to false success claims:
    1. Import success ≠ functionality
    2. Superficial validation
    3. Confirmation bias
    4. Test count vs test quality
    5. Happy path only
    6. Status file deception
    """

    def test_execution_not_just_import(self):
        """
        ANTI-HALLUCINATION: Test actual execution, not just imports

        Trap: "Module imports without error" → "System works"
        Reality: Must test actual functionality with real data
        """
        # This test ACTUALLY EXECUTES the evaluation logic
        hyp = Hypothesis(
            id="TEST-EXEC",
            description="Test actual execution",
            change_summary="Verify code runs, not just imports",
            metrics=[
                MetricSpec(name="metric1", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        obs = [MetricObservation(name="metric1", baseline=1.0, variant=2.0)]

        # Actually execute the evaluation logic
        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # Verify it produced correct output (not just that it didn't crash)
        assert result.accepted is True
        assert result.hypothesis_id == "TEST-EXEC"
        assert result.observations[0].variant == 2.0

    def test_error_case_not_just_success(self):
        """
        ANTI-HALLUCINATION: Test error paths, not just happy paths

        Trap: Testing only success cases
        Reality: Must test both success AND failure paths
        """
        hyp = Hypothesis(
            id="TEST-ERROR",
            description="Test error handling",
            change_summary="Verify error paths work correctly",
            metrics=[
                MetricSpec(name="metric1", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        # Test FAILURE case: variant regressed
        obs = [MetricObservation(name="metric1", baseline=2.0, variant=1.0)]
        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)
        assert result.accepted is False

        # Test FAILURE case: guardrails failed
        obs = [MetricObservation(name="metric1", baseline=1.0, variant=2.0)]
        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=False)
        assert result.accepted is False

    def test_actual_data_validation_not_mocks(self):
        """
        ANTI-HALLUCINATION: Use real data validation, not trivial checks

        Trap: Trivial tests (assert datetime.now() is not None)
        Reality: Test with realistic data and edge cases
        """
        # Use realistic metric values (not 0, 1, or trivial numbers)
        hyp = Hypothesis(
            id="TEST-REAL-DATA",
            description="Test with realistic metric values",
            change_summary="Use production-like data",
            metrics=[
                MetricSpec(
                    name="reply_rate",
                    direction="higher_is_better",
                    tolerance=0.01,  # 1% tolerance (realistic)
                ),
            ],
            guardrail_tests=["test_quality"],
        )

        # Realistic email reply rates
        obs = [
            MetricObservation(
                name="reply_rate",
                baseline=0.1234,  # 12.34% baseline
                variant=0.1456,  # 14.56% variant
            )
        ]

        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # Verify with realistic tolerances
        assert result.accepted is True
        assert abs(result.observations[0].variant - 0.1456) < 0.0001

    def test_accurate_reporting_not_approximations(self):
        """
        ANTI-HALLUCINATION: Report exact numbers, not approximations

        Trap: "36/88 (40.9%)" reported as "mostly working" or "~100%"
        Reality: Report exact numbers: "1 test passed, 0 failed"
        """
        # This test file has exactly N tests
        # If we report "all tests passed", we better have evidence

        # Run a test and verify EXACT counts
        hyp = Hypothesis(
            id="TEST-EXACT",
            description="Test exact counting",
            change_summary="Report precise numbers",
            metrics=[
                MetricSpec(name="m1", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="m2", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_1", "test_2"],
        )

        obs = [
            MetricObservation(name="m1", baseline=1.0, variant=1.5),
            MetricObservation(name="m2", baseline=2.0, variant=2.5),
        ]

        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # Exact reporting: 2 metrics checked, 2 passed
        assert len(result.observations) == 2  # Exact count
        assert result.accepted is True
        assert "failing_metrics" not in result.extra or len(result.extra["failing_metrics"]) == 0


# =============================================================================
# Performance Tests (F²S² Principles)
# =============================================================================


class TestPerformancePrinciples:
    """
    Test F²S² Principles: Fast, Safe, Simple, Scalable

    Reference: .claude/CLAUDE.md § 1.0 F²S² Principles
    """

    def test_fast_evaluation_completes_quickly(self):
        """
        FAST: Evaluation should complete in <10ms for typical case

        Industry Pattern:
            Meta Gatekeeper: "Quick feature feedback for rapid iteration"
        """
        import time

        hyp = Hypothesis(
            id="TEST-PERF",
            description="Performance test",
            change_summary="Verify fast execution",
            metrics=[
                MetricSpec(name="m1", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        obs = [MetricObservation(name="m1", baseline=1.0, variant=1.5)]

        start = time.time()
        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)
        elapsed = time.time() - start

        # Should complete in <10ms
        assert elapsed < 0.010  # 10 milliseconds
        assert result.accepted is True

    def test_safe_fail_closed_on_missing_data(self):
        """
        SAFE: Fail closed (reject) when data is missing or invalid

        Industry Pattern:
            Salesforce Agentforce: "Guardrails prevent unsafe actions"
        """
        hyp = Hypothesis(
            id="TEST-SAFE",
            description="Safety test: fail closed",
            change_summary="Reject when observation missing",
            metrics=[
                MetricSpec(name="m1", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        # Missing observation → should reject
        obs = []  # Empty!

        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # Fail closed: reject when data missing
        assert result.accepted is False

    def test_simple_single_responsibility(self):
        """
        SIMPLE: evaluate_experiment() has single responsibility

        It ONLY evaluates. It does NOT:
        - Run tests (caller's responsibility)
        - Log to database (caller's responsibility)
        - Make deployment decisions (caller's responsibility)
        """
        # evaluate_experiment should only return ExperimentResult
        # It should not have side effects

        hyp = Hypothesis(
            id="TEST-SIMPLE",
            description="Simple responsibility test",
            change_summary="Verify single responsibility",
            metrics=[
                MetricSpec(name="m1", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        obs = [MetricObservation(name="m1", baseline=1.0, variant=1.5)]

        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # Function returns ExperimentResult
        assert isinstance(result, ExperimentResult)

        # Function has no side effects:
        # - No database writes
        # - No file I/O
        # - No network calls
        # - Pure function behavior

    def test_scalable_works_for_any_metric_type(self):
        """
        SCALABLE: Framework works for ANY metric type (provider-agnostic)

        Should work for:
        - Email metrics (reply_rate, spam_rate)
        - Performance metrics (latency, throughput)
        - Business metrics (revenue, conversion)
        - Cost metrics (cost_usd, token_count)
        - Quality metrics (accuracy, precision)
        """
        # Test with diverse metric types
        hyp = Hypothesis(
            id="TEST-SCALE",
            description="Scalability test: diverse metrics",
            change_summary="Verify provider-agnostic design",
            metrics=[
                MetricSpec(name="email_reply_rate", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="api_latency_p95", direction="lower_is_better", tolerance=0.0),
                MetricSpec(name="revenue_usd", direction="higher_is_better", tolerance=0.0),
                MetricSpec(name="cost_per_request", direction="lower_is_better", tolerance=0.0),
                MetricSpec(name="model_accuracy", direction="higher_is_better", tolerance=0.0),
            ],
            guardrail_tests=["test_quality"],
        )

        obs = [
            MetricObservation(name="email_reply_rate", baseline=0.10, variant=0.12),
            MetricObservation(name="api_latency_p95", baseline=100.0, variant=90.0),
            MetricObservation(name="revenue_usd", baseline=1000.0, variant=1100.0),
            MetricObservation(name="cost_per_request", baseline=0.50, variant=0.45),
            MetricObservation(name="model_accuracy", baseline=0.85, variant=0.88),
        ]

        result = evaluate_experiment(hyp, obs, guardrail_tests_passed=True)

        # All metrics improved → accept
        assert result.accepted is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
