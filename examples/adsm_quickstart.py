"""
ADSM Framework - Quick Start Example

Demonstrates basic usage of the [A]iCan Dev Scientific Method framework
for hypothesis-driven experimentation.

Run with:
    python examples/adsm_quickstart.py
"""

import asyncio
import random
from src.aican_core import (
    Experiment,
    Hypothesis,
    ExperimentRegistry,
    MetricsCollector,
    MetricType,
)


async def main():
    print("=" * 70)
    print("ADSM Framework - Quick Start Example")
    print("=" * 70)
    print()

    # ========================================================================
    # STEP 1: Define Hypothesis
    # ========================================================================
    print("STEP 1: Define Hypothesis")
    print("-" * 70)

    hypothesis = Hypothesis(
        change="Switch from Algorithm A to Algorithm B",
        expected_outcome="Processing time improves by 25%",
        mechanism="Algorithm B has better time complexity (O(n) vs O(n²))",
        target_metric="processing_time_ms",
        target_delta=0.25,  # 25% improvement
        direction="decrease",
    )

    print(f"Hypothesis: {hypothesis.to_statement()}")
    print(f"Target metric: {hypothesis.target_metric}")
    print(f"Expected improvement: {hypothesis.target_delta:.0%}")
    print()

    # ========================================================================
    # STEP 2: Create Experiment
    # ========================================================================
    print("STEP 2: Create Experiment")
    print("-" * 70)

    experiment = Experiment(
        experiment_id="exp-algorithm-comparison-001",
        hypothesis=hypothesis,
    )

    print(f"Experiment ID: {experiment.experiment_id}")
    print(f"Status: {experiment.status.value}")
    print()

    # ========================================================================
    # STEP 3: Add Guardrails
    # ========================================================================
    print("STEP 3: Add Guardrails")
    print("-" * 70)

    def check_no_errors():
        """Simulate error rate check."""
        error_rate = random.uniform(0, 0.02)  # 0-2% error rate
        max_acceptable = 0.05  # 5% max
        passed = error_rate <= max_acceptable
        print(f"  - Error rate check: {error_rate:.2%} (max: {max_acceptable:.0%}) {'✅' if passed else '❌'}")
        return passed

    def check_memory_usage():
        """Simulate memory usage check."""
        memory_pct = random.uniform(60, 80)  # 60-80% memory usage
        max_acceptable = 90.0  # 90% max
        passed = memory_pct <= max_acceptable
        print(f"  - Memory usage check: {memory_pct:.1f}% (max: {max_acceptable:.0f}%) {'✅' if passed else '❌'}")
        return passed

    experiment.add_guardrail(check_no_errors, "error_rate_guardrail")
    experiment.add_guardrail(check_memory_usage, "memory_usage_guardrail")

    print(f"Added {len(experiment.guardrail_framework.guardrails)} guardrails")
    print()

    # ========================================================================
    # STEP 4: Define Control and Treatment Functions
    # ========================================================================
    print("STEP 4: Define Control and Treatment Functions")
    print("-" * 70)

    def control_algorithm_a():
        """
        Control: Algorithm A (baseline)
        Simulates O(n²) complexity with mean ~100ms
        """
        # Simulate processing time: 100ms ± 10ms
        processing_time = 100 + random.uniform(-10, 10)
        return {"processing_time_ms": processing_time}

    def treatment_algorithm_b():
        """
        Treatment: Algorithm B (optimized)
        Simulates O(n) complexity with mean ~75ms (25% improvement)
        """
        # Simulate processing time: 75ms ± 8ms
        processing_time = 75 + random.uniform(-8, 8)
        return {"processing_time_ms": processing_time}

    print("Control: Algorithm A (baseline)")
    print("Treatment: Algorithm B (optimized)")
    print()

    # ========================================================================
    # STEP 5: Run Experiment
    # ========================================================================
    print("STEP 5: Run Experiment")
    print("-" * 70)
    print("Running experiment with n=30 samples per variant...")
    print()

    result = await experiment.run(
        control_fn=control_algorithm_a,
        treatment_fn=treatment_algorithm_b,
        n_samples=30,  # Minimum for Central Limit Theorem
    )

    print(f"Experiment completed with status: {result.status.value}")
    print()

    # ========================================================================
    # STEP 6: Analyze Results
    # ========================================================================
    print("STEP 6: Analyze Results")
    print("=" * 70)

    if result.statistical_validation:
        val = result.statistical_validation

        print(f"📊 Statistical Analysis:")
        print(f"  - Control mean:    {val.control_mean:.2f} ms")
        print(f"  - Treatment mean:  {val.treatment_mean:.2f} ms")
        print(f"  - Effect size:     {val.effect_size:.2%}")
        print(f"  - P-value:         {val.p_value:.4f}")
        print(f"  - Significant:     {'✅ YES' if val.is_significant else '❌ NO'}")
        print(f"  - 95% CI:          [{val.confidence_interval[0]:.2%}, {val.confidence_interval[1]:.2%}]")
        print()

    print(f"🎯 Decision: {result.decision.upper()}")
    print(f"💯 Confidence: {result.confidence:.2%}")
    print()

    # ========================================================================
    # STEP 7: Interpret Results
    # ========================================================================
    print("STEP 7: Interpretation")
    print("-" * 70)

    if result.decision == "accept":
        print("✅ HYPOTHESIS VALIDATED!")
        print()
        print("Recommendation: Deploy Algorithm B to production")
        print(f"Expected improvement: {abs(result.statistical_validation.effect_size):.1%}")
        print(f"Statistical confidence: {result.confidence:.0%}")
    elif result.decision == "reject":
        print("❌ HYPOTHESIS REJECTED")
        print()
        print("Recommendation: Keep current implementation (Algorithm A)")
        print("Reason: No statistically significant improvement detected")
    else:
        print("⚠️ INCONCLUSIVE - NEED MORE DATA")
        print()
        print("Recommendation: Collect more samples or reduce variance")

    print()

    # ========================================================================
    # STEP 8: Register Experiment
    # ========================================================================
    print("STEP 8: Register Experiment (for reproducibility)")
    print("-" * 70)

    registry = ExperimentRegistry()

    from src.aican_core.experiment_registry import ExperimentMetadata

    metadata = ExperimentMetadata(
        experiment_id=experiment.experiment_id,
        hypothesis=hypothesis,
        status=result.status,
        created_by="quickstart_example",
        tags={"category": "algorithm_optimization", "team": "engineering"},
        notes=f"Result: {result.decision}",
    )

    registry.register(metadata)
    print(f"✅ Experiment registered in registry")
    print(f"   Registry path: {registry.registry_path}")
    print()

    # ========================================================================
    # Summary Statistics
    # ========================================================================
    print("=" * 70)
    print("EXPERIMENT SUMMARY")
    print("=" * 70)
    print()

    stats = registry.get_stats()
    print(f"Total experiments in registry: {stats['total_experiments']}")
    print(f"Status breakdown:")
    for status, count in stats['by_status'].items():
        if count > 0:
            print(f"  - {status}: {count}")

    print()
    print("=" * 70)
    print("END OF QUICKSTART EXAMPLE")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
