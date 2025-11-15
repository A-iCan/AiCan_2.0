#!/usr/bin/env python3
"""
NNP (Net New Positive) Score Validator

Calculates and validates NNP scores to prevent regression.
Based on AiDSM KIO framework (Keep/Integrate/Omit).

NNP Scoring:
- ≥ 0.70: KEEP (production-ready)
- 0.40-0.69: INTEGRATE (needs work)
- < 0.40: OMIT (significant issues)
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Tuple


class NNPValidator:
    """Validate NNP scores to prevent regression."""

    def __init__(self):
        self.repo_root = Path.cwd()
        self.baseline_file = self.repo_root / '.nnp-baseline.json'
        self.current_metrics = {}
        self.baseline_metrics = {}

    def calculate_coverage(self) -> float:
        """Calculate test coverage percentage."""
        try:
            # Run pytest with coverage
            result = subprocess.run(
                ['python3', '-m', 'pytest', '--cov=aican', '--cov-report=json', '--quiet'],
                capture_output=True,
                text=True,
                timeout=120
            )

            # Read coverage report
            coverage_file = self.repo_root / 'coverage.json'
            if coverage_file.exists():
                with open(coverage_file) as f:
                    data = json.load(f)
                    return data['totals']['percent_covered']

        except Exception as e:
            print(f"⚠️  Could not calculate coverage: {e}")

        return 0.0

    def calculate_functional_percentage(self) -> Tuple[int, int, float]:
        """Calculate percentage of functional vs stub agents."""
        agents_dir = self.repo_root / 'aican' / 'agents'

        if not agents_dir.exists():
            return 0, 0, 0.0

        total_agents = 0
        functional_agents = 0

        for agent_file in agents_dir.glob('*.py'):
            if agent_file.name.startswith('__'):
                continue

            total_agents += 1

            # Count lines of code (excluding comments and blanks)
            try:
                with open(agent_file) as f:
                    lines = [
                        line.strip()
                        for line in f.readlines()
                        if line.strip() and not line.strip().startswith('#')
                    ]

                    # Agents with >500 lines likely functional
                    if len(lines) > 500:
                        functional_agents += 1

            except Exception:
                continue

        functional_percentage = (functional_agents / total_agents * 100) if total_agents > 0 else 0.0

        return total_agents, functional_agents, functional_percentage

    def calculate_test_quality(self) -> Tuple[int, int, float]:
        """Calculate percentage of functional vs trivial tests."""
        tests_dir = self.repo_root / 'tests'

        if not tests_dir.exists():
            return 0, 0, 0.0

        total_tests = 0
        functional_tests = 0

        for test_file in tests_dir.glob('**/*.py'):
            try:
                content = test_file.read_text()
            except Exception:
                continue

            # Find all test functions
            import re
            test_functions = re.findall(r'def (test_\w+)', content)

            for test_name in test_functions:
                total_tests += 1

                # Extract test body
                pattern = rf'def {test_name}\(.*?\):.*?(?=\n    def |\nclass |\Z)'
                match = re.search(pattern, content, re.DOTALL)

                if match:
                    test_body = match.group(0)

                    # Check if functional (not just imports/asserts)
                    trivial_patterns = [
                        r'^\s*import \w+\s*$',
                        r'^\s*assert.*is not None\s*$',
                        r'^\s*assert True\s*$',
                        r'^\s*pass\s*$',
                    ]

                    is_trivial = any(
                        re.search(pattern, test_body, re.MULTILINE)
                        for pattern in trivial_patterns
                    )

                    if not is_trivial and len(test_body) > 100:
                        functional_tests += 1

        functional_percentage = (functional_tests / total_tests * 100) if total_tests > 0 else 0.0

        return total_tests, functional_tests, functional_percentage

    def calculate_nnp_score(self) -> Dict:
        """Calculate NNP score based on multiple metrics."""
        # Get coverage
        coverage = self.calculate_coverage()

        # Get agent functionality
        total_agents, functional_agents, functional_percentage = self.calculate_functional_percentage()

        # Get test quality
        total_tests, functional_tests, test_quality_percentage = self.calculate_test_quality()

        # Calculate NNP score
        # Weights: Functionality (50%), Coverage (30%), Test Quality (20%)
        nnp_score = (
            (functional_percentage / 100) * 0.5 +
            (coverage / 100) * 0.3 +
            (test_quality_percentage / 100) * 0.2
        )

        metrics = {
            'nnp_score': round(nnp_score, 3),
            'coverage': round(coverage, 1),
            'total_agents': total_agents,
            'functional_agents': functional_agents,
            'functional_percentage': round(functional_percentage, 1),
            'total_tests': total_tests,
            'functional_tests': functional_tests,
            'test_quality_percentage': round(test_quality_percentage, 1),
        }

        self.current_metrics = metrics
        return metrics

    def load_baseline(self) -> Dict:
        """Load baseline metrics if they exist."""
        if self.baseline_file.exists():
            with open(self.baseline_file) as f:
                self.baseline_metrics = json.load(f)
                return self.baseline_metrics

        return {}

    def save_baseline(self):
        """Save current metrics as new baseline."""
        with open(self.baseline_file, 'w') as f:
            json.dump(self.current_metrics, f, indent=2)

    def check_regression(self) -> bool:
        """Check if there's regression compared to baseline."""
        if not self.baseline_metrics:
            print("ℹ️  No baseline found. Current metrics will become baseline.")
            return True

        # Check for regression
        current_nnp = self.current_metrics['nnp_score']
        baseline_nnp = self.baseline_metrics.get('nnp_score', 0)

        # Allow small fluctuations (±0.05)
        regression_threshold = -0.05

        nnp_delta = current_nnp - baseline_nnp

        if nnp_delta < regression_threshold:
            print(f"\n❌ REGRESSION DETECTED:")
            print(f"   NNP Score: {baseline_nnp:.3f} → {current_nnp:.3f} (Δ {nnp_delta:+.3f})")
            print(f"\n   Breakdown:")

            # Show which metrics regressed
            for metric in ['coverage', 'functional_percentage', 'test_quality_percentage']:
                current = self.current_metrics[metric]
                baseline = self.baseline_metrics.get(metric, 0)
                delta = current - baseline

                if delta < -5:  # 5% regression threshold
                    print(f"   ❌ {metric}: {baseline:.1f}% → {current:.1f}% (Δ {delta:+.1f}%)")
                else:
                    print(f"   ✅ {metric}: {baseline:.1f}% → {current:.1f}% (Δ {delta:+.1f}%)")

            return False

        elif nnp_delta > 0:
            print(f"\n✅ IMPROVEMENT:")
            print(f"   NNP Score: {baseline_nnp:.3f} → {current_nnp:.3f} (Δ {nnp_delta:+.3f})")
        else:
            print(f"\n✅ NO REGRESSION:")
            print(f"   NNP Score: {current_nnp:.3f} (stable)")

        return True

    def print_report(self):
        """Print NNP report."""
        metrics = self.current_metrics
        nnp = metrics['nnp_score']

        print("\n📊 NNP SCORE REPORT")
        print("=" * 60)

        # Overall score
        if nnp >= 0.70:
            status = "✅ KEEP - Production-ready"
            color = "green"
        elif nnp >= 0.40:
            status = "⚠️  INTEGRATE - Needs improvement"
            color = "yellow"
        else:
            status = "❌ OMIT - Significant issues"
            color = "red"

        print(f"\nOverall NNP Score: {nnp:.3f} - {status}")

        # Detailed metrics
        print(f"\nDetailed Metrics:")
        print(f"  Coverage:          {metrics['coverage']:.1f}% (weight: 30%)")
        print(f"  Functionality:     {metrics['functional_agents']}/{metrics['total_agents']} agents "
              f"({metrics['functional_percentage']:.1f}%, weight: 50%)")
        print(f"  Test Quality:      {metrics['functional_tests']}/{metrics['total_tests']} tests "
              f"({metrics['test_quality_percentage']:.1f}%, weight: 20%)")

        # NNP breakdown
        print(f"\nNNP Breakdown:")
        print(f"  Coverage contribution:      {metrics['coverage']/100*0.3:.3f}")
        print(f"  Functionality contribution: {metrics['functional_percentage']/100*0.5:.3f}")
        print(f"  Test quality contribution:  {metrics['test_quality_percentage']/100*0.2:.3f}")
        print(f"  {'─' * 40}")
        print(f"  Total:                      {nnp:.3f}")

        # Recommendations
        print(f"\nRecommendations:")
        if nnp < 0.40:
            print("  - System needs significant work before production")
            print("  - Focus on implementing functional agents")
            print("  - Convert trivial tests to functional tests")
        elif nnp < 0.70:
            print("  - System has good foundation but needs refinement")
            print("  - Improve test coverage and quality")
            print("  - Complete partial agent implementations")
        else:
            print("  - System meets production quality standards")
            print("  - Maintain current quality levels")
            print("  - Consider external audit for validation")

        print("=" * 60)

    def run(self) -> int:
        """Run NNP validation."""
        print("📊 Running NNP Score Validation...")

        # Calculate current metrics
        metrics = self.calculate_nnp_score()

        # Load baseline
        self.load_baseline()

        # Check regression
        no_regression = self.check_regression()

        # Print report
        self.print_report()

        # Save new baseline if no regression
        if no_regression:
            self.save_baseline()
            print("\n✅ NNP validation passed. Baseline updated.")
            return 0
        else:
            print("\n❌ NNP validation failed. Regression detected.")
            print("   Fix regressions before committing.")
            return 1


if __name__ == '__main__':
    validator = NNPValidator()
    sys.exit(validator.run())
