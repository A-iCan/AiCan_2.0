#!/usr/bin/env python3
"""
Python Import Smoke Test Script

Tests whether Python agents can be imported successfully.
Used by python-agent-dependency-fix experiment.
"""

import argparse
import json
import sys
from pathlib import Path


def test_baseline_imports():
    """Test current import state (expected to fail on anthropic)"""
    errors = []
    success_count = 0

    # Test core imports that should work
    try:
        from aican.domain.models import LeadRecord, OpportunityRecord
        success_count += 1
    except Exception as e:
        errors.append(f"domain.models: {e}")

    # Test BXS agent (expected to fail)
    try:
        from aican.agents.bxs import BXSAgent, BXSConfig
        success_count += 1
    except Exception as e:
        errors.append(f"agents.bxs: {e}")

    # Calculate metrics
    total_tests = 2
    error_rate = len(errors) / total_tests
    pass_rate = success_count / total_tests

    return {
        "test_pass_rate": pass_rate,
        "error_rate": error_rate,
        "success_count": success_count,
        "total_tests": total_tests,
    }, errors


def test_candidate_imports():
    """Test import state after fixes (should pass)"""
    # For now, same as baseline (fixes not applied yet)
    return test_baseline_imports()


def main():
    parser = argparse.ArgumentParser(description="Test Python imports")
    parser.add_argument("--mode", choices=["baseline", "candidate"], required=True)
    args = parser.parse_args()

    print(f"[Python Imports] Testing {args.mode} imports...")

    if args.mode == "baseline":
        metrics, errors = test_baseline_imports()
        output_file = ".aican/baseline/python_imports_metrics.json"
    else:
        metrics, errors = test_candidate_imports()
        output_file = ".aican/candidates/python_imports_metrics.json"

    # Report errors
    if errors:
        print(f"[Python Imports] Errors detected:")
        for error in errors:
            print(f"  - {error}")

    # Write metrics
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w") as f:
        json.dump(metrics, f, indent=2)

    print(f"[Python Imports] Metrics: {metrics}")
    print(f"[Python Imports] Written to: {output_path}")
    print(f"[Python Imports] ✓ Complete")


if __name__ == "__main__":
    main()
