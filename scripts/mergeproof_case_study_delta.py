#!/usr/bin/env python3
"""
MergeProof Case Study Delta Script

Computes Δ metrics between baseline and post-sprint test runs.
This is the single source of truth for internal MergeProof claims.

Usage:
    python3 scripts/mergeproof_case_study_delta.py \
        --baseline DevAge/monetization/_generated/mergeproof_test_run_baseline.json \
        --post-sprint DevAge/monetization/_generated/mergeproof_test_run_post_sprint.json \
        --output DevAge/monetization/_generated/mergeproof_delta.json

Output format:
    {
        "baseline": {...},
        "post_sprint": {...},
        "delta": {
            "total_tests": +36,
            "tests_passed": +42,
            "tests_failed": -5,
            "import_errors": -17,
            "runtime_sec": -2.3,
            "pass_rate_percent": +12.5
        },
        "timestamp": "2025-11-21T08:23:15Z"
    }
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file, raise on error."""
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERROR: File not found: {path}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in {path}: {e}", file=sys.stderr)
        sys.exit(1)


def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert to int."""
    try:
        if value is None:
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert to float."""
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def compute_delta(baseline: Dict[str, Any], post_sprint: Dict[str, Any]) -> Dict[str, Any]:
    """Compute delta metrics between baseline and post-sprint runs."""
    
    # Extract metrics with safe defaults
    baseline_total = safe_int(baseline.get("total_tests", 0))
    baseline_passed = safe_int(baseline.get("tests_passed", 0))
    baseline_failed = safe_int(baseline.get("tests_failed", 0))
    baseline_import_errors = safe_int(baseline.get("import_errors", 0))
    baseline_runtime = safe_float(baseline.get("runtime_sec", 0.0))
    
    post_total = safe_int(post_sprint.get("total_tests", 0))
    post_passed = safe_int(post_sprint.get("tests_passed", 0))
    post_failed = safe_int(post_sprint.get("tests_failed", 0))
    post_import_errors = safe_int(post_sprint.get("import_errors", 0))
    post_runtime = safe_float(post_sprint.get("runtime_sec", 0.0))
    
    # Compute pass rates
    baseline_pass_rate = (baseline_passed / baseline_total * 100.0) if baseline_total > 0 else 0.0
    post_pass_rate = (post_passed / post_total * 100.0) if post_total > 0 else 0.0
    
    # Compute deltas
    delta = {
        "total_tests": post_total - baseline_total,
        "tests_passed": post_passed - baseline_passed,
        "tests_failed": post_failed - baseline_failed,
        "import_errors": post_import_errors - baseline_import_errors,
        "runtime_sec": round(post_runtime - baseline_runtime, 2),
        "pass_rate_percent": round(post_pass_rate - baseline_pass_rate, 2)
    }
    
    return delta


def format_output(baseline: Dict[str, Any], post_sprint: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Format complete output structure."""
    return {
        "baseline": baseline,
        "post_sprint": post_sprint,
        "delta": delta,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "computed_by": "mergeproof_case_study_delta.py"
    }


def print_summary(delta: Dict[str, Any]) -> None:
    """Print human-readable summary."""
    print("\n" + "=" * 60)
    print("MERGEPROOF CASE STUDY DELTA")
    print("=" * 60)
    print(f"\n📊 Test Metrics:")
    print(f"   Total Tests:        {delta['total_tests']:+.0f}")
    print(f"   Tests Passed:       {delta['tests_passed']:+.0f}")
    print(f"   Tests Failed:       {delta['tests_failed']:+.0f}")
    print(f"   Import Errors:      {delta['import_errors']:+.0f}")
    print(f"   Runtime:            {delta['runtime_sec']:+.2f}s")
    print(f"   Pass Rate:          {delta['pass_rate_percent']:+.2f}%")
    print("\n" + "=" * 60)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute Δ metrics between baseline and post-sprint MergeProof test runs."
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        required=True,
        help="Path to baseline JSON (mergeproof_test_run_baseline.json)"
    )
    parser.add_argument(
        "--post-sprint",
        type=Path,
        required=True,
        help="Path to post-sprint JSON (mergeproof_test_run_post_sprint.json)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional: write delta JSON to file"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print human-readable summary"
    )
    
    args = parser.parse_args()
    
    # Load JSON files
    baseline = load_json(args.baseline)
    post_sprint = load_json(args.post_sprint)
    
    # Compute delta
    delta = compute_delta(baseline, post_sprint)
    
    # Format output
    output = format_output(baseline, post_sprint, delta)
    
    # Print summary if requested
    if args.summary:
        print_summary(delta)
    
    # Write output if requested
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)
        print(f"\n✅ Delta written to: {args.output}")
    else:
        # Print JSON to stdout
        print(json.dumps(output, indent=2))
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

