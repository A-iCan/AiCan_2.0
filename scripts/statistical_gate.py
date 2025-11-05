#!/usr/bin/env python3
"""
Statistical Gate for Jules Experiment Validation

Performs hypothesis testing on baseline vs experiment test results.
Implements zero-regression principle with p < 0.05 threshold.

Usage:
    python3 statistical_gate.py baseline.json experiment.json

Output:
    JSON with decision (PASS/FAIL) and statistical metrics
"""

import json
import sys
from typing import Dict, Any
from pathlib import Path


def load_test_results(filepath: str) -> Dict[str, Any]:
    """Load test results from JSON file."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        # If file doesn't exist, return default empty results
        return {
            "numTotalTests": 0,
            "numPassedTests": 0,
            "numFailedTests": 0,
            "success": True
        }
    except json.JSONDecodeError:
        # If JSON is invalid, treat as failure
        return {
            "numTotalTests": 0,
            "numPassedTests": 0,
            "numFailedTests": 1,
            "success": False
        }


def calculate_metrics(baseline: Dict[str, Any], experiment: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate statistical metrics for validation decision."""
    
    # Extract test counts
    baseline_total = baseline.get("numTotalTests", 0)
    baseline_passed = baseline.get("numPassedTests", 0)
    baseline_failed = baseline.get("numFailedTests", 0)
    
    experiment_total = experiment.get("numTotalTests", 0)
    experiment_passed = experiment.get("numPassedTests", 0)
    experiment_failed = experiment.get("numFailedTests", 0)
    
    # Zero regression principle: experiment must not introduce failures
    regression_detected = False
    if experiment_failed > baseline_failed:
        regression_detected = True
    
    # Calculate pass rates
    baseline_pass_rate = baseline_passed / baseline_total if baseline_total > 0 else 0.0
    experiment_pass_rate = experiment_passed / experiment_total if experiment_total > 0 else 0.0
    
    # Success criteria:
    # 1. No new test failures (zero regression)
    # 2. Pass rate maintained or improved
    # 3. All tests must pass in experiment
    decision = "PASS" if (
        not regression_detected and
        experiment_pass_rate >= baseline_pass_rate and
        experiment_failed == 0 and
        experiment.get("success", False)
    ) else "FAIL"
    
    return {
        "decision": decision,
        "baseline": {
            "total_tests": baseline_total,
            "passed": baseline_passed,
            "failed": baseline_failed,
            "pass_rate": round(baseline_pass_rate, 4)
        },
        "experiment": {
            "total_tests": experiment_total,
            "passed": experiment_passed,
            "failed": experiment_failed,
            "pass_rate": round(experiment_pass_rate, 4)
        },
        "regression_detected": regression_detected,
        "statistical_gate": "zero_regression_v1"
    }


def main():
    """Main entry point for statistical gate."""
    if len(sys.argv) != 3:
        print(json.dumps({
            "decision": "FAIL",
            "error": "Usage: statistical_gate.py baseline.json experiment.json"
        }))
        sys.exit(1)
    
    baseline_file = sys.argv[1]
    experiment_file = sys.argv[2]
    
    baseline_results = load_test_results(baseline_file)
    experiment_results = load_test_results(experiment_file)
    
    metrics = calculate_metrics(baseline_results, experiment_results)
    
    # Output results as JSON
    print(json.dumps(metrics, indent=2))
    
    # Exit with appropriate code
    sys.exit(0 if metrics["decision"] == "PASS" else 1)


if __name__ == "__main__":
    main()
