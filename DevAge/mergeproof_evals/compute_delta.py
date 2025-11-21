#!/usr/bin/env python3
"""
Compute delta between baseline and post-sprint harness JSON artifacts.

Usage:
    python mergeproof_evals/compute_delta.py \
        --baseline mergeproof_evals/mergeproof_case_baseline.json \
        --post mergeproof_evals/mergeproof_case_post_sprint.json \
        --output mergeproof_evals/delta_summary.json

Per CG directive: Internal case study must pull numbers from this script,
not hard-coded values.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file, return dict."""
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        sys.stderr.write(f"[ERROR] compute_delta: file not found: {path}\n")
        sys.exit(1)
    except json.JSONDecodeError as e:
        sys.stderr.write(f"[ERROR] compute_delta: invalid JSON in {path}: {e}\n")
        sys.exit(1)


def compute_delta(baseline: Dict[str, Any], post: Dict[str, Any]) -> Dict[str, Any]:
    """Compute delta metrics between baseline and post-sprint."""
    metrics = [
        "total",
        "passed",
        "failed",
        "skipped",
        "errors",
        "import_errors",
        "duration_seconds",
    ]
    
    delta: Dict[str, Any] = {
        "baseline": {},
        "post": {},
        "delta": {},
        "percent_change": {},
    }
    
    for metric in metrics:
        baseline_val = baseline.get(metric, 0)
        post_val = post.get(metric, 0)
        
        delta["baseline"][metric] = baseline_val
        delta["post"][metric] = post_val
        delta["delta"][metric] = post_val - baseline_val
        
        # Percent change (avoid division by zero)
        if baseline_val != 0:
            delta["percent_change"][metric] = ((post_val - baseline_val) / baseline_val) * 100
        else:
            delta["percent_change"][metric] = float("inf") if post_val > 0 else 0.0
    
    # Pass rate
    baseline_total = baseline.get("total", 0)
    post_total = post.get("total", 0)
    
    baseline_pass_rate = (baseline.get("passed", 0) / baseline_total * 100) if baseline_total > 0 else 0.0
    post_pass_rate = (post.get("passed", 0) / post_total * 100) if post_total > 0 else 0.0
    
    delta["baseline"]["pass_rate_percent"] = baseline_pass_rate
    delta["post"]["pass_rate_percent"] = post_pass_rate
    delta["delta"]["pass_rate_percent"] = post_pass_rate - baseline_pass_rate
    
    return delta


def format_summary(delta: Dict[str, Any]) -> str:
    """Format delta summary as human-readable text."""
    lines = [
        "=== MergeProof Case Study Delta Summary ===",
        "",
        "BASELINE:",
        f"  Total tests: {delta['baseline'].get('total', 0)}",
        f"  Passed: {delta['baseline'].get('passed', 0)}",
        f"  Failed: {delta['baseline'].get('failed', 0)}",
        f"  Pass rate: {delta['baseline'].get('pass_rate_percent', 0.0):.2f}%",
        "",
        "POST-SPRINT:",
        f"  Total tests: {delta['post'].get('total', 0)}",
        f"  Passed: {delta['post'].get('passed', 0)}",
        f"  Failed: {delta['post'].get('failed', 0)}",
        f"  Pass rate: {delta['post'].get('pass_rate_percent', 0.0):.2f}%",
        "",
        "DELTA:",
        f"  Tests changed: {delta['delta'].get('total', 0)}",
        f"  Passes changed: {delta['delta'].get('passed', 0)}",
        f"  Failures changed: {delta['delta'].get('failed', 0)}",
        f"  Pass rate change: {delta['delta'].get('pass_rate_percent', 0.0):+.2f}%",
    ]
    
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute delta between baseline and post-sprint harness JSON artifacts."
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        required=True,
        help="Path to baseline harness JSON file.",
    )
    parser.add_argument(
        "--post",
        type=Path,
        required=True,
        help="Path to post-sprint harness JSON file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional: write JSON output to this file.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print human-readable summary instead of JSON.",
    )
    
    args = parser.parse_args()
    
    baseline_data = load_json(args.baseline)
    post_data = load_json(args.post)
    
    delta = compute_delta(baseline_data, post_data)
    
    if args.summary:
        print(format_summary(delta))
    else:
        output = json.dumps(delta, indent=2, sort_keys=True)
        print(output)
        
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("w", encoding="utf-8") as f:
                f.write(output + "\n")
            print(f"\n[INFO] Delta summary written to {args.output}", file=sys.stderr)
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

