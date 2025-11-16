"""
Unit tests for aican.experimentation.scientific_method

Tests the H0M + KIO framework:
- Decision computation (NNP scoring)
- Experiment result recording (idempotency)
- Registry operations (load/update)
"""

import json
import os
import pytest
import tempfile
from pathlib import Path

from aican.experimentation.scientific_method import (
    Decision,
    MetricsSnapshot,
    ExperimentResult,
    compute_decision,
    record_experiment_result,
    load_experiment_registry,
)


class TestDecisionComputation:
    """Test compute_decision function with various NNP scores."""

    def test_keep_decision_high_nnp_low_risk(self):
        """High NNP (≥0.70) and low risk (≤0.5) should yield KEEP."""
        decision = compute_decision(
            utility=0.9,
            implementation=0.85,
            maintainability=0.9,
            standards=1.0,
            risk=0.2
        )
        assert decision == Decision.KEEP

    def test_keep_boundary_case(self):
        """NNP exactly 0.70 with risk 0.5 should yield KEEP."""
        decision = compute_decision(
            utility=0.70,
            implementation=0.70,
            maintainability=0.70,
            standards=0.70,
            risk=0.5
        )
        # With arithmetic mean: (0.70 + 0.70 + 0.70 + 0.70) / 4 = 0.70
        assert decision == Decision.KEEP

    def test_integrate_decision_mid_nnp(self):
        """NNP between 0.40-0.69 should yield INTEGRATE."""
        decision = compute_decision(
            utility=0.55,
            implementation=0.50,
            maintainability=0.55,
            standards=0.50,
            risk=0.6
        )
        # Arithmetic mean: (0.55 + 0.50 + 0.55 + 0.50) / 4 = 0.525
        assert decision == Decision.INTEGRATE

    def test_omit_decision_low_nnp(self):
        """NNP < 0.40 should yield OMIT."""
        decision = compute_decision(
            utility=0.3,
            implementation=0.3,
            maintainability=0.3,
            standards=0.3,
            risk=0.8
        )
        assert decision == Decision.OMIT

    def test_high_risk_prevents_keep(self):
        """High risk (>0.5) should prevent KEEP even with high NNP."""
        # Even with high scores, risk > 0.5 should not give KEEP
        decision = compute_decision(
            utility=0.95,
            implementation=0.95,
            maintainability=0.95,
            standards=0.95,
            risk=0.7  # High risk
        )
        # NNP = (0.95 + 0.95 + 0.95 + 0.95) / 4 = 0.95
        # Despite high NNP, risk > 0.5 should prevent KEEP
        assert decision == Decision.INTEGRATE  # Not KEEP due to high risk

    def test_invalid_inputs_raise_errors(self):
        """Values outside [0, 1] should raise ValueError."""
        with pytest.raises(ValueError, match="utility must be between"):
            compute_decision(1.5, 0.5, 0.5, 0.5, 0.5)

        with pytest.raises(ValueError, match="risk must be between"):
            compute_decision(0.5, 0.5, 0.5, 0.5, -0.1)


class TestMetricsSnapshot:
    """Test MetricsSnapshot dataclass."""

    def test_to_dict(self):
        """MetricsSnapshot should convert to dict."""
        snapshot = MetricsSnapshot(
            before={"latency_ms": None, "errors": None},
            after={"latency_ms": 350, "errors": 0}
        )
        result = snapshot.to_dict()
        assert result["before"] == {"latency_ms": None, "errors": None}
        assert result["after"] == {"latency_ms": 350, "errors": 0}

    def test_from_dict(self):
        """MetricsSnapshot should create from dict."""
        data = {
            "before": {"count": 10},
            "after": {"count": 20}
        }
        snapshot = MetricsSnapshot.from_dict(data)
        assert snapshot.before == {"count": 10}
        assert snapshot.after == {"count": 20}


class TestExperimentResult:
    """Test ExperimentResult dataclass."""

    def test_to_dict_conversion(self):
        """ExperimentResult should convert to dict with proper enum handling."""
        result = ExperimentResult(
            experiment_id="H1-E1",
            hypothesis="Test hypothesis",
            owner="CG",
            scope="DevAge",
            metrics=MetricsSnapshot(
                before={"value": 0},
                after={"value": 100}
            ),
            n=30,
            p_value=0.03,
            risk="low",
            decision=Decision.KEEP,
            result="accepted",
            notes="Test notes"
        )

        data = result.to_dict()
        assert data["experiment_id"] == "H1-E1"
        assert data["decision"] == "KEEP"  # Enum converted to string
        assert isinstance(data["metrics"], dict)

    def test_from_dict_conversion(self):
        """ExperimentResult should create from dict with proper enum handling."""
        data = {
            "experiment_id": "H1-E1",
            "hypothesis": "Test",
            "owner": "CG",
            "scope": "DevAge",
            "metrics": {
                "before": {"x": 1},
                "after": {"x": 2}
            },
            "n": 30,
            "p_value": 0.05,
            "risk": "low",
            "decision": "INTEGRATE",
            "result": "accepted",
            "notes": "Notes"
        }

        result = ExperimentResult.from_dict(data)
        assert result.decision == Decision.INTEGRATE
        assert isinstance(result.metrics, MetricsSnapshot)


class TestExperimentRegistry:
    """Test experiment registry operations."""

    def test_load_experiment_registry_success(self):
        """Should load valid registry."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump({
                "schema": "aican.experiments.v1",
                "experiments": []
            }, f)
            temp_path = f.name

        try:
            registry = load_experiment_registry(temp_path)
            assert registry["schema"] == "aican.experiments.v1"
            assert registry["experiments"] == []
        finally:
            os.unlink(temp_path)

    def test_load_experiment_registry_not_found(self):
        """Should raise FileNotFoundError if registry doesn't exist."""
        with pytest.raises(FileNotFoundError):
            load_experiment_registry("/nonexistent/path/registry.json")

    def test_load_experiment_registry_invalid_schema(self):
        """Should raise ValueError if schema is invalid."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump({
                "schema": "wrong-schema",
                "experiments": []
            }, f)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Invalid registry schema"):
                load_experiment_registry(temp_path)
        finally:
            os.unlink(temp_path)

    def test_record_experiment_result_new_experiment(self):
        """Should add new experiment to registry."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump({
                "schema": "aican.experiments.v1",
                "experiments": []
            }, f)
            temp_path = f.name

        try:
            result = ExperimentResult(
                experiment_id="H1-E1",
                hypothesis="Test hypothesis",
                owner="CG",
                scope="DevAge",
                metrics=MetricsSnapshot(before={}, after={"x": 1}),
                n=30,
                p_value=0.03,
                risk="low",
                decision=Decision.KEEP,
                result="accepted",
                notes="Notes"
            )

            record_experiment_result(result, temp_path)

            # Verify it was added
            registry = load_experiment_registry(temp_path)
            assert len(registry["experiments"]) == 1
            assert registry["experiments"][0]["experiment_id"] == "H1-E1"
        finally:
            os.unlink(temp_path)

    def test_record_experiment_result_idempotent_update(self):
        """Should update existing experiment (idempotent)."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            json.dump({
                "schema": "aican.experiments.v1",
                "experiments": [
                    {
                        "experiment_id": "H1-E1",
                        "hypothesis": "Old hypothesis",
                        "owner": "CG",
                        "scope": "DevAge",
                        "metrics": {"before": {}, "after": {}},
                        "n": 10,
                        "risk": "medium",
                        "decision": "INTEGRATE",
                        "result": "inconclusive",
                        "notes": "Old notes"
                    }
                ]
            }, f)
            temp_path = f.name

        try:
            # Update with same experiment_id
            result = ExperimentResult(
                experiment_id="H1-E1",
                hypothesis="Updated hypothesis",
                owner="CG",
                scope="DevAge",
                metrics=MetricsSnapshot(before={}, after={"x": 100}),
                n=30,
                p_value=0.01,
                risk="low",
                decision=Decision.KEEP,
                result="accepted",
                notes="Updated notes"
            )

            record_experiment_result(result, temp_path)

            # Verify it was updated, not duplicated
            registry = load_experiment_registry(temp_path)
            assert len(registry["experiments"]) == 1
            assert registry["experiments"][0]["hypothesis"] == "Updated hypothesis"
            assert registry["experiments"][0]["n"] == 30
            assert registry["experiments"][0]["decision"] == "KEEP"
        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
