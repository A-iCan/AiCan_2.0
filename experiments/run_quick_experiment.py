#!/usr/bin/env python3
"""
Quick Experiment Runner - Standalone Test
Demonstrates AiCan Dev Scientific Method without heavy dependencies

This is a lightweight runner that tests the experiment evaluation logic
without needing full aican package imports.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.science.dev_method import (
    Hypothesis,
    MetricSpec,
    MetricObservation,
    evaluate_experiment,
)


def main():
    print("=" * 70)
    print("AiCan Dev Scientific Method - Quick Experiment Test")
    print("=" * 70)

    # Define H1 hypothesis
    hypothesis = Hypothesis(
        id="H1",
        description="Inbox Brain integration improves email processing",
        change_summary="Unify EmailAgent + EmailMaintenanceEngine + GmailProductAgent",
        metrics=[
            MetricSpec(name="useful_action_rate", direction="higher_is_better", tolerance=0.0),
            MetricSpec(name="error_rate", direction="lower_is_better", tolerance=0.0),
            MetricSpec(name="security_incidents", direction="lower_is_better", tolerance=0.0),
            MetricSpec(name="latency_ms", direction="lower_is_better", tolerance=200.0),
        ],
        guardrail_tests=["test_inbox_brain"],
    )

    print(f"\n📋 Hypothesis: {hypothesis.description}")
    print(f"   Metrics: {len(hypothesis.metrics)} defined")

    # Simulate baseline metrics (from separate agents)
    print(f"\n🔬 Baseline Metrics (Separate Agents):")
    baseline_useful_action_rate = 0.30  # 30%
    baseline_error_rate = 0.01  # 1%
    baseline_security_incidents = 0.0  # 0%
    baseline_latency = 500.0  # 500ms

    print(f"   - Useful action rate: {baseline_useful_action_rate:.1%}")
    print(f"   - Error rate: {baseline_error_rate:.1%}")
    print(f"   - Security incidents: {baseline_security_incidents:.1%}")
    print(f"   - Latency: {baseline_latency:.0f}ms")

    # Simulate variant metrics (unified Inbox Brain)
    print(f"\n🧪 Variant Metrics (Unified Inbox Brain):")
    variant_useful_action_rate = 0.36  # 36% (+20% improvement)
    variant_error_rate = 0.01  # 1% (no regression)
    variant_security_incidents = 0.0  # 0% (no regression)
    variant_latency = 580.0  # 580ms (+80ms, within +200ms tolerance)

    print(f"   - Useful action rate: {variant_useful_action_rate:.1%}")
    print(f"   - Error rate: {variant_error_rate:.1%}")
    print(f"   - Security incidents: {variant_security_incidents:.1%}")
    print(f"   - Latency: {variant_latency:.0f}ms")

    # Create observations
    observations = [
        MetricObservation(
            name="useful_action_rate",
            baseline=baseline_useful_action_rate,
            variant=variant_useful_action_rate,
        ),
        MetricObservation(
            name="error_rate",
            baseline=baseline_error_rate,
            variant=variant_error_rate,
        ),
        MetricObservation(
            name="security_incidents",
            baseline=baseline_security_incidents,
            variant=variant_security_incidents,
        ),
        MetricObservation(
            name="latency_ms",
            baseline=baseline_latency,
            variant=variant_latency,
        ),
    ]

    # Evaluate using dev_method.py
    print(f"\n📊 Evaluating with AiCan Dev Scientific Method...")
    result = evaluate_experiment(
        hypothesis=hypothesis,
        observations=observations,
        guardrail_tests_passed=True,
    )

    # Display results
    print(f"\n{'='*70}")
    print(f"EXPERIMENT RESULT: H1 Inbox Brain Integration")
    print(f"{'='*70}")
    print(f"✅ ACCEPTED: {result.accepted}")
    print(f"📝 REASON: {result.reason}")
    print(f"\n📈 Metric Changes:")

    for obs in observations:
        if obs.baseline is not None:
            change_pct = ((obs.variant - obs.baseline) / obs.baseline) * 100
            status = "✅" if change_pct >= 0 else "❌"
            if obs.name == "error_rate" or obs.name == "security_incidents" or obs.name == "latency_ms":
                status = "✅" if change_pct <= 0 else "⚠️"

            print(f"  {status} {obs.name}:")
            print(f"      Baseline: {obs.baseline:.4f}")
            print(f"      Variant:  {obs.variant:.4f}")
            print(f"      Change:   {change_pct:+.1f}%")

    print(f"{'='*70}\n")

    # Decision
    if result.accepted:
        print("🎯 DECISION: KEEP")
        print("✅ Deploy unified Inbox Brain architecture")
        print("✅ Deprecate separate EmailAgent + GmailProductAgent flows")
        print("✅ Monitor production metrics for 7 days")
        print("\n🚀 Next steps:")
        print("   1. Create PR with experiment results")
        print("   2. Run integration tests")
        print("   3. Deploy to staging")
        print("   4. Monitor and validate")
        print("   5. Deploy to production")
    else:
        print("❌ DECISION: OMIT or INTEGRATE")
        print("⚠️  Do not deploy - metrics did not pass")
        print("📝 Document learnings and iterate")

    print(f"\n✅ Experiment evaluation complete")
    print(f"   Timestamp: {datetime.now().isoformat()}")

    return 0 if result.accepted else 1


if __name__ == "__main__":
    sys.exit(main())
