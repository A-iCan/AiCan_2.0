#!/usr/bin/env python3
"""
Test Suite for Rapid Agent Experimentation Framework (RAEF)

Tests verify the framework can:
1. Load agents dynamically
2. Run rapid experiments
3. Calculate NNP scores
4. Make KIO decisions
5. Generate reports

Author: CC (Claude Code)
Date: 2025-11-17
SOP: v25.1 Anti-Hallucination Protocol
"""

import asyncio
import sys
import unittest
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.experimentation.rapid_agent_framework import (
    Experiment,
    ExperimentMetrics,
    ExperimentOutcome,
    KIODecision,
    RapidAgentExperimentationFramework,
)


# Test agents (built-in, no external dependencies)
class MockSuccessfulAgent:
    """Mock agent that always succeeds."""

    async def run(self):
        """Simulate successful operation."""
        await asyncio.sleep(0.1)
        return {"status": "success"}


class MockFailingAgent:
    """Mock agent that always fails."""

    async def run(self):
        """Simulate failing operation."""
        raise RuntimeError("Mock failure")


class MockLibraryClass:
    """Mock library class (no run method)."""

    def utility_method(self):
        """Utility method."""
        return "utility"


class TestExperimentMetrics(unittest.TestCase):
    """Test ExperimentMetrics calculations."""

    def test_nnp_score_calculation(self):
        """Test NNP score calculation logic."""
        metrics = ExperimentMetrics()

        # Test 1: All positive evidence
        metrics.positive_evidence = 10
        metrics.negative_evidence = 0
        self.assertEqual(metrics.calculate_nnp_score(), 1.0)

        # Test 2: All negative evidence
        metrics.positive_evidence = 0
        metrics.negative_evidence = 10
        self.assertEqual(metrics.calculate_nnp_score(), -1.0)

        # Test 3: Mixed evidence (70% positive)
        metrics.positive_evidence = 7
        metrics.negative_evidence = 3
        self.assertEqual(metrics.calculate_nnp_score(), 0.4)

        # Test 4: No evidence
        metrics.positive_evidence = 0
        metrics.negative_evidence = 0
        self.assertEqual(metrics.calculate_nnp_score(), 0.0)

    def test_kio_decision_logic(self):
        """Test KIO decision thresholds."""
        metrics = ExperimentMetrics()

        # Test KEEP threshold (NNP >= 0.70)
        metrics.positive_evidence = 9
        metrics.negative_evidence = 1  # NNP = 0.8
        self.assertEqual(metrics.get_kio_decision(), KIODecision.KEEP)

        # Test INTEGRATE threshold (NNP 0.40-0.69)
        metrics.positive_evidence = 6
        metrics.negative_evidence = 4  # NNP = 0.2 -> should be OMIT
        self.assertEqual(metrics.get_kio_decision(), KIODecision.OMIT)

        # Test INTEGRATE (correct range)
        metrics.positive_evidence = 7
        metrics.negative_evidence = 3  # NNP = 0.4
        self.assertEqual(metrics.get_kio_decision(), KIODecision.INTEGRATE)

        # Test OMIT threshold (NNP < 0.40)
        metrics.positive_evidence = 3
        metrics.negative_evidence = 7  # NNP = -0.4
        self.assertEqual(metrics.get_kio_decision(), KIODecision.OMIT)


class TestRapidAgentFramework(unittest.IsolatedAsyncioTestCase):
    """Test RAEF functionality."""

    async def test_successful_agent_experiment(self):
        """Test experiment with successful agent."""
        raef = RapidAgentExperimentationFramework(results_dir=".aican/test_experiments")

        experiment = Experiment(
            experiment_id="test_success",
            hypothesis="MockSuccessfulAgent runs successfully",
            agent_class_path="__main__.MockSuccessfulAgent",
            duration_seconds=1
        )

        result = await raef.run_experiment(experiment)

        # Verify result
        self.assertIsNotNone(result)
        self.assertEqual(result.experiment.experiment_id, "test_success")
        self.assertGreater(result.nnp_score, 0)  # Should have positive evidence
        self.assertIn(result.kio_decision, [KIODecision.KEEP, KIODecision.INTEGRATE])

    async def test_failing_agent_experiment(self):
        """Test experiment with failing agent."""
        raef = RapidAgentExperimentationFramework(results_dir=".aican/test_experiments")

        experiment = Experiment(
            experiment_id="test_failure",
            hypothesis="MockFailingAgent handles failures gracefully",
            agent_class_path="__main__.MockFailingAgent",
            duration_seconds=1
        )

        result = await raef.run_experiment(experiment)

        # Verify result shows failure
        self.assertIsNotNone(result)
        self.assertEqual(result.outcome, ExperimentOutcome.FAILURE)
        self.assertGreater(result.metrics.negative_evidence, 0)

    async def test_library_class_experiment(self):
        """Test experiment with library class (no run method)."""
        raef = RapidAgentExperimentationFramework(results_dir=".aican/test_experiments")

        experiment = Experiment(
            experiment_id="test_library",
            hypothesis="MockLibraryClass is recognized as library",
            agent_class_path="__main__.MockLibraryClass",
            duration_seconds=1
        )

        result = await raef.run_experiment(experiment)

        # Verify library class is handled
        self.assertIsNotNone(result)
        # Library classes should still get positive evidence for existing
        self.assertGreaterEqual(result.metrics.positive_evidence, 1)

    async def test_summary_report(self):
        """Test summary report generation."""
        raef = RapidAgentExperimentationFramework(results_dir=".aican/test_experiments")

        # Run multiple experiments
        experiments = [
            Experiment(
                experiment_id=f"test_batch_{i}",
                hypothesis=f"Batch test {i}",
                agent_class_path="__main__.MockSuccessfulAgent",
                duration_seconds=1
            )
            for i in range(3)
        ]

        for exp in experiments:
            await raef.run_experiment(exp)

        # Get summary
        summary = raef.get_summary_report()

        # Verify summary
        self.assertEqual(summary['total_experiments'], 3)
        self.assertIn('kio_distribution', summary)
        self.assertIn('average_nnp_score', summary)
        self.assertEqual(len(summary['experiments']), 3)


class TestFrameworkIntegration(unittest.IsolatedAsyncioTestCase):
    """Test RAEF integration capabilities."""

    async def test_rapid_iteration_cycle(self):
        """Test rapid iteration: generate, test, measure, decide."""
        raef = RapidAgentExperimentationFramework(results_dir=".aican/test_experiments")

        # Simulate rapid iteration cycle
        hypotheses = [
            ("Successful agent performs well", "__main__.MockSuccessfulAgent"),
            ("Failing agent is rejected", "__main__.MockFailingAgent"),
            ("Library class is accepted", "__main__.MockLibraryClass"),
        ]

        results = []
        for i, (hypothesis, agent_path) in enumerate(hypotheses):
            experiment = Experiment(
                experiment_id=f"rapid_iter_{i}",
                hypothesis=hypothesis,
                agent_class_path=agent_path,
                duration_seconds=1
            )

            result = await raef.run_experiment(experiment)
            results.append(result)

        # Verify all experiments completed
        self.assertEqual(len(results), 3)

        # Verify KIO decisions were made
        for result in results:
            self.assertIn(result.kio_decision, [KIODecision.KEEP, KIODecision.INTEGRATE, KIODecision.OMIT])

        # Verify we have mix of outcomes (not all the same)
        outcomes = [r.outcome for r in results]
        self.assertGreater(len(set(outcomes)), 1, "Should have different outcomes")


def run_tests():
    """Run all tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestExperimentMetrics))
    suite.addTests(loader.loadTestsFromTestCase(TestRapidAgentFramework))
    suite.addTests(loader.loadTestsFromTestCase(TestFrameworkIntegration))

    # Run with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(run_tests())
