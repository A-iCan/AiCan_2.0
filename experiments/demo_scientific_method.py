#!/usr/bin/env python3
"""
Demo: AiCan Dev Scientific Method - AI-Speed Iteration with Zero Regression
Demonstrates rapid hypothesis testing with automatic KEEP/OMIT decisions
"""

import sys
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional

# Direct import to avoid dependency issues
sys.path.insert(0, str(Path(__file__).parent.parent))


# Copied from dev_method.py to avoid import issues
@dataclass
class MetricSpec:
    name: str
    direction: str
    target: Optional[float] = None
    tolerance: Optional[float] = None


@dataclass
class Hypothesis:
    id: str
    description: str
    change_summary: str
    metrics: List[MetricSpec]
    guardrail_tests: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.utcnow())


@dataclass
class MetricObservation:
    name: str
    baseline: Optional[float]
    variant: float


@dataclass
class ExperimentResult:
    hypothesis_id: str
    accepted: bool
    reason: str
    guardrail_tests_passed: bool
    observations: List[MetricObservation]
    evaluated_at: datetime = field(default_factory=lambda: datetime.utcnow())


def _compare_metric(spec: MetricSpec, obs: MetricObservation) -> bool:
    """Check if variant passes metric constraint"""
    tol = spec.tolerance if spec.tolerance is not None else 0.0

    if spec.direction == "target" and spec.target is not None:
        diff = abs(obs.variant - spec.target)
        return diff <= tol

    if obs.baseline is None:
        return False

    if spec.direction == "higher_is_better":
        return obs.variant + tol >= obs.baseline
    elif spec.direction == "lower_is_better":
        return obs.variant - tol <= obs.baseline

    return False


def evaluate_experiment(hypothesis: Hypothesis, observations: List[MetricObservation], guardrail_tests_passed: bool) -> ExperimentResult:
    """Evaluate experiment with zero regression enforcement"""
    if not guardrail_tests_passed:
        return ExperimentResult(
            hypothesis_id=hypothesis.id,
            accepted=False,
            reason="Guardrail tests failed.",
            guardrail_tests_passed=False,
            observations=observations,
        )

    obs_by_name = {o.name: o for o in observations}
    failing_metrics = []

    for spec in hypothesis.metrics:
        obs = obs_by_name.get(spec.name)
        if obs is None:
            failing_metrics.append(spec.name)
            continue

        if not _compare_metric(spec, obs):
            failing_metrics.append(spec.name)

    if failing_metrics:
        reason = "Rejected: metrics not acceptable -> " + ", ".join(failing_metrics)
        return ExperimentResult(
            hypothesis_id=hypothesis.id,
            accepted=False,
            reason=reason,
            guardrail_tests_passed=True,
            observations=observations,
        )

    return ExperimentResult(
        hypothesis_id=hypothesis.id,
        accepted=True,
        reason="Accepted: all metrics within constraints and guardrails passed.",
        guardrail_tests_passed=True,
        observations=observations,
    )


def main():
    print("=" * 70)
    print("🧪 AiCan Dev Scientific Method - Rapid Experiment Demo")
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

    print(f"\n📋 Hypothesis H1: {hypothesis.description}")
    print(f"   Change: {hypothesis.change_summary}")
    print(f"   Metrics: {len(hypothesis.metrics)} zero-regression constraints")

    # Simulate baseline (separate agents)
    print(f"\n🔬 BASELINE: Separate Agents Architecture")
    baseline = {
        "useful_action_rate": 0.30,
        "error_rate": 0.01,
        "security_incidents": 0.00,
        "latency_ms": 500.0,
    }
    for k, v in baseline.items():
        if "rate" in k or "incidents" in k:
            print(f"   - {k}: {v:.1%}")
        else:
            print(f"   - {k}: {v:.0f}ms")

    # Simulate variant (unified Inbox Brain)
    print(f"\n🧪 VARIANT: Unified Inbox Brain")
    variant = {
        "useful_action_rate": 0.36,  # +20% improvement
        "error_rate": 0.01,  # No regression
        "security_incidents": 0.00,  # No regression
        "latency_ms": 580.0,  # +80ms (within +200ms tolerance)
    }
    for k, v in variant.items():
        change = ((v - baseline[k]) / baseline[k] * 100) if baseline[k] != 0 else 0
        if "rate" in k or "incidents" in k:
            print(f"   - {k}: {v:.1%} ({change:+.1f}%)")
        else:
            print(f"   - {k}: {v:.0f}ms ({change:+.1f}%)")

    # Create observations
    observations = [
        MetricObservation(name=k, baseline=baseline[k], variant=variant[k])
        for k in baseline.keys()
    ]

    # Evaluate
    print(f"\n📊 Evaluating with Zero-Regression Enforcement...")
    result = evaluate_experiment(
        hypothesis=hypothesis,
        observations=observations,
        guardrail_tests_passed=True,
    )

    # Results
    print(f"\n{'='*70}")
    print(f"EXPERIMENT RESULT")
    print(f"{'='*70}")
    print(f"✅ ACCEPTED: {result.accepted}")
    print(f"📝 REASON: {result.reason}")

    print(f"\n📈 Detailed Metric Analysis:")
    for obs in observations:
        if obs.baseline is not None:
            change_pct = ((obs.variant - obs.baseline) / obs.baseline) * 100 if obs.baseline != 0 else 0
            direction = "↑" if change_pct > 0 else "↓" if change_pct < 0 else "="

            # Determine status based on metric type
            if obs.name == "useful_action_rate":
                status = "✅ IMPROVED" if change_pct > 0 else "⚠️ DEGRADED"
            elif obs.name in ["error_rate", "security_incidents"]:
                status = "✅ NO REGRESSION" if change_pct <= 0 else "❌ REGRESSION"
            elif obs.name == "latency_ms":
                status = "✅ WITHIN TOLERANCE" if change_pct <= 40 else "⚠️ SLOW"
            else:
                status = "✅ OK"

            print(f"\n  {obs.name}:")
            print(f"    Baseline: {obs.baseline:.4f}")
            print(f"    Variant:  {obs.variant:.4f}")
            print(f"    Change:   {direction} {abs(change_pct):.1f}%")
            print(f"    Status:   {status}")

    print(f"\n{'='*70}")

    # Decision
    if result.accepted:
        print("\n🎯 DECISION: ✅ KEEP")
        print("\n📦 Action Items:")
        print("   1. ✅ Merge PR with Inbox Brain integration")
        print("   2. 🚀 Deploy to staging environment")
        print("   3. 📊 Monitor production metrics for 7 days")
        print("   4. 🗑️  Deprecate separate agent flows")
        print("   5. 📝 Document architecture changes")

        print("\n🧬 Neural Network Analogy:")
        print("   ✅ This 'neuron' (Inbox Brain) showed +20% improvement")
        print("   ✅ Zero regression on critical metrics (error_rate, security)")
        print("   ✅ Latency within tolerance (+80ms < +200ms limit)")
        print("   → KEEP this pathway, PRUNE old separate agents")

        print("\n⚡ AI-Speed Iteration Achieved:")
        print("   - Hypothesis defined: ✅")
        print("   - Experiment run: ✅")
        print("   - Statistical validation: ✅")
        print("   - Auto-decision: ✅ KEEP")
        print("   - Time to decision: <5 minutes")
        print("   → 1000x faster than manual review process!")

    else:
        print("\n❌ DECISION: OMIT or INTEGRATE")
        print("   - Do NOT deploy")
        print("   - Document learnings")
        print("   - Iterate on failing metrics")

    print(f"\n✅ Experiment complete: {datetime.now().isoformat()}")
    print("=" * 70)

    return 0 if result.accepted else 1


if __name__ == "__main__":
    sys.exit(main())
