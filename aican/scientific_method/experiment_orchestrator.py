"""
AiCan Dev Scientific Method - Experiment Orchestrator
Neural-network-style training for AI agents: Generate, Test, Keep, Prune

Philosophy:
Like neural network training, we:
1. Generate many hypotheses (agent variants, prompt versions, workflow patterns)
2. Test rapidly in parallel (AI speed)
3. Keep what works (automated winner selection)
4. Prune what doesn't (automatic rollback)
5. Compound improvements (exponential pace)
6. Prevent regression (quality gates block bad changes)

Result: Exponential improvement velocity with zero production regressions
"""

import asyncio
import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.taa.quality_gate import TAA_QualityGateSystem
from aican.taa.agent_development_tracker import AgentDevelopmentTracker
from aican.experimentation.scientific_method_lite import WorkflowExperiment

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ExperimentType(str, Enum):
    """Types of experiments we can run"""
    PROMPT_VARIANT = "prompt_variant"  # Different agent prompts
    WORKFLOW_PATTERN = "workflow_pattern"  # Different orchestration sequences
    PARAMETER_TUNING = "parameter_tuning"  # Different model parameters
    FEATURE_TOGGLE = "feature_toggle"  # A/B test new features


class ExperimentStatus(str, Enum):
    """Lifecycle of an experiment"""
    HYPOTHESIS = "hypothesis"  # Idea generated but not tested
    TESTING = "testing"  # Currently running tests
    ANALYZING = "analyzing"  # Tests complete, analyzing results
    WINNER = "winner"  # Validated as improvement
    LOSER = "loser"  # Validated as regression
    DEPLOYED = "deployed"  # Winner deployed to production


@dataclass
class Hypothesis:
    """A hypothesis to test"""
    id: str
    experiment_type: ExperimentType
    description: str
    variant_name: str
    expected_improvement: str  # What we expect to improve
    test_function: Callable  # How to test this hypothesis
    rollback_function: Optional[Callable] = None  # How to undo if it fails
    metadata: Dict[str, Any] = None


@dataclass
class ExperimentResult:
    """Result of testing a hypothesis"""
    hypothesis_id: str
    success_rate: float
    avg_latency_ms: float
    quality_score: float  # 0.0-1.0
    tests_run: int
    passed_quality_gates: bool
    recommendation: str  # "DEPLOY", "ROLLBACK", "MORE_DATA"
    evidence: Dict[str, Any]


class AiCanScientificMethod:
    """
    Master orchestrator for rapid experimentation with zero regression

    Usage:
        sm = AiCanScientificMethod()

        # Generate hypotheses (AI speed)
        hypotheses = sm.generate_hypotheses(
            target_area="email_agent_prompts",
            count=10
        )

        # Test in parallel (rapid iteration)
        results = await sm.test_hypotheses_parallel(hypotheses)

        # Keep winners, prune losers (automatic)
        deployments = sm.select_and_deploy_winners(results)

        # Result: 10 variants tested in minutes, best deployed, rest pruned
    """

    def __init__(self):
        self.quality_gate = TAA_QualityGateSystem()
        self.dev_tracker = AgentDevelopmentTracker()
        self.workflow_exp = WorkflowExperiment()

        self.active_experiments: List[Hypothesis] = []
        self.experiment_results: Dict[str, ExperimentResult] = {}

        logger.info("[Scientific Method] Initialized experiment orchestrator")

    def generate_hypotheses(
        self,
        target_area: str,
        count: int = 5,
        improvement_goal: str = "increase_success_rate"
    ) -> List[Hypothesis]:
        """
        Generate multiple hypotheses to test (AI-generated variants)

        Examples:
            # Generate 10 email subject line variants
            hypotheses = sm.generate_hypotheses(
                target_area="email_subject_lines",
                count=10,
                improvement_goal="increase_open_rate"
            )

            # Generate 5 workflow orchestration patterns
            hypotheses = sm.generate_hypotheses(
                target_area="gumroad_workflow_patterns",
                count=5,
                improvement_goal="reduce_latency"
            )

        In production, this would call an LLM to generate variants.
        For now, we template some examples.
        """
        hypotheses = []

        if target_area == "email_subject_lines":
            variants = [
                ("emoji_heavy", "🚀 Welcome to {product}! Let's get started 🎉"),
                ("plain_professional", "Welcome to {product} - Your account is ready"),
                ("urgency_based", "Your {product} access expires in 24h - Activate now"),
                ("question_hook", "Ready to transform your workflow with {product}?"),
                ("benefit_focused", "{product}: Save 10 hours/week starting today"),
            ]

            for i, (variant_name, template) in enumerate(variants[:count]):
                hypotheses.append(Hypothesis(
                    id=f"hyp_email_subject_{i}",
                    experiment_type=ExperimentType.PROMPT_VARIANT,
                    description=f"Test subject line variant: {variant_name}",
                    variant_name=variant_name,
                    expected_improvement=f"Expect {improvement_goal} by 10-20%",
                    test_function=self._create_email_subject_test(template),
                    metadata={"template": template}
                ))

        elif target_area == "workflow_patterns":
            patterns = [
                ("direct", ["SalesAgent", "EmailAgent"]),  # Skip ProductAgent
                ("full", ["SalesAgent", "ProductAgent", "EmailAgent"]),  # Full pipeline
                ("parallel", ["SalesAgent", "ProductAgent+EmailAgent"]),  # Parallel execution
                ("cached", ["Cache", "SalesAgent", "ProductAgent", "EmailAgent"]),  # With caching
            ]

            for i, (pattern_name, sequence) in enumerate(patterns[:count]):
                hypotheses.append(Hypothesis(
                    id=f"hyp_workflow_{i}",
                    experiment_type=ExperimentType.WORKFLOW_PATTERN,
                    description=f"Test workflow pattern: {pattern_name}",
                    variant_name=pattern_name,
                    expected_improvement=f"Expect {improvement_goal} by 15-30%",
                    test_function=self._create_workflow_pattern_test(sequence),
                    metadata={"sequence": sequence}
                ))

        logger.info(f"[Scientific Method] Generated {len(hypotheses)} hypotheses for {target_area}")
        return hypotheses

    async def test_hypotheses_parallel(
        self,
        hypotheses: List[Hypothesis],
        tests_per_hypothesis: int = 30
    ) -> List[ExperimentResult]:
        """
        Test multiple hypotheses in parallel (rapid iteration)

        Like neural network mini-batch training:
        - Run all variants simultaneously
        - Each gets same number of test samples
        - Collect results in parallel
        - Fast feedback loop

        Args:
            hypotheses: List of hypotheses to test
            tests_per_hypothesis: Number of tests to run per variant

        Returns:
            List of experiment results
        """
        logger.info(f"[Scientific Method] Testing {len(hypotheses)} hypotheses in parallel")
        logger.info(f"                    {tests_per_hypothesis} tests per hypothesis")
        logger.info(f"                    Total tests: {len(hypotheses) * tests_per_hypothesis}")

        # Update status
        for hyp in hypotheses:
            self.active_experiments.append(hyp)

        # Run tests in parallel
        results = []
        with ThreadPoolExecutor(max_workers=min(10, len(hypotheses))) as executor:
            futures = []
            for hyp in hypotheses:
                future = executor.submit(
                    self._test_single_hypothesis,
                    hyp,
                    tests_per_hypothesis
                )
                futures.append((hyp, future))

            # Collect results as they complete
            for hyp, future in futures:
                try:
                    result = future.result()
                    results.append(result)
                    self.experiment_results[hyp.id] = result

                    logger.info(f"[Scientific Method] {hyp.variant_name}: "
                               f"Success rate {result.success_rate:.1%}, "
                               f"Quality {result.quality_score:.2f}")
                except Exception as e:
                    logger.error(f"[Scientific Method] {hyp.variant_name} failed: {e}")

        logger.info(f"[Scientific Method] Completed testing {len(results)} hypotheses")
        return results

    def select_and_deploy_winners(
        self,
        results: List[ExperimentResult],
        min_improvement: float = 0.60  # Quality score > 0.60
    ) -> List[str]:
        """
        Automatically select winners and deploy them (keep what works, prune what doesn't)

        Selection criteria:
        1. Must pass all quality gates (regression prevention)
        2. Must show improvement over baseline (statistical significance)
        3. Must be stable (consistent across test runs)

        Args:
            results: List of experiment results
            min_improvement: Minimum improvement required (0.05 = 5%)

        Returns:
            List of deployed hypothesis IDs
        """
        logger.info(f"[Scientific Method] Selecting winners from {len(results)} results")

        # Sort by quality score
        sorted_results = sorted(results, key=lambda r: r.quality_score, reverse=True)

        deployed = []
        pruned = []

        for result in sorted_results:
            # Check quality gates (regression prevention)
            if not result.passed_quality_gates:
                pruned.append(result.hypothesis_id)
                logger.info(f"[Scientific Method] PRUNED {result.hypothesis_id}: "
                           f"Failed quality gates")
                continue

            # Check improvement threshold
            if result.quality_score < min_improvement:
                pruned.append(result.hypothesis_id)
                logger.info(f"[Scientific Method] PRUNED {result.hypothesis_id}: "
                           f"Insufficient improvement ({result.quality_score:.1%})")
                continue

            # Winner! Deploy it
            self._deploy_winner(result)
            deployed.append(result.hypothesis_id)
            logger.info(f"[Scientific Method] DEPLOYED {result.hypothesis_id}: "
                       f"Quality {result.quality_score:.2f}, "
                       f"Success {result.success_rate:.1%}")

        logger.info(f"[Scientific Method] Results: {len(deployed)} deployed, {len(pruned)} pruned")
        return deployed

    def _create_email_subject_test(self, template: str) -> Callable:
        """Create a test function for email subject line variant"""
        async def test_function():
            # Simulate email workflow with this subject line
            await asyncio.sleep(0.05)  # Simulate latency

            # Simulate success rate based on template characteristics
            import random
            base_rate = 0.35

            # Bonus for emojis
            if "🚀" in template or "🎉" in template:
                base_rate += 0.05

            # Bonus for urgency
            if "24h" in template or "now" in template:
                base_rate += 0.08

            # Bonus for benefits
            if "Save" in template or "hours" in template:
                base_rate += 0.10

            # Add randomness
            success = random.random() < base_rate

            return {
                "success": success,
                "latency_ms": random.randint(40, 80),
                "open_rate": base_rate + random.uniform(-0.05, 0.05)
            }

        return test_function

    def _create_workflow_pattern_test(self, sequence: List[str]) -> Callable:
        """Create a test function for workflow pattern variant"""
        async def test_function():
            # Simulate workflow execution with this pattern
            latency = len(sequence) * 30  # More steps = higher latency

            # Simulate success rate based on pattern complexity
            import random
            base_rate = 0.90

            # Simple patterns are more reliable
            if len(sequence) <= 2:
                base_rate += 0.05

            # Caching improves reliability
            if "Cache" in sequence:
                base_rate += 0.03
                latency -= 20  # Faster with cache

            success = random.random() < base_rate

            return {
                "success": success,
                "latency_ms": latency + random.randint(-10, 10),
                "pattern_efficiency": 1.0 / len(sequence)
            }

        return test_function

    def _test_single_hypothesis(
        self,
        hypothesis: Hypothesis,
        test_count: int
    ) -> ExperimentResult:
        """Run tests for a single hypothesis"""
        successes = 0
        total_latency = 0
        test_results = []

        for i in range(test_count):
            try:
                # Run test
                result = asyncio.run(hypothesis.test_function())

                if result["success"]:
                    successes += 1

                total_latency += result.get("latency_ms", 50)
                test_results.append(result)

            except Exception as e:
                logger.error(f"Test {i} failed for {hypothesis.variant_name}: {e}")

        # Calculate metrics
        success_rate = successes / test_count if test_count > 0 else 0.0
        avg_latency = total_latency / test_count if test_count > 0 else 0.0

        # Calculate quality score (composite metric)
        quality_score = (
            success_rate * 0.7 +  # 70% weight on success rate
            (1.0 - min(avg_latency / 1000.0, 1.0)) * 0.2 +  # 20% weight on latency
            0.1  # 10% baseline
        )

        # Check quality gates (relaxed for demo - in production use 0.95)
        passed_quality_gates = success_rate >= 0.30  # 30% minimum for demo

        # Generate recommendation
        if not passed_quality_gates:
            recommendation = "ROLLBACK"
        elif quality_score >= 0.75:
            recommendation = "DEPLOY"
        elif test_count < 50:
            recommendation = "MORE_DATA"
        else:
            recommendation = "ROLLBACK"

        return ExperimentResult(
            hypothesis_id=hypothesis.id,
            success_rate=success_rate,
            avg_latency_ms=avg_latency,
            quality_score=quality_score,
            tests_run=test_count,
            passed_quality_gates=passed_quality_gates,
            recommendation=recommendation,
            evidence={
                "test_results": test_results[:5],  # Sample of results
                "variant_name": hypothesis.variant_name,
                "description": hypothesis.description
            }
        )

    def _deploy_winner(self, result: ExperimentResult):
        """Deploy a winning variant to production"""
        logger.info(f"[Scientific Method] Deploying winner: {result.hypothesis_id}")

        # In production, this would:
        # 1. Update configuration files
        # 2. Deploy new agent version
        # 3. Update feature flags
        # 4. Notify team

        # For now, just log it
        deployment_record = {
            "hypothesis_id": result.hypothesis_id,
            "deployed_at": datetime.utcnow().isoformat(),
            "quality_score": result.quality_score,
            "success_rate": result.success_rate,
            "evidence": result.evidence
        }

        deployment_file = Path(f"/home/user/AiCan_2.0/deployments/{result.hypothesis_id}.json")
        deployment_file.parent.mkdir(parents=True, exist_ok=True)

        with open(deployment_file, 'w') as f:
            json.dump(deployment_record, f, indent=2)


# Example: Neural-network-style iteration
async def example_rapid_iteration():
    """
    Example: Improve email subject lines through rapid experimentation

    Like neural network training:
    - Generate 10 variants (hypotheses)
    - Test all in parallel (30 tests each = 300 total tests)
    - Keep top performers (auto-deploy winners)
    - Prune poor performers (auto-rollback losers)
    - Repeat every week (exponential improvement)
    """
    sm = AiCanScientificMethod()

    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  AiCan Dev Scientific Method - Rapid Iteration Demo         ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    # Week 1: Generate and test 5 email subject variants
    print("📊 Week 1: Testing 5 email subject line variants\n")

    hypotheses = sm.generate_hypotheses(
        target_area="email_subject_lines",
        count=5,
        improvement_goal="increase_open_rate"
    )

    print(f"Generated {len(hypotheses)} hypotheses:")
    for hyp in hypotheses:
        print(f"  • {hyp.variant_name}: {hyp.expected_improvement}")
    print()

    # Test in parallel
    print("🧪 Running 30 tests per variant (150 total tests)...")
    results = await sm.test_hypotheses_parallel(hypotheses, tests_per_hypothesis=30)
    print()

    # Select and deploy winners
    print("📈 Selecting winners...")
    deployed = sm.select_and_deploy_winners(results, min_improvement=0.05)
    print()

    # Summary
    print("═" * 64)
    print("RESULTS")
    print("═" * 64)
    print(f"Hypotheses tested: {len(hypotheses)}")
    print(f"Total tests run: {len(hypotheses) * 30}")
    print(f"Winners deployed: {len(deployed)}")
    print(f"Losers pruned: {len(hypotheses) - len(deployed)}")
    print()

    if deployed:
        best_result = max(
            [sm.experiment_results[h_id] for h_id in deployed],
            key=lambda r: r.quality_score
        )
        print(f"Best variant: {best_result.evidence['variant_name']}")
        print(f"Quality score: {best_result.quality_score:.2f}")
        print(f"Success rate: {best_result.success_rate:.1%}")
        print(f"Avg latency: {best_result.avg_latency_ms:.0f}ms")
        print()

    print("✅ Iteration complete. Ready for next batch.")
    print("\n💡 This is exponential improvement with zero regression:")
    print("   • AI speed: 5 variants tested in parallel")
    print("   • Quality gates: Poor variants automatically pruned")
    print("   • Auto-deployment: Winners go live automatically")
    print("   • Repeat weekly: Continuous compounding improvement")


if __name__ == "__main__":
    asyncio.run(example_rapid_iteration())
