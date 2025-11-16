#!/usr/bin/env python3
"""
aican/adsm/test_e2e_integration.py

End-to-end integration tests for H63 Phase E components.
Tests the full flow: StatisticalEvaluator → EvaluationArtifact → Artifact Storage.
"""

import pytest
import json
import random
from datetime import datetime
from statistical_evaluator import StatisticalEvaluator, MetricResult, EvaluationArtifact
from bigquery_artifact_store import BigQueryArtifactStore


class TestE2EIntegration:
    """End-to-end integration tests for ADSM Phase E workflow."""

    def test_full_evaluation_workflow(self):
        """Test complete evaluation workflow: measure → evaluate → artifact → store."""
        # PHASE 1: Measurement (simulate experiment data)
        random.seed(100)
        baseline_metrics = [random.gauss(0.78, 0.015) for _ in range(50)]
        treatment_metrics = [random.gauss(0.85, 0.015) for _ in range(50)]

        # PHASE 2: Evaluation (Statistical Evaluator)
        evaluator = StatisticalEvaluator("H63_001", baseline_metrics, treatment_metrics)

        primary_result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline_metrics,
            treatment_metrics,
            p_threshold=0.05
        )

        assert primary_result.significant, "Primary metric should be significant"
        assert primary_result.p_value < 0.05
        assert primary_result.baseline_mean > 0
        assert primary_result.treatment_mean > 0

        # PHASE 3: Guardrail validation
        guardrail_config = {
            "latency_ms": {"max": 500, "baseline": 450},
            "cost_usd": {"max": 0.20, "baseline": 0.15},
        }

        treatment_guardrail_data = {
            "latency_ms": [460, 470, 480, 475, 465] * 10,  # n=50, mean~474
            "cost_usd": [0.14, 0.15, 0.16, 0.15, 0.14] * 10,  # n=50, mean~0.148
        }

        guardrail_results = evaluator.evaluate_guardrails(
            guardrail_config,
            treatment_guardrail_data
        )

        assert guardrail_results["latency_ms"].ok, "Latency guardrail should pass"
        assert guardrail_results["cost_usd"].ok, "Cost guardrail should pass"

        # PHASE 4: Artifact generation
        artifact = evaluator.generate_artifact(
            primary_result,
            guardrail_results,
            execution_count=42
        )

        assert artifact.experiment_id == "H63_001"
        assert artifact.execution_count == 42
        assert artifact.conclusion["promote"] == True, "Should promote when primary metric significant AND guardrails OK"
        assert "reason" in artifact.conclusion

        # PHASE 5: Artifact serialization (what gets stored)
        artifact_json = evaluator.to_json()
        artifact_dict = json.loads(artifact_json)

        assert artifact_dict["experiment_id"] == "H63_001"
        assert artifact_dict["execution_count"] == 42
        assert artifact_dict["conclusion"]["promote"] == True
        assert artifact_dict["primary_metric"]["name"] == "accuracy"
        assert "guardrails" in artifact_dict
        assert len(artifact_dict["guardrails"]) == 2

        # PHASE 6: Validation that artifact is JSON-serializable (required for BigQuery)
        required_fields = ["artifact_id", "experiment_id", "execution_count", "primary_metric", "conclusion"]
        for field in required_fields:
            assert field in artifact_dict, f"Missing required field: {field}"

    def test_failed_primary_metric_blocks_promotion(self):
        """Test that failed primary metric prevents promotion."""
        random.seed(101)
        baseline = [random.gauss(0.78, 0.015) for _ in range(50)]
        treatment = [random.gauss(0.785, 0.015) for _ in range(50)]  # No significant difference

        evaluator = StatisticalEvaluator("H63_002", baseline, treatment)

        primary_result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline,
            treatment,
            p_threshold=0.05
        )

        assert not primary_result.significant, "No improvement detected"

        guardrail_results = {
            "latency_ms": MetricResult(
                name="latency_ms",
                baseline_mean=450,
                treatment_mean=475,
                p_value=1.0,
                significant=True,
                delta_pct=5.56,
                threshold=500,
                ok=True
            )
        }

        artifact = evaluator.generate_artifact(primary_result, guardrail_results)

        assert artifact.conclusion["promote"] == False, "Should NOT promote when primary metric not significant"

    def test_failed_guardrail_blocks_promotion(self):
        """Test that failed guardrail prevents promotion."""
        random.seed(102)
        baseline = [random.gauss(0.78, 0.015) for _ in range(50)]
        treatment = [random.gauss(0.85, 0.015) for _ in range(50)]

        evaluator = StatisticalEvaluator("H63_003", baseline, treatment)

        primary_result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline,
            treatment,
            p_threshold=0.05
        )

        assert primary_result.significant, "Primary metric should be significant"

        # Guardrail FAILS: latency too high
        guardrail_results = {
            "latency_ms": MetricResult(
                name="latency_ms",
                baseline_mean=450,
                treatment_mean=550,  # EXCEEDS threshold of 500
                p_value=1.0,
                significant=True,
                delta_pct=22.22,
                threshold=500,
                ok=False  # FAILED
            )
        }

        artifact = evaluator.generate_artifact(primary_result, guardrail_results)

        assert artifact.conclusion["promote"] == False, "Should NOT promote when guardrail violated"

    def test_artifact_validation_rejects_missing_fields(self):
        """Test that BigQuery store rejects artifacts with missing fields."""
        store = BigQueryArtifactStore("test-project")

        incomplete_artifact = {
            "experiment_id": "H63_004",
            # Missing: artifact_id, execution_count, primary_metric, conclusion
        }

        with pytest.raises(ValueError) as exc_info:
            store.store_artifact(incomplete_artifact)

        assert "Missing required field" in str(exc_info.value)

    def test_artifact_validation_rejects_invalid_json(self):
        """Test that BigQuery store rejects non-JSON-serializable artifacts."""
        store = BigQueryArtifactStore("test-project")

        # Create an artifact with a truly non-serializable object (function)
        # Note: float('inf') is accepted by json.dumps() as Infinity, so we use a function
        invalid_artifact = {
            "artifact_id": "test123",
            "experiment_id": "H63_005",
            "execution_count": 42,
            "primary_metric": {"name": "accuracy", "value": lambda x: x},  # Non-serializable
            "conclusion": {"promote": True}
        }

        with pytest.raises(ValueError) as exc_info:
            store.store_artifact(invalid_artifact)

        assert "not JSON serializable" in str(exc_info.value)

    def test_sample_size_validation_boundary(self):
        """Test sample size validation at boundary (n=29 vs n=30)."""
        evaluator = StatisticalEvaluator("test", [], [])

        # n=29 should FAIL
        with pytest.raises(ValueError):
            evaluator.evaluate_primary_metric(
                "accuracy",
                [0.5] * 29,
                [0.6] * 29
            )

        # n=30 should PASS (if distributions allow)
        random.seed(103)
        baseline = [random.gauss(0.78, 0.015) for _ in range(30)]
        treatment = [random.gauss(0.85, 0.015) for _ in range(30)]

        result = evaluator.evaluate_primary_metric(
            "accuracy",
            baseline,
            treatment
        )

        assert result is not None, "n=30 should be valid"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
