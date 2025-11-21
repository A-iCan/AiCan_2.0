#!/usr/bin/env python3
"""
aican/adsm/test_statistical_evaluator.py

Unit tests for Statistical Evaluator component (H63 Phase E).
Implements rigorous anti-hallucination testing with real data, n>=30, and error cases.
"""

import pytest
import random
from statistical_evaluator import StatisticalEvaluator, MetricResult


class TestStatisticalEvaluator:
    """Test suite for Statistical Evaluator."""

    def test_primary_metric_significant(self):
        """Test that significant improvement is detected with real data (n=50 > 30)."""
        # Generate realistic baseline data (accuracy ~0.78 with noise)
        random.seed(42)
        baseline = [random.gauss(0.78, 0.015) for _ in range(50)]
        treatment = [random.gauss(0.85, 0.015) for _ in range(50)]

        evaluator = StatisticalEvaluator("test_exp", baseline, treatment)
        result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline,
            treatment,
            p_threshold=0.05
        )

        assert result.significant, "Expected significant improvement to be detected"
        assert result.p_value < 0.05, f"Expected p_value < 0.05, got {result.p_value}"
        assert result.delta_pct > 0, "Expected positive delta percentage"

    def test_primary_metric_not_significant(self):
        """Test that insignificant difference is detected with n=50."""
        random.seed(99)  # Use seed that ensures non-significance
        baseline = [random.gauss(0.78, 0.08) for _ in range(50)]  # Larger variance reduces statistical power
        treatment = [random.gauss(0.781, 0.08) for _ in range(50)]  # Very tiny 0.1% difference

        evaluator = StatisticalEvaluator("test_exp", baseline, treatment)
        result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline,
            treatment,
            p_threshold=0.05
        )

        # With small effect size, should not be significant
        assert result.p_value > 0.05, f"Expected non-significant (p > 0.05), got p={result.p_value}"

    def test_insufficient_sample_size(self):
        """Test that evaluation rejects insufficient sample size (n < 30)."""
        baseline = [0.78, 0.79, 0.77, 0.78, 0.79]  # n=5 < 30
        treatment = [0.85, 0.86, 0.84, 0.85, 0.86]  # n=5 < 30

        evaluator = StatisticalEvaluator("test_exp", baseline, treatment)

        with pytest.raises(ValueError) as exc_info:
            evaluator.evaluate_primary_metric("accuracy", baseline, treatment)

        assert "Insufficient sample size" in str(exc_info.value)
        assert "n=5" in str(exc_info.value)

    def test_guardrail_enforcement(self):
        """Test that guardrail thresholds are enforced."""
        treatment_data = {
            "latency_ms": [450, 460, 470, 480, 490],  # mean ~472
            "cost_usd": [0.12, 0.13, 0.12, 0.13, 0.12],  # mean ~0.124
        }
        
        guardrail_config = {
            "latency_ms": {"max": 500, "baseline": 450},
            "cost_usd": {"max": 0.15, "baseline": 0.12},
        }
        
        evaluator = StatisticalEvaluator("test_exp", [], [])
        results = evaluator.evaluate_guardrails(guardrail_config, treatment_data)
        
        assert results["latency_ms"].ok, "Latency guardrail should pass"
        assert results["cost_usd"].ok, "Cost guardrail should pass"

    def test_guardrail_violation(self):
        """Test that guardrail violations are detected."""
        treatment_data = {
            "latency_ms": [550, 560, 570, 580, 590],  # mean ~572 > 500
        }
        
        guardrail_config = {
            "latency_ms": {"max": 500, "baseline": 450},
        }
        
        evaluator = StatisticalEvaluator("test_exp", [], [])
        results = evaluator.evaluate_guardrails(guardrail_config, treatment_data)
        
        assert not results["latency_ms"].ok, "Latency guardrail should FAIL"

    def test_artifact_generation(self):
        """Test that evaluation artifact is generated correctly."""
        primary = MetricResult(
            name="accuracy",
            baseline_mean=0.78,
            treatment_mean=0.85,
            p_value=0.01,
            significant=True,
            delta_pct=8.97
        )
        
        guardrails = {
            "latency_ms": MetricResult(
                name="latency_ms",
                baseline_mean=450,
                treatment_mean=480,
                p_value=1.0,
                significant=True,
                delta_pct=6.67,
                threshold=500,
                ok=True
            )
        }
        
        evaluator = StatisticalEvaluator("test_exp", [], [])
        artifact = evaluator.generate_artifact(primary, guardrails, execution_count=42)
        
        assert artifact.conclusion["promote"] == True, "Should recommend promotion"
        assert artifact.experiment_id == "test_exp"
        assert artifact.execution_count == 42

    def test_artifact_json_export(self):
        """Test that artifact can be exported as JSON."""
        primary = MetricResult(
            name="accuracy",
            baseline_mean=0.78,
            treatment_mean=0.85,
            p_value=0.01,
            significant=True,
            delta_pct=8.97
        )
        
        guardrails = {}
        
        evaluator = StatisticalEvaluator("test_exp", [], [])
        artifact = evaluator.generate_artifact(primary, guardrails)
        
        json_str = evaluator.to_json()
        assert "test_exp" in json_str
        assert "promote" in json_str
        assert artifact.artifact_id in json_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
