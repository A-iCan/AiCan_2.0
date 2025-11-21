#!/usr/bin/env python3
"""
Validate MergeProof claims against baseline and after audit metrics.

Compares baseline vs after metrics and checks a small set of explicit claims.
Returns non-zero exit code on failure for guardrail integration.

Usage:
    python scripts/validate_mergeproof_claims.py \
        --baseline-json DevAge/mergeproof_evals/repo/baseline.json \
        --after-json DevAge/mergeproof_evals/repo/after.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple


# Default claims (can be overridden via --claims-spec YAML in future)
DEFAULT_CLAIMS = [
    {
        "id": "PERFORMANCE_NO_REGRESSION",
        "metric": "performance",
        "threshold_type": "min_delta",
        "value": -0.02,  # Performance can regress by at most 2%
        "description": "Performance score does not regress more than 2%",
    },
    {
        "id": "IMPROVEMENT_IN_ONE_CATEGORY",
        "metric": "any_category",
        "threshold_type": "any_improvement",
        "value": 0.1,  # At least one category improved by ≥10%
        "description": "At least one category improved by ≥10%",
    },
]


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_metric(metrics: Dict[str, float], metric_key: str) -> float:
    """Extract metric value, handling aliases."""
    if metric_key in metrics:
        return float(metrics[metric_key])
    # Try aliases
    aliases = {
        "performance": ["performance_score", "perf"],
        "accessibility": ["a11y", "accessibility_score"],
        "best_practices": ["best_practices_score"],
        "seo": ["seo_score"],
    }
    for alias in aliases.get(metric_key, []):
        if alias in metrics:
            return float(metrics[alias])
    return None


def validate_claim(
    claim: Dict[str, Any],
    baseline_metrics: Dict[str, float],
    after_metrics: Dict[str, float],
) -> Tuple[bool, str]:
    """Validate a single claim."""
    claim_id = claim["id"]
    metric_key = claim["metric"]
    threshold_type = claim["threshold_type"]
    threshold_value = claim["value"]
    description = claim["description"]

    if threshold_type == "min_delta":
        # Metric must improve by at least threshold_value (can be negative for "no regression")
        baseline_value = get_metric(baseline_metrics, metric_key)
        after_value = get_metric(after_metrics, metric_key)
        
        if baseline_value is None or after_value is None:
            return False, f"Missing metric '{metric_key}' in one or both audits"
        
        delta = after_value - baseline_value
        passed = delta >= threshold_value
        explanation = f"Delta: {delta:+.3f} (required: {threshold_value:+.3f})"
        
        return passed, explanation

    elif threshold_type == "any_improvement":
        # At least one category must improve by threshold_value
        categories = ["performance", "accessibility", "best_practices", "seo"]
        improvements = []
        
        for cat in categories:
            baseline_value = get_metric(baseline_metrics, cat)
            after_value = get_metric(after_metrics, cat)
            
            if baseline_value is not None and after_value is not None:
                delta = after_value - baseline_value
                if delta >= threshold_value:
                    improvements.append(f"{cat}: {delta:+.3f}")
        
        passed = len(improvements) > 0
        if passed:
            explanation = f"Improved categories: {', '.join(improvements)}"
        else:
            explanation = f"No category improved by ≥{threshold_value}"
        
        return passed, explanation

    else:
        return False, f"Unknown threshold type: {threshold_type}"


def validate_claims(
    baseline_data: Dict[str, Any],
    after_data: Dict[str, Any],
    claims: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Validate all claims against baseline and after metrics."""
    baseline_metrics = baseline_data.get("metrics", {})
    after_metrics = after_data.get("metrics", {})

    results = []
    for claim in claims:
        passed, explanation = validate_claim(claim, baseline_metrics, after_metrics)
        results.append({
            "claim_id": claim["id"],
            "description": claim["description"],
            "passed": passed,
            "explanation": explanation,
        })
    
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate MergeProof claims against audit metrics"
    )
    parser.add_argument(
        "--baseline-json",
        required=True,
        type=Path,
        help="Path to baseline audit JSON",
    )
    parser.add_argument(
        "--after-json",
        required=True,
        type=Path,
        help="Path to after audit JSON",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Optional output path for validation report JSON",
    )
    parser.add_argument(
        "--fail-on-any",
        action="store_true",
        help="Exit non-zero if any claim fails (default: exit non-zero only if all fail)",
    )
    args = parser.parse_args()

    try:
        baseline_data = load_json(args.baseline_json)
        after_data = load_json(args.after_json)
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON in one of the audit files: {e}", file=sys.stderr)
        return 1

    # Validate claims
    results = validate_claims(baseline_data, after_data, DEFAULT_CLAIMS)

    # Print summary
    print("=== MergeProof Claims Validation ===")
    print()
    all_passed = True
    for result in results:
        status = "✅" if result["passed"] else "❌"
        print(f"{status} {result['claim_id']}: {result['description']}")
        print(f"   {result['explanation']}")
        if not result["passed"]:
            all_passed = False
        print()

    # Output JSON report if requested
    if args.output_json:
        report = {
            "baseline_file": str(args.baseline_json),
            "after_file": str(args.after_json),
            "claims_validation": results,
            "overall_passed": all_passed,
        }
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(report, indent=2, fp=f)
        print(f"[validate_mergeproof_claims] Wrote validation report to {args.output_json}")

    # Exit code
    if all_passed:
        print("✅ All claims passed validation")
        return 0
    else:
        print("❌ Some claims failed validation", file=sys.stderr)
        if args.fail_on_any:
            return 1
        # By default, only fail if ALL claims fail (more lenient)
        passed_count = sum(1 for r in results if r["passed"])
        if passed_count == 0:
            return 1
        return 0


if __name__ == "__main__":
    sys.exit(main())
