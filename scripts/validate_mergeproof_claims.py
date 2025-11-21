#!/usr/bin/env python3
"""
Validate MergeProof claims against before/after Lighthouse metrics.

Purpose: Compare baseline vs after metrics and verify claims are met.

Usage:
    python -m scripts.validate_mergeproof_claims \
        --baseline DevAge/mergeproof_evals/customer_repo/baseline_compact.json \
        --after DevAge/mergeproof_evals/customer_repo/after_compact.json \
        --claims DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.yaml

Output: Machine-readable pass/fail for each claim + summary.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

try:
    import yaml
except ImportError:
    yaml = None


# Hard-coded claims spec (MVP - can be replaced with YAML later)
DEFAULT_CLAIMS = {
    "performance_improvement": {
        "description": "Performance score improves by at least 0.05 (5 points)",
        "metric": "scores.performance",
        "threshold": 0.05,
        "direction": "increase",
    },
    "lcp_improvement": {
        "description": "LCP improves by at least 10%",
        "metric": "web_vitals.lcp",
        "threshold": 0.10,  # 10% improvement
        "direction": "decrease",  # Lower is better for LCP
    },
    "cls_improvement": {
        "description": "CLS improves (decreases) by at least 0.01",
        "metric": "web_vitals.cls",
        "threshold": 0.01,
        "direction": "decrease",
    },
    "no_regression": {
        "description": "No metric regresses by more than 0.02",
        "metric": "all",
        "threshold": 0.02,
        "direction": "regression_check",
    },
}


def load_json(path: Path) -> Dict[str, Any]:
    """Load JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_claims_spec(path: Optional[Path]) -> Dict[str, Any]:
    """Load claims spec from YAML or use defaults."""
    if path and path.exists():
        if yaml is None:
            raise RuntimeError("PyYAML required to load claims spec. Install: pip install PyYAML")
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return DEFAULT_CLAIMS


def get_nested_value(data: Dict[str, Any], path: str) -> float:
    """Get nested value from dict using dot notation (e.g., 'scores.performance')."""
    keys = path.split(".")
    value = data
    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
        else:
            return None
    return float(value) if value is not None else None


def validate_claim(
    claim_id: str,
    claim_spec: Dict[str, Any],
    baseline: Dict[str, Any],
    after: Dict[str, Any],
) -> Tuple[bool, str]:
    """
    Validate a single claim.
    
    Returns: (passed, explanation)
    """
    metric_path = claim_spec.get("metric")
    threshold = claim_spec.get("threshold", 0.0)
    direction = claim_spec.get("direction", "increase")
    
    if metric_path == "all":
        # Regression check: ensure no metric regresses significantly
        return check_no_regression(baseline, after, threshold)
    
    baseline_value = get_nested_value(baseline, metric_path)
    after_value = get_nested_value(after, metric_path)
    
    if baseline_value is None or after_value is None:
        return False, f"Metric {metric_path} not found in data"
    
    if direction == "increase":
        delta = after_value - baseline_value
        passed = delta >= threshold
        explanation = f"{metric_path}: {baseline_value:.3f} → {after_value:.3f} (Δ{delta:+.3f}, need +{threshold:.3f})"
    elif direction == "decrease":
        # For metrics where lower is better (LCP, CLS)
        delta = baseline_value - after_value  # Positive delta = improvement
        passed = delta >= threshold
        # Calculate percentage improvement
        if baseline_value > 0:
            pct = (delta / baseline_value) * 100
            explanation = f"{metric_path}: {baseline_value:.3f} → {after_value:.3f} ({pct:+.1f}% improvement, need {threshold*100:.1f}%)"
        else:
            explanation = f"{metric_path}: {baseline_value:.3f} → {after_value:.3f} (Δ{delta:+.3f}, need +{threshold:.3f})"
    else:
        return False, f"Unknown direction: {direction}"
    
    return passed, explanation


def check_no_regression(
    baseline: Dict[str, Any],
    after: Dict[str, Any],
    max_regression: float,
) -> Tuple[bool, str]:
    """Check that no metric regresses by more than max_regression."""
    regressions = []
    
    # Check all scores
    for score_name in ["performance", "accessibility", "best_practices", "seo"]:
        baseline_score = baseline.get("scores", {}).get(score_name, 0.0)
        after_score = after.get("scores", {}).get(score_name, 0.0)
        delta = after_score - baseline_score
        if delta < -max_regression:
            regressions.append(f"{score_name}: {baseline_score:.3f} → {after_score:.3f} (regressed {abs(delta):.3f})")
    
    # Check web vitals (for these, increase is regression)
    for vital_name in ["lcp", "fid", "cls", "ttfb"]:
        baseline_vital = baseline.get("web_vitals", {}).get(vital_name, 0.0)
        after_vital = after.get("web_vitals", {}).get(vital_name, 0.0)
        delta = after_vital - baseline_vital
        if delta > max_regression:
            regressions.append(f"{vital_name}: {baseline_vital:.3f} → {after_vital:.3f} (regressed {delta:.3f})")
    
    if regressions:
        return False, f"Regressions detected: {', '.join(regressions)}"
    return True, "No significant regressions"


def validate_all_claims(
    baseline: Dict[str, Any],
    after: Dict[str, Any],
    claims_spec: Dict[str, Any],
) -> Dict[str, Any]:
    """Validate all claims and return summary."""
    results = {}
    all_passed = True
    
    for claim_id, claim_spec in claims_spec.items():
        passed, explanation = validate_claim(claim_id, claim_spec, baseline, after)
        results[claim_id] = {
            "passed": passed,
            "description": claim_spec.get("description", ""),
            "explanation": explanation,
        }
        if not passed:
            all_passed = False
    
    return {
        "all_passed": all_passed,
        "claims": results,
        "summary": {
            "total": len(results),
            "passed": sum(1 for r in results.values() if r["passed"]),
            "failed": sum(1 for r in results.values() if not r["passed"]),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate MergeProof claims against before/after metrics"
    )
    parser.add_argument("--baseline", required=True, type=Path, help="Baseline metrics JSON")
    parser.add_argument("--after", required=True, type=Path, help="After metrics JSON")
    parser.add_argument("--claims", type=Path, help="Claims spec YAML (optional, uses defaults)")
    parser.add_argument("--output", type=Path, help="Output validation report JSON")
    parser.add_argument("--strict", action="store_true", help="Exit with error if any claim fails")
    
    args = parser.parse_args()
    
    # Load data
    try:
        baseline = load_json(args.baseline)
        after = load_json(args.after)
        claims_spec = load_claims_spec(args.claims)
    except Exception as e:
        print(f"❌ Failed to load data: {e}", file=sys.stderr)
        return 1
    
    # Validate claims
    validation_result = validate_all_claims(baseline, after, claims_spec)
    
    # Print results
    print("=== MergeProof Claims Validation ===")
    print(f"Total claims: {validation_result['summary']['total']}")
    print(f"Passed: {validation_result['summary']['passed']}")
    print(f"Failed: {validation_result['summary']['failed']}")
    print()
    
    for claim_id, result in validation_result["claims"].items():
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        print(f"{status}: {claim_id}")
        print(f"   {result['description']}")
        print(f"   {result['explanation']}")
        print()
    
    # Write output if requested
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(validation_result, f, indent=2)
        print(f"Validation report written to: {args.output}")
    
    # Exit code
    if validation_result["all_passed"]:
        print("✅ All claims validated")
        return 0
    else:
        print("❌ Some claims failed validation")
        if args.strict:
            return 1
        return 0


if __name__ == "__main__":
    sys.exit(main())
