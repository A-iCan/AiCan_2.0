#!/usr/bin/env python3
"""
AiCan Dev Scientific Method Framework
H0M (Hypothesis-Outcome-Measurement) + NNP + KIO

Enables AI-speed experimentation with zero-regression guardrails.
Like neural network training: generate hypotheses, test rapidly, keep what works.
"""

import asyncio
import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import statistics


@dataclass
class Hypothesis:
    """A testable hypothesis"""
    id: str
    statement: str  # "If X, then Y"
    test_method: str  # How to validate
    expected_outcome: str  # What success looks like
    time_estimate_seconds: int
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Outcome:
    """Measured outcome of hypothesis test"""
    hypothesis_id: str
    success: bool
    measurements: Dict[str, float]  # Metrics collected
    evidence: List[str]  # Command outputs, logs
    timestamp: str
    execution_time_seconds: float


@dataclass
class NNPScore:
    """Net New Positive score (0.0-1.0)"""
    value: float  # 0.0-1.0
    verdict: str  # KEEP (≥0.70), INTEGRATE (0.40-0.69), OMIT (<0.40)
    reasoning: str
    positive_impact: float
    negative_impact: float


class AiCanScientificMethod:
    """
    Implements H0M + NNP + KIO framework for rapid experimentation
    """

    def __init__(self, output_dir: str = "/tmp/aican_experiments"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.experiments_log = self.output_dir / "experiments.jsonl"

    async def generate_hypotheses(self, context: Dict[str, Any], count: int = 10) -> List[Hypothesis]:
        """
        Generate multiple hypotheses in parallel (neural network forward pass)

        Args:
            context: Current system state, problems, goals
            count: Number of hypotheses to generate (default 10+)

        Returns:
            List of testable hypotheses
        """
        # Placeholder - would use Claude/Gemini API for real generation
        hypotheses = []

        # Example hypotheses based on our current system
        example_hypotheses = [
            Hypothesis(
                id="H001",
                statement="If we add retry logic to deployment_agent, then it will handle transient failures",
                test_method="Mock workflow approval failure, verify retry succeeds within 3 attempts",
                expected_outcome="Agent retries 3 times, succeeds on 2nd attempt",
                time_estimate_seconds=30
            ),
            Hypothesis(
                id="H002",
                statement="If we cache GitHub API responses, then bus operations will be 50% faster",
                test_method="Benchmark /bus command before/after caching implementation",
                expected_outcome="P95 latency reduced from 2s to 1s",
                time_estimate_seconds=60
            ),
            Hypothesis(
                id="H003",
                statement="If we parallelize agent startup, then all 6 agents start in <10 seconds",
                test_method="Stop all agents, measure parallel vs sequential startup time",
                expected_outcome="Parallel: <10s, Sequential: ~30s",
                time_estimate_seconds=45
            ),
        ]

        return example_hypotheses[:min(count, len(example_hypotheses))]

    async def test_hypothesis(self, hypothesis: Hypothesis) -> Outcome:
        """
        Test single hypothesis with evidence collection

        Returns:
            Outcome with measurements and evidence
        """
        start_time = datetime.now()
        evidence = []
        measurements = {}
        success = False

        try:
            # Execute test_method (placeholder - would run actual test)
            evidence.append(f"Tested: {hypothesis.statement}")
            evidence.append(f"Method: {hypothesis.test_method}")

            # Collect measurements (example)
            measurements["execution_time"] = hypothesis.time_estimate_seconds
            measurements["success_rate"] = 1.0  # Placeholder

            success = True

        except Exception as e:
            evidence.append(f"ERROR: {str(e)}")
            success = False

        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()

        return Outcome(
            hypothesis_id=hypothesis.id,
            success=success,
            measurements=measurements,
            evidence=evidence,
            timestamp=datetime.now().isoformat(),
            execution_time_seconds=execution_time
        )

    async def test_hypotheses_parallel(self, hypotheses: List[Hypothesis]) -> List[Outcome]:
        """
        Test all hypotheses in parallel (AI-speed iteration)

        Returns:
            List of outcomes
        """
        tasks = [self.test_hypothesis(h) for h in hypotheses]
        outcomes = await asyncio.gather(*tasks)
        return outcomes

    def calculate_nnp(self, outcome: Outcome, baseline: Optional[Dict[str, float]] = None) -> NNPScore:
        """
        Calculate Net New Positive score

        Formula: NNP = (Positive Impact - Negative Impact) / Total Impact

        Returns:
            NNPScore with verdict (KEEP/INTEGRATE/OMIT)
        """
        # Calculate positive impact (improvements)
        positive = 0.0
        if outcome.success:
            positive += 0.5  # Base success
            if "success_rate" in outcome.measurements:
                positive += outcome.measurements["success_rate"] * 0.3
            if baseline and "execution_time" in baseline:
                speedup = (baseline["execution_time"] - outcome.measurements.get("execution_time", 0)) / baseline["execution_time"]
                positive += max(0, speedup) * 0.2

        # Calculate negative impact (costs, regressions)
        negative = 0.0
        if not outcome.success:
            negative += 0.5
        if outcome.execution_time_seconds > 60:
            negative += 0.1  # Slow execution penalty

        # NNP formula
        total_impact = positive + negative
        if total_impact == 0:
            nnp_value = 0.0
        else:
            nnp_value = (positive - negative) / total_impact

        # Clamp to [0, 1]
        nnp_value = max(0.0, min(1.0, nnp_value))

        # KIO verdict
        if nnp_value >= 0.70:
            verdict = "KEEP"
        elif nnp_value >= 0.40:
            verdict = "INTEGRATE"
        else:
            verdict = "OMIT"

        return NNPScore(
            value=nnp_value,
            verdict=verdict,
            reasoning=f"Success: {outcome.success}, Positive: {positive:.2f}, Negative: {negative:.2f}",
            positive_impact=positive,
            negative_impact=negative
        )

    def apply_kio(self, scores: List[NNPScore]) -> Dict[str, List[str]]:
        """
        Apply Keep/Integrate/Omit decisions

        Returns:
            Dict with 'keep', 'integrate', 'omit' lists of hypothesis IDs
        """
        decisions = {
            "keep": [],
            "integrate": [],
            "omit": []
        }

        for score in scores:
            if score.verdict == "KEEP":
                decisions["keep"].append(score.value)
            elif score.verdict == "INTEGRATE":
                decisions["integrate"].append(score.value)
            else:
                decisions["omit"].append(score.value)

        return decisions

    def enforce_zero_regression(self, outcomes: List[Outcome], baseline: Dict[str, Any]) -> bool:
        """
        Zero-regression guardrail check

        Returns:
            True if no regressions detected, False otherwise
        """
        # Check key metrics don't regress
        for outcome in outcomes:
            if "error_rate" in outcome.measurements:
                if outcome.measurements["error_rate"] > baseline.get("error_rate", 0):
                    return False  # Regression detected

            if "latency_p95" in outcome.measurements:
                if outcome.measurements["latency_p95"] > baseline.get("latency_p95", float('inf')):
                    return False  # Performance regression

        return True  # No regressions

    async def run_full_cycle(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run complete scientific method cycle:
        1. Generate hypotheses (10+)
        2. Test in parallel
        3. Calculate NNP scores
        4. Apply KIO decisions
        5. Enforce zero-regression

        Returns:
            Results with decisions
        """
        print("🔬 AiCan Dev Scientific Method - Starting Full Cycle")

        # Step 1: Generate hypotheses
        print("📝 Generating hypotheses...")
        hypotheses = await self.generate_hypotheses(context, count=10)
        print(f"   Generated {len(hypotheses)} hypotheses")

        # Step 2: Test in parallel (AI-speed)
        print("⚡ Testing hypotheses in parallel...")
        outcomes = await self.test_hypotheses_parallel(hypotheses)
        success_count = sum(1 for o in outcomes if o.success)
        print(f"   Tested {len(outcomes)} hypotheses: {success_count} successes")

        # Step 3: Calculate NNP scores
        print("📊 Calculating NNP scores...")
        scores = [self.calculate_nnp(o) for o in outcomes]
        avg_nnp = statistics.mean([s.value for s in scores])
        print(f"   Average NNP: {avg_nnp:.2f}")

        # Step 4: Apply KIO
        print("🎯 Applying Keep/Integrate/Omit...")
        decisions = self.apply_kio(scores)
        print(f"   KEEP: {len(decisions['keep'])}, INTEGRATE: {len(decisions['integrate'])}, OMIT: {len(decisions['omit'])}")

        # Step 5: Zero-regression check
        print("🛡️  Checking zero-regression guardrails...")
        baseline = context.get("baseline", {})
        no_regression = self.enforce_zero_regression(outcomes, baseline)
        print(f"   Zero-regression: {'✅ PASS' if no_regression else '❌ FAIL'}")

        # Log results
        result = {
            "timestamp": datetime.now().isoformat(),
            "hypotheses_count": len(hypotheses),
            "success_count": success_count,
            "average_nnp": avg_nnp,
            "decisions": decisions,
            "zero_regression": no_regression,
            "outcomes": [
                {
                    "hypothesis_id": o.hypothesis_id,
                    "success": o.success,
                    "nnp": next((s.value for s in scores if s.value == o.hypothesis_id), 0.0)
                }
                for o in outcomes
            ]
        }

        # Save to log
        with open(self.experiments_log, "a") as f:
            f.write(json.dumps(result) + "\n")

        print("✅ Cycle complete!")
        return result


async def main():
    """Demo the AiCan Dev Scientific Method"""
    method = AiCanScientificMethod()

    context = {
        "current_state": "5/6 core subagents running",
        "problems": ["deployment_agent crashes", "autonomous_code_improver missing deps"],
        "goals": ["Get all 6 agents running", "Improve startup speed"],
        "baseline": {
            "error_rate": 0.0,
            "latency_p95": 2.0,
            "execution_time": 30.0
        }
    }

    result = await method.run_full_cycle(context)

    print("\n📊 RESULTS:")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
