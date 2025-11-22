#!/usr/bin/env python3
"""
Compute delta between baseline and post-sprint MergeProof harness results.

Usage:
    python scripts/mergeproof_compute_delta.py [--baseline PATH] [--post PATH] [--output PATH]

If paths not provided, defaults to:
    --baseline: _generated/mergeproof_baseline.json
    --post: _generated/mergeproof_post_sprint.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file, handling missing file gracefully."""
    if not path.exists():
        print(f"❌ Error: File not found: {path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in {path}: {e}", file=sys.stderr)
        sys.exit(1)


def extract_metrics(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract metrics from harness output.
    
    Handles multiple possible formats:
    - Direct summary object
    - Nested under 'summary' key
    - Nested under 'results' key
    """
    # Try direct access first
    if "total_tests" in data:
        return {
            "total_tests": data.get("total_tests", 0),
            "passed": data.get("passed", 0),
            "failed": data.get("failed", 0),
            "errors": data.get("errors", 0),
            "skipped": data.get("skipped", 0),
            "duration": data.get("duration", 0.0),
            "coverage": data.get("coverage", None),
        }
    
    # Try nested under 'summary'
    if "summary" in data:
        summary = data["summary"]
        return {
            "total_tests": summary.get("total_tests", 0),
            "passed": summary.get("passed", 0),
            "failed": summary.get("failed", 0),
            "errors": summary.get("errors", 0),
            "skipped": summary.get("skipped", 0),
            "duration": summary.get("duration", 0.0),
            "coverage": summary.get("coverage", None),
        }
    
    # Try nested under 'results'
    if "results" in data:
        results = data["results"]
        return {
            "total_tests": results.get("total_tests", 0),
            "passed": results.get("passed", 0),
            "failed": results.get("failed", 0),
            "errors": results.get("errors", 0),
            "skipped": results.get("skipped", 0),
            "duration": results.get("duration", 0.0),
            "coverage": results.get("coverage", None),
        }
    
    # Fallback: try to infer from common keys
    return {
        "total_tests": data.get("total_tests", data.get("tests", 0)),
        "passed": data.get("passed", data.get("passes", 0)),
        "failed": data.get("failed", data.get("failures", 0)),
        "errors": data.get("errors", 0),
        "skipped": data.get("skipped", 0),
        "duration": data.get("duration", data.get("time", 0.0)),
        "coverage": data.get("coverage", None),
    }


def compute_delta(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """Compute delta between before and after metrics."""
    delta = {}
    
    for key in ["total_tests", "passed", "failed", "errors", "skipped"]:
        before_val = before.get(key, 0)
        after_val = after.get(key, 0)
        delta[key] = after_val - before_val
    
    # Duration delta
    before_duration = before.get("duration", 0.0)
    after_duration = after.get("duration", 0.0)
    delta["duration"] = after_duration - before_duration
    
    # Coverage delta (if available)
    before_coverage = before.get("coverage")
    after_coverage = after.get("coverage")
    if before_coverage is not None and after_coverage is not None:
        try:
            before_pct = float(before_coverage) if isinstance(before_coverage, (int, float, str)) else None
            after_pct = float(after_coverage) if isinstance(after_coverage, (int, float, str)) else None
            if before_pct is not None and after_pct is not None:
                delta["coverage"] = after_pct - before_pct
        except (ValueError, TypeError):
            delta["coverage"] = None
    else:
        delta["coverage"] = None
    
    return delta


def format_delta(key: str, before: Any, after: Any, delta: Any) -> str:
    """Format a single delta metric for display."""
    if isinstance(before, float) or isinstance(after, float) or isinstance(delta, float):
        return f"{key:20s}: {before:8.2f} → {after:8.2f} ({delta:+.2f})"
    else:
        return f"{key:20s}: {before:8d} → {after:8d} ({delta:+d})"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute delta between baseline and post-sprint MergeProof harness results"
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=Path("_generated/mergeproof_baseline.json"),
        help="Path to baseline JSON file",
    )
    parser.add_argument(
        "--post",
        type=Path,
        default=Path("_generated/mergeproof_post_sprint.json"),
        help="Path to post-sprint JSON file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Path to output JSON file (optional)",
    )
    
    args = parser.parse_args()
    
    # Load data
    before_data = load_json(args.baseline)
    after_data = load_json(args.post)
    
    # Extract metrics
    before_metrics = extract_metrics(before_data)
    after_metrics = extract_metrics(after_data)
    
    # Compute delta
    delta = compute_delta(before_metrics, after_metrics)
    
    # Print results
    print("=" * 70)
    print("MergeProof Internal Case Study Delta")
    print("=" * 70)
    print()
    print(f"Baseline: {args.baseline}")
    print(f"Post-Sprint: {args.post}")
    print()
    print("-" * 70)
    print(f"{'Metric':<20s} {'Before':>10s} {'After':>10s} {'Delta':>10s}")
    print("-" * 70)
    
    for key in ["total_tests", "passed", "failed", "errors", "skipped"]:
        before_val = before_metrics.get(key, 0)
        after_val = after_metrics.get(key, 0)
        delta_val = delta.get(key, 0)
        print(format_delta(key, before_val, after_val, delta_val))
    
    # Duration
    before_duration = before_metrics.get("duration", 0.0)
    after_duration = after_metrics.get("duration", 0.0)
    duration_delta = delta.get("duration", 0.0)
    print(format_delta("duration (s)", before_duration, after_duration, duration_delta))
    
    # Coverage (if available)
    before_coverage = before_metrics.get("coverage")
    after_coverage = after_metrics.get("coverage")
    coverage_delta = delta.get("coverage")
    if coverage_delta is not None:
        before_pct = before_coverage if isinstance(before_coverage, (int, float)) else 0.0
        after_pct = after_coverage if isinstance(after_coverage, (int, float)) else 0.0
        print(format_delta("coverage (%)", before_pct, after_pct, coverage_delta))
    else:
        print(f"{'coverage (%)':<20s}: {'N/A':>10s} {'N/A':>10s} {'N/A':>10s}")
    
    print("-" * 70)
    print()
    
    # Summary
    print("Summary:")
    if delta.get("total_tests", 0) > 0:
        print(f"  ✅ Added {delta['total_tests']} test(s)")
    elif delta.get("total_tests", 0) < 0:
        print(f"  ⚠️  Removed {abs(delta['total_tests'])} test(s)")
    else:
        print(f"  ➡️  No change in total tests")
    
    if delta.get("failed", 0) < 0:
        print(f"  ✅ Fixed {abs(delta['failed'])} failing test(s)")
    elif delta.get("failed", 0) > 0:
        print(f"  ⚠️  Introduced {delta['failed']} failing test(s)")
    else:
        print(f"  ➡️  No change in failing tests")
    
    if delta.get("errors", 0) < 0:
        print(f"  ✅ Fixed {abs(delta['errors'])} error(s)")
    elif delta.get("errors", 0) > 0:
        print(f"  ⚠️  Introduced {delta['errors']} error(s)")
    else:
        print(f"  ➡️  No change in errors")
    
    if coverage_delta is not None and coverage_delta > 0:
        print(f"  ✅ Increased coverage by {coverage_delta:.2f}%")
    elif coverage_delta is not None and coverage_delta < 0:
        print(f"  ⚠️  Decreased coverage by {abs(coverage_delta):.2f}%")
    elif coverage_delta is not None:
        print(f"  ➡️  No change in coverage")
    
    print()
    
    # Output JSON if requested
    if args.output:
        output_data = {
            "baseline": before_metrics,
            "post_sprint": after_metrics,
            "delta": delta,
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2)
        print(f"✅ Delta data written to: {args.output}")


if __name__ == "__main__":
    main()

