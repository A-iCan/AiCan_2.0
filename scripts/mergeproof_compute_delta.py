#!/usr/bin/env python3
"""
Compute delta between baseline and post-sprint MergeProof harness outputs.

Usage:
    python scripts/mergeproof_compute_delta.py \
        --baseline _generated/mergeproof_baseline.json \
        --after _generated/mergeproof_post_sprint.json
"""

import argparse
import json
import sys
from pathlib import Path


def load_json(path: Path) -> dict:
    """Load JSON file."""
    if not path.exists():
        print(f"❌ Error: File not found: {path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in {path}: {e}", file=sys.stderr)
        sys.exit(1)


def extract_metrics(summary: dict) -> dict:
    """
    Extract test metrics from harness output.
    
    Adapts to different possible formats:
    - { "total_tests": ..., "passed": ..., "failed": ..., "errors": ... }
    - { "summary": { "total": ..., "passed": ..., "failed": ... } }
    """
    # Try direct format first
    if "total_tests" in summary:
        return {
            "total_tests": summary.get("total_tests", 0),
            "passed": summary.get("passed", 0),
            "failed": summary.get("failed", 0),
            "errors": summary.get("errors", 0),
        }
    
    # Try nested format
    if "summary" in summary:
        s = summary["summary"]
        return {
            "total_tests": s.get("total", s.get("total_tests", 0)),
            "passed": s.get("passed", 0),
            "failed": s.get("failed", 0),
            "errors": s.get("errors", 0),
        }
    
    # Try other common keys
    if "tests" in summary:
        tests = summary["tests"]
        return {
            "total_tests": tests.get("total", 0),
            "passed": tests.get("passed", 0),
            "failed": tests.get("failed", 0),
            "errors": tests.get("errors", 0),
        }
    
    # Fallback: assume keys might be directly in root
    return {
        "total_tests": summary.get("total", summary.get("total_tests", 0)),
        "passed": summary.get("passed", 0),
        "failed": summary.get("failed", 0),
        "errors": summary.get("errors", 0),
    }


def compute_delta(baseline: dict, after: dict) -> dict:
    """Compute delta between baseline and after metrics."""
    b = extract_metrics(baseline)
    a = extract_metrics(after)
    
    return {
        "total_tests": {"before": b["total_tests"], "after": a["total_tests"], "delta": a["total_tests"] - b["total_tests"]},
        "passed": {"before": b["passed"], "after": a["passed"], "delta": a["passed"] - b["passed"]},
        "failed": {"before": b["failed"], "after": a["failed"], "delta": a["failed"] - b["failed"]},
        "errors": {"before": b["errors"], "after": a["errors"], "delta": a["errors"] - b["errors"]},
    }


def print_delta_table(delta: dict):
    """Print human-readable delta table."""
    print("MergeProof Internal Case Study Delta")
    print("=" * 50)
    print()
    
    # Total tests
    print(f"Total tests: {delta['total_tests']['before']} → {delta['total_tests']['after']} (Δ {delta['total_tests']['delta']:+d})")
    
    # Passed
    print(f"Passed     : {delta['passed']['before']} → {delta['passed']['after']} (Δ {delta['passed']['delta']:+d})")
    
    # Failed
    failed_delta = delta['failed']['delta']
    if failed_delta < 0:
        print(f"Failed     : {delta['failed']['before']} → {delta['failed']['after']} (Δ {failed_delta:+d}) ✅ IMPROVEMENT")
    else:
        print(f"Failed     : {delta['failed']['before']} → {delta['failed']['after']} (Δ {failed_delta:+d})")
    
    # Errors
    errors_delta = delta['errors']['delta']
    if errors_delta < 0:
        print(f"Errors     : {delta['errors']['before']} → {delta['errors']['after']} (Δ {errors_delta:+d}) ✅ IMPROVEMENT")
    else:
        print(f"Errors     : {delta['errors']['before']} → {delta['errors']['after']} (Δ {errors_delta:+d})")
    
    print()
    
    # Pass rate
    if delta['total_tests']['after'] > 0:
        pass_rate_before = (delta['passed']['before'] / delta['total_tests']['before'] * 100) if delta['total_tests']['before'] > 0 else 0
        pass_rate_after = (delta['passed']['after'] / delta['total_tests']['after'] * 100) if delta['total_tests']['after'] > 0 else 0
        pass_rate_delta = pass_rate_after - pass_rate_before
        print(f"Pass rate  : {pass_rate_before:.1f}% → {pass_rate_after:.1f}% (Δ {pass_rate_delta:+.1f}%)")
        if pass_rate_delta > 0:
            print("   ✅ IMPROVEMENT")


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute delta between baseline and post-sprint MergeProof harness outputs")
    parser.add_argument("--baseline", required=True, type=Path, help="Path to baseline JSON file")
    parser.add_argument("--after", required=True, type=Path, help="Path to after JSON file")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of table")
    
    args = parser.parse_args()
    
    # Load files
    baseline_data = load_json(args.baseline)
    after_data = load_json(args.after)
    
    # Compute delta
    delta = compute_delta(baseline_data, after_data)
    
    # Output
    if args.json:
        print(json.dumps(delta, indent=2))
    else:
        print_delta_table(delta)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
