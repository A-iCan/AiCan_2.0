#!/usr/bin/env python3
"""
test_harness.py - H0M Methodology Implementation
AiCan Dev Scientific Method Framework
Executes hypothesis with n=30 samples, performs statistical validation
"""

import argparse
import json
import sys
import time
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import statistics
import importlib.util


@dataclass
class HypothesisResult:
    """Result of a hypothesis test"""
    slot_id: str
    hypothesis: str
    samples: int
    mean_outcome: float
    std_dev: float
    p_value: float
    baseline: float
    nnp_score: float
    decision: str
    statistical_significance: bool
    execution_time_seconds: float
    timestamp: str
    raw_outcomes: List[float]


class TestHarness:
    """H0M methodology test harness"""

    def __init__(self, slot_id: str, hypothesis: str, script_path: str,
                 samples: int = 30, baseline: float = 0.25):
        self.slot_id = slot_id
        self.hypothesis = hypothesis
        self.script_path = Path(script_path)
        self.samples = samples
        self.baseline = baseline

        # Statistical parameters
        self.alpha = 0.05  # Significance level (p < 0.05)

    def load_hypothesis_function(self) -> Any:
        """Dynamically load hypothesis test function from script"""
        if not self.script_path.exists():
            raise FileNotFoundError(f"Hypothesis script not found: {self.script_path}")

        # Load module
        spec = importlib.util.spec_from_file_location("hypothesis_module", self.script_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get test function (must be named 'run_hypothesis_test')
        if not hasattr(module, 'run_hypothesis_test'):
            raise AttributeError(f"Script must define 'run_hypothesis_test()' function")

        return module.run_hypothesis_test

    def execute_single_sample(self, test_function: Any, sample_id: int) -> float:
        """Execute single hypothesis test sample

        Returns:
            float: Outcome metric (0.0 to 1.0, where 1.0 is perfect)
        """
        try:
            result = test_function(sample_id=sample_id)

            # Validate result format
            if isinstance(result, dict) and 'outcome' in result:
                outcome = float(result['outcome'])
            elif isinstance(result, (int, float)):
                outcome = float(result)
            else:
                raise ValueError(f"Invalid result format: {result}")

            # Clamp to [0, 1]
            return max(0.0, min(1.0, outcome))

        except Exception as e:
            print(f"[WARN] Sample {sample_id} failed: {e}", file=sys.stderr)
            return 0.0  # Failed test = 0 outcome

    def calculate_p_value(self, outcomes: List[float]) -> float:
        """Calculate p-value using one-sample t-test

        H0 (null hypothesis): mean outcome = baseline
        H1 (alternative): mean outcome > baseline
        """
        n = len(outcomes)
        mean = statistics.mean(outcomes)
        std_dev = statistics.stdev(outcomes) if n > 1 else 0.0

        if std_dev == 0:
            # Perfect consistency - highly significant if mean > baseline
            return 0.001 if mean > self.baseline else 1.0

        # T-statistic
        t_stat = (mean - self.baseline) / (std_dev / (n ** 0.5))

        # Approximate p-value (simplified for demonstration)
        # In production, use scipy.stats.t.sf(t_stat, df=n-1)
        if t_stat <= 0:
            return 1.0  # No improvement
        elif t_stat >= 3:
            return 0.001  # Highly significant
        else:
            # Linear approximation
            return max(0.001, 1.0 - (t_stat / 3.0))

    def calculate_nnp(self, mean_outcome: float) -> float:
        """Calculate Net New Performance score

        Formula: NNP = (new_performance - baseline) / (1 - baseline)

        Returns:
            float: NNP score (-inf to 1.0, where 1.0 is perfect improvement)
        """
        if self.baseline >= 1.0:
            return 0.0  # Already perfect baseline

        return (mean_outcome - self.baseline) / (1.0 - self.baseline)

    def make_decision(self, nnp_score: float) -> str:
        """Apply KIO decision logic

        Returns:
            str: "KEEP", "INTEGRATE", or "OMIT"
        """
        if nnp_score >= 0.70:
            return "KEEP"
        elif nnp_score >= 0.40:
            return "INTEGRATE"
        else:
            return "OMIT"

    def run(self) -> HypothesisResult:
        """Execute full hypothesis test with n samples"""
        print(f"[TEST_HARNESS] Starting hypothesis test: {self.slot_id}")
        print(f"[TEST_HARNESS] Hypothesis: {self.hypothesis}")
        print(f"[TEST_HARNESS] Samples: {self.samples}")
        print(f"[TEST_HARNESS] Baseline: {self.baseline}")

        start_time = time.time()

        # Load hypothesis function
        test_function = self.load_hypothesis_function()

        # Execute all samples
        outcomes = []
        for i in range(1, self.samples + 1):
            outcome = self.execute_single_sample(test_function, i)
            outcomes.append(outcome)

            if i % 10 == 0:
                print(f"[PROGRESS] {i}/{self.samples} samples completed", file=sys.stderr)

        # Calculate statistics
        mean_outcome = statistics.mean(outcomes)
        std_dev = statistics.stdev(outcomes) if len(outcomes) > 1 else 0.0
        p_value = self.calculate_p_value(outcomes)
        nnp_score = self.calculate_nnp(mean_outcome)
        decision = self.make_decision(nnp_score)

        execution_time = time.time() - start_time

        # Statistical significance
        is_significant = (p_value < self.alpha) and (mean_outcome > self.baseline)

        result = HypothesisResult(
            slot_id=self.slot_id,
            hypothesis=self.hypothesis,
            samples=self.samples,
            mean_outcome=round(mean_outcome, 4),
            std_dev=round(std_dev, 4),
            p_value=round(p_value, 4),
            baseline=self.baseline,
            nnp_score=round(nnp_score, 4),
            decision=decision,
            statistical_significance=is_significant,
            execution_time_seconds=round(execution_time, 2),
            timestamp=datetime.utcnow().isoformat() + 'Z',
            raw_outcomes=outcomes
        )

        # Print summary
        print(f"\n{'='*60}")
        print(f"  Hypothesis Test Complete: {self.slot_id}")
        print(f"{'='*60}")
        print(f"Mean Outcome:    {result.mean_outcome:.4f}")
        print(f"Std Dev:         {result.std_dev:.4f}")
        print(f"P-Value:         {result.p_value:.4f} {'✓' if is_significant else '✗'}")
        print(f"NNP Score:       {result.nnp_score:.4f}")
        print(f"Decision:        {result.decision}")
        print(f"Execution Time:  {result.execution_time_seconds:.2f}s")
        print(f"{'='*60}\n")

        return result

    def save_result(self, result: HypothesisResult, output_path: str) -> None:
        """Save result to JSON file"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(asdict(result), f, indent=2)

        print(f"[TEST_HARNESS] Result saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="AiDSM Test Harness - H0M Methodology Implementation"
    )
    parser.add_argument('--slot-id', required=True, help='Slot identifier')
    parser.add_argument('--hypothesis', required=True, help='Hypothesis description')
    parser.add_argument('--script', required=True, help='Path to hypothesis test script')
    parser.add_argument('--output', required=True, help='Output JSON file path')
    parser.add_argument('--samples', type=int, default=30, help='Number of samples (default: 30)')
    parser.add_argument('--baseline', type=float, default=0.25, help='Baseline performance (default: 0.25)')

    args = parser.parse_args()

    try:
        # Create test harness
        harness = TestHarness(
            slot_id=args.slot_id,
            hypothesis=args.hypothesis,
            script_path=args.script,
            samples=args.samples,
            baseline=args.baseline
        )

        # Run test
        result = harness.run()

        # Save result
        harness.save_result(result, args.output)

        # Exit with appropriate code
        sys.exit(0 if result.statistical_significance else 1)

    except Exception as e:
        print(f"[ERROR] Test harness failed: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()
