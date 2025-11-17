#!/usr/bin/env python3
"""
Standalone H1/E1 Experiment Runner

This script runs the H1/E1 experiment without requiring pytest or other dependencies.
It can be run directly for CI/CD integration.

Usage:
    python3 tests/run_h1_e1_experiment.py
"""

import sys
import os

# Add repo root to path
repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

import asyncio
import copy
import time
import statistics
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any


# Configuration
H1_E1_SAMPLE_SIZE = 30
H1_E1_MIN_SUCCESS_RATE = 0.95
H1_E1_MAX_LATENCY_MS = 2000


class MockBusClient:
    """Mock bus client that doesn't require actual GitHub integration."""

    def __init__(self, actor):
        self.actor = actor
        self.posted_messages = []

    async def post_status_v3(self, **kwargs):
        """Mock posting STATUS message."""
        self.posted_messages.append({
            "type": "STATUS",
            **kwargs
        })
        await asyncio.sleep(0.001)  # Simulate minimal latency
        return True

    async def post_message_v3(self, **kwargs):
        """Mock posting message."""
        self.posted_messages.append(kwargs)
        await asyncio.sleep(0.001)
        return True


class MockExperimentRunner:
    """Mock experiment runner."""

    def generate_hypothesis_from_changes(self, **kwargs):
        """Mock hypothesis generation."""
        from dataclasses import dataclass

        @dataclass
        class MockHypothesis:
            metrics: List = None
            guardrail_tests: List = None

        return MockHypothesis(
            metrics=[],
            guardrail_tests=[]
        )


async def run_h1_e1_experiment():
    """
    Run the H1/E1 experiment to validate CG orchestrator.

    Returns:
        Dict with experiment results
    """
    print("\n" + "="*70)
    print("H1/E1 EXPERIMENT: CG Orchestrator Reliability Validation")
    print("="*70)
    print(f"Sample Size (N):       {H1_E1_SAMPLE_SIZE}")
    print(f"Success Criterion:     ≥{H1_E1_MIN_SUCCESS_RATE*100}%")
    print(f"Latency Criterion:     ≤{H1_E1_MAX_LATENCY_MS}ms")
    print("="*70)

    # Import CG orchestrator (after fixing imports)
    from aican.orchestrator.cg_orchestrator import CGOrchestrator
    from aican.orchestrator.bus_schema_v3 import BusMessageV3, MessageType, Priority, Actor

    # Create orchestrator with mocked dependencies
    orchestrator = CGOrchestrator(workspace='/home/user/AiCan_2.0')

    # Mock external dependencies
    orchestrator.bus_client = MockBusClient(actor=Actor.CG)
    orchestrator.experiment_runner = MockExperimentRunner()

    async def mock_trigger_dispatch(*args, **kwargs):
        await asyncio.sleep(0.001)  # Simulate API call
        return True

    orchestrator._trigger_coordination_dispatch = mock_trigger_dispatch

    # Track metrics
    successes = 0
    failures = 0
    latencies = []
    errors = []

    print("\nProcessing DIRECTIVE messages...")

    for i in range(H1_E1_SAMPLE_SIZE):
        # Create unique DIRECTIVE message
        msg = {
            "schema": "v3",
            "type": "DIRECTIVE",
            "actor": "SYSTEM",
            "priority": "P1",
            "correlation_id": f"test-h1-e1-{i}-{int(time.time()*1000)}",
            "idempotency_key": f"test-directive-{i}-{int(time.time()*1000)}",
            "target": ["CG"],
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "event": "coordination:run_experiment",
            "pointers": {
                "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525"
            },
            "metadata": {
                "directive_kind": "RUN_EXPERIMENT",
                "hypothesis_id": "H1",
                "experiment_id": "E1",
                "branch": "claude/validate-cg-orchestrator-011gnqYgWUenicnuphULPbdA"
            },
            "notes": f"H1/E1 experiment test directive {i+1}/{H1_E1_SAMPLE_SIZE}"
        }

        # Measure latency
        start_time = time.monotonic()

        try:
            # Process directive
            msg_v3 = BusMessageV3.from_dict(msg)
            await orchestrator._process_directive(msg_v3)

            # Calculate latency
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
            successes += 1

            # Progress indicator
            if (i + 1) % 10 == 0:
                print(f"  Processed: {i+1}/{H1_E1_SAMPLE_SIZE} (success rate: {successes/(i+1)*100:.1f}%)")

            # Check latency constraint
            if latency_ms > H1_E1_MAX_LATENCY_MS:
                errors.append(f"Iteration {i+1}: Latency {latency_ms:.1f}ms > {H1_E1_MAX_LATENCY_MS}ms")

        except Exception as e:
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
            failures += 1
            errors.append(f"Iteration {i+1}: {type(e).__name__}: {str(e)}")
            print(f"  ❌ Iteration {i+1} failed: {e}")

    # Calculate metrics
    success_rate = successes / H1_E1_SAMPLE_SIZE
    mean_latency = statistics.mean(latencies)
    median_latency = statistics.median(latencies)
    min_latency = min(latencies)
    max_latency = max(latencies)

    # Calculate percentiles
    if len(latencies) >= 20:
        p95_latency = statistics.quantiles(latencies, n=20)[18]  # 95th percentile
    else:
        p95_latency = max_latency

    # Print results
    print("\n" + "="*70)
    print("H1/E1 EXPERIMENT RESULTS")
    print("="*70)
    print(f"Total Iterations:     {H1_E1_SAMPLE_SIZE}")
    print(f"Successes:            {successes} ({success_rate*100:.1f}%)")
    print(f"Failures:             {failures} ({failures/H1_E1_SAMPLE_SIZE*100:.1f}%)")
    print("\nLatency Metrics:")
    print(f"  Min:                {min_latency:.2f}ms")
    print(f"  Mean:               {mean_latency:.2f}ms")
    print(f"  Median:             {median_latency:.2f}ms")
    print(f"  P95:                {p95_latency:.2f}ms")
    print(f"  Max:                {max_latency:.2f}ms")
    print("="*70)

    # Determine acceptance
    success_criterion_met = success_rate >= H1_E1_MIN_SUCCESS_RATE
    latency_criterion_met = max_latency <= H1_E1_MAX_LATENCY_MS

    print("\nAcceptance Criteria:")
    status_symbol = "✅" if success_criterion_met else "❌"
    print(f"{status_symbol} Success Rate:      {success_rate*100:.1f}% {'≥' if success_criterion_met else '<'} {H1_E1_MIN_SUCCESS_RATE*100}%")

    status_symbol = "✅" if latency_criterion_met else "❌"
    print(f"{status_symbol} Max Latency:       {max_latency:.2f}ms {'≤' if latency_criterion_met else '>'} {H1_E1_MAX_LATENCY_MS}ms")

    experiment_accepted = success_criterion_met and latency_criterion_met

    print("\n" + "="*70)
    if experiment_accepted:
        print("🎉 H1 ACCEPTED: CG orchestrator meets all criteria")
        print("   Decision: KEEP - Deploy to production")
    else:
        print("⚠️  H1 REJECTED: CG orchestrator does not meet criteria")
        print("   Decision: INTEGRATE or OMIT - Further refinement needed")
    print("="*70)

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for error in errors[:5]:
            print(f"  - {error}")
        if len(errors) > 5:
            print(f"  ... and {len(errors)-5} more")

    # Return results
    return {
        "experiment_id": "H1-E1-CG",
        "hypothesis": "CG orchestrator ≥95% success, ≤2000ms latency",
        "n": H1_E1_SAMPLE_SIZE,
        "successes": successes,
        "failures": failures,
        "success_rate": success_rate,
        "latency_min_ms": min_latency,
        "latency_mean_ms": mean_latency,
        "latency_median_ms": median_latency,
        "latency_p95_ms": p95_latency,
        "latency_max_ms": max_latency,
        "acceptance": {
            "success_criterion_met": success_criterion_met,
            "latency_criterion_met": latency_criterion_met,
            "experiment_accepted": experiment_accepted
        },
        "decision": "KEEP" if experiment_accepted else "INTEGRATE",
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }


async def test_idempotency():
    """
    Test H1/E1 Idempotency Requirement.

    Verifies that duplicate DIRECTIVEs are processed exactly once.
    """
    print("\n" + "="*70)
    print("H1/E1 IDEMPOTENCY TEST")
    print("="*70)

    from aican.orchestrator.cg_orchestrator import CGOrchestrator
    from aican.orchestrator.bus_schema_v3 import BusMessageV3, Actor

    # Create orchestrator with mocked dependencies
    orchestrator = CGOrchestrator(workspace='/home/user/AiCan_2.0')
    orchestrator.bus_client = MockBusClient(actor=Actor.CG)
    orchestrator.experiment_runner = MockExperimentRunner()

    call_count = 0

    async def counted_trigger(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        await asyncio.sleep(0.001)
        return True

    orchestrator._trigger_coordination_dispatch = counted_trigger

    # Create DIRECTIVE message
    msg = {
        "schema": "v3",
        "type": "DIRECTIVE",
        "actor": "SYSTEM",
        "priority": "P1",
        "correlation_id": f"test-idempotency-{int(time.time()*1000)}",
        "idempotency_key": "test-idempotency-fixed-key",  # Same key for both calls
        "target": ["CG"],
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "event": "coordination:run_experiment",
        "pointers": {
            "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525"
        },
        "metadata": {
            "directive_kind": "RUN_EXPERIMENT",
            "hypothesis_id": "H1",
            "experiment_id": "E1",
            "branch": "test-branch"
        },
        "notes": "Idempotency test directive"
    }

    msg_v3 = BusMessageV3.from_dict(msg)

    # First call should process
    await orchestrator._process_directive(msg_v3)
    calls_after_first = call_count

    # Second call with same idempotency_key should be skipped
    await orchestrator._process_directive(msg_v3)
    calls_after_second = call_count

    # Verify idempotency
    first_triggered = calls_after_first == 1
    second_skipped = calls_after_second == 1

    print(f"First call triggered:   {first_triggered} (calls: {calls_after_first})")
    print(f"Second call skipped:    {second_skipped} (calls: {calls_after_second})")

    idempotency_verified = first_triggered and second_skipped

    status_symbol = "✅" if idempotency_verified else "❌"
    print(f"\n{status_symbol} Idempotency: {'PASS' if idempotency_verified else 'FAIL'}")
    print("="*70)

    return idempotency_verified


def main():
    """Main entry point."""
    print("\n" + "="*70)
    print("AiCan Dev Scientific Method")
    print("H1/E1 Experiment: CG Orchestrator Validation")
    print("="*70)

    # Run experiment
    results = asyncio.run(run_h1_e1_experiment())

    # Run idempotency test
    idempotency_pass = asyncio.run(test_idempotency())

    # Save results
    results_path = Path('/home/user/AiCan_2.0/experiments/h1_e1_results.json')
    results_path.parent.mkdir(parents=True, exist_ok=True)

    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\n✅ Results saved to: {results_path}")

    # Return exit code
    success = results["acceptance"]["experiment_accepted"] and idempotency_pass
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
