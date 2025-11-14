#!/usr/bin/env python3
"""
CLI for [A]iCan Dev Scientific Method Framework
Run experiments from command line with full validation
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.scientific_method import (
    ScientificMethodFramework,
    Hypothesis,
    ExperimentMetrics,
    ExperimentStatus,
)


async def run_cli():
    """Interactive CLI for running experiments"""
    print("=" * 80)
    print("[A]iCan Dev Scientific Method - Interactive CLI")
    print("=" * 80)
    print()

    framework = ScientificMethodFramework()

    # Set baseline
    print("Step 1: Set baseline metrics")
    print("-" * 40)
    baseline = ExperimentMetrics(
        accuracy=0.50,
        latency_ms=1000,
        throughput=1.0,
        error_rate=0.05
    )
    framework.tracker.set_baseline(baseline)
    print(f"✅ Baseline: {baseline.accuracy:.2f} accuracy, {baseline.latency_ms:.0f}ms latency")
    print()

    # Define hypothesis
    print("Step 2: Define hypothesis")
    print("-" * 40)
    hypothesis = Hypothesis(
        id="cli-exp-001",
        name="Quick Test Experiment",
        description="Test if new changes improve accuracy",
        expected_outcome="Accuracy >= 0.60",
        success_criteria={"accuracy": 0.60}
    )
    print(f"Name: {hypothesis.name}")
    print(f"Description: {hypothesis.description}")
    print(f"Expected: {hypothesis.expected_outcome}")
    print()

    # Run experiment
    print("Step 3: Run experiment")
    print("-" * 40)

    async def test_experiment():
        """Simulated experiment"""
        return ExperimentMetrics(
            accuracy=0.75,  # Better than baseline
            latency_ms=980,
            throughput=1.1,
            error_rate=0.03
        )

    result = await framework.run_experiment(
        hypothesis,
        test_experiment,
        samples=30
    )
    print()

    # Display results
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print(f"Decision: {result.decision().value.upper()}")
    print(f"NNP Score: {result.nnp_score:.3f}")
    print(f"Statistical Significance: {result.statistical_significance}")
    print()
    print("Baseline Comparison:")
    for metric, change in result.baseline_comparison.items():
        symbol = "📈" if change > 0 else "📉"
        print(f"  {symbol} {metric}: {change*100:+.1f}%")
    print()
    print("Guardrails:")
    for guardrail in result.guardrails_passed:
        print(f"  ✅ {guardrail.value}")
    for guardrail in result.guardrails_failed:
        print(f"  ❌ {guardrail.value}")
    print()
    print("Evidence:")
    for evidence in result.evidence:
        print(f"  {evidence}")
    print("=" * 80)

    # Show summary
    summary = framework.tracker.get_summary()
    print()
    print(f"Session Summary: {summary['total_experiments']} experiments run")
    print(f"Success Rate: {summary['success_rate']*100:.1f}%")
    print()


if __name__ == "__main__":
    asyncio.run(run_cli())
