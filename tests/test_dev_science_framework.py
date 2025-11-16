"""
Guardrail tests for the [A]iCan Dev Scientific Method framework.

These tests ensure:
- Hypotheses can be registered and retrieved
- Experiments can be run via run_experiment
- Guardrail evaluation behaves as expected
- Experiment runs are logged in a JSONL file (using a temp path in tests)
"""

from __future__ import annotations

import json
from pathlib import Path

from aican.dev_science.hypothesis import Hypothesis, MetricSpec, ExperimentResult, evaluate_guardrail
from aican.dev_science.registry import register_hypothesis, get_hypothesis
from aican.dev_science.logger import DevScienceLogger
from aican.dev_science.runner import run_experiment


def test_hypothesis_registration_and_retrieval():
    h = Hypothesis(
        id="H_TEST",
        name="Test Hypothesis",
        description="Ensure registry works.",
        owner="pytest",
        metrics=[
            MetricSpec(name="dummy_metric", direction="lower_is_better", target=1.0)
        ],
        guardrail_metric="dummy_metric",
        guardrail_threshold=1.0,
        guardrail_direction="lower_is_better",
    )
    register_hypothesis(h)

    fetched = get_hypothesis("H_TEST")
    assert fetched.id == "H_TEST"
    assert fetched.guardrail_metric == "dummy_metric"


def test_evaluate_guardrail_lower_is_better():
    h = Hypothesis(
        id="H_LOW",
        name="Lower is better",
        description="Check lower_is_better guardrail.",
        owner="pytest",
        metrics=[MetricSpec(name="x", direction="lower_is_better", target=10.0)],
        guardrail_metric="x",
        guardrail_threshold=10.0,
        guardrail_direction="lower_is_better",
    )

    ok = ExperimentResult(hypothesis_id="H_LOW", metrics={"x": 9.0}, passed_guardrail=True)
    bad = ExperimentResult(hypothesis_id="H_LOW", metrics={"x": 11.0}, passed_guardrail=True)

    assert evaluate_guardrail(h, ok) is True
    assert evaluate_guardrail(h, bad) is False


def test_run_experiment_logs_and_respects_guardrail(tmp_path: Path):
    # Hypothesis: cost must be <= 40
    h = Hypothesis(
        id="H_COST_TEST",
        name="Cost Guardrail Test",
        description="Simulate a cost guardrail similar to H61.",
        owner="pytest",
        metrics=[MetricSpec(name="weekly_cost_usd", direction="lower_is_better", target=40.0)],
        guardrail_metric="weekly_cost_usd",
        guardrail_threshold=40.0,
        guardrail_direction="lower_is_better",
    )
    register_hypothesis(h)

    # Dummy experiment function – under budget so guardrail should pass
    def experiment():
        return ExperimentResult(
            hypothesis_id="H_COST_TEST",
            metrics={"weekly_cost_usd": 32.5},
            passed_guardrail=True,
        )

    log_path = tmp_path / "dev_science_test_logs.jsonl"
    logger = DevScienceLogger(log_path=log_path)

    result = run_experiment("H_COST_TEST", experiment_fn=experiment, logger=logger)
    assert result.passed_guardrail is True

    # Confirm log file exists and contains valid JSON
    assert log_path.exists()
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 1
    record = json.loads(lines[-1])
    assert record["hypothesis"]["id"] == "H_COST_TEST"
    assert record["result"]["metrics"]["weekly_cost_usd"] == 32.5
