#!/usr/bin/env python3
"""
Claim Verification for Scientific Gate

Verifies product claims against validation metrics.
Reads JSON metrics from evaluation runs and checks against thresholds defined in claims specs.

Usage:
    python scripts/verify_claim.py --product MERGEPROOF
    python scripts/verify_claim.py --product MERGEPROOF --strict
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install with: pip install PyYAML")
    sys.exit(1)


CLAIMS_SPEC = Path("DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.md")
METRICS_DIR = Path("DevAge/monetization/metrics")
PRODUCTS = {
    "MERGEPROOF": {
        "claims_spec": CLAIMS_SPEC,
        "metrics_pattern": "MERGEPROOF_EVAL_*.json",
        "claims": {
            "Q1": {"metric": "precision", "min": 0.85, "description": "Issue detection precision"},
            "Q2": {"metric": "recall", "min": 0.70, "description": "Issue detection recall"},
            "Q3": {"metric": "regression_rate", "max": 0.05, "description": "Regression rate"},
            "Q4": {"metric": "improvement_rate", "min": 0.80, "description": "Improvement rate"}
        }
    }
}


def find_latest_metrics(product: str) -> Optional[Path]:
    """Find latest metrics file for product."""
    if product not in PRODUCTS:
        return None
    
    pattern = PRODUCTS[product]["metrics_pattern"]
    metrics_dir = METRICS_DIR
    
    if not metrics_dir.exists():
        return None
    
    # Find all matching files, sort by modification time
    files = sorted(metrics_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def load_metrics(metrics_path: Path) -> Dict:
    """Load metrics from JSON file."""
    with open(metrics_path, 'r') as f:
        return json.load(f)


def verify_claims(product: str, metrics: Dict, strict: bool = False) -> tuple[List[str], List[str]]:
    """
    Verify claims against metrics.
    
    Returns:
        (passed_claims, failed_claims)
    """
    if product not in PRODUCTS:
        return [], [f"Unknown product: {product}"]
    
    claims = PRODUCTS[product]["claims"]
    product_metrics = metrics.get("metrics", {})
    
    passed = []
    failed = []
    
    for claim_id, claim_spec in claims.items():
        metric_key = claim_spec["metric"]
        metric_value = product_metrics.get(metric_key)
        
        if metric_value is None:
            failed.append(f"{claim_id}: Metric '{metric_key}' not found in metrics")
            continue
        
        # Check threshold
        if "min" in claim_spec:
            if metric_value >= claim_spec["min"]:
                passed.append(f"{claim_id}: {claim_spec['description']} = {metric_value:.2%} (≥ {claim_spec['min']:.2%}) ✅")
            else:
                failed.append(f"{claim_id}: {claim_spec['description']} = {metric_value:.2%} (required ≥ {claim_spec['min']:.2%}) ❌")
        
        elif "max" in claim_spec:
            if metric_value <= claim_spec["max"]:
                passed.append(f"{claim_id}: {claim_spec['description']} = {metric_value:.2%} (≤ {claim_spec['max']:.2%}) ✅")
            else:
                failed.append(f"{claim_id}: {claim_spec['description']} = {metric_value:.2%} (required ≤ {claim_spec['max']:.2%}) ❌")
    
    return passed, failed


def main():
    parser = argparse.ArgumentParser(description="Verify product claims against validation metrics")
    parser.add_argument("--product", required=True, choices=list(PRODUCTS.keys()), help="Product to verify")
    parser.add_argument("--strict", action="store_true", help="Exit with error if any claim fails")
    parser.add_argument("--metrics", type=Path, help="Path to metrics JSON (default: find latest)")
    
    args = parser.parse_args()
    
    print(f"🔍 Verifying claims for {args.product}")
    print("=" * 60)
    
    # Find or load metrics
    if args.metrics:
        metrics_path = args.metrics
    else:
        metrics_path = find_latest_metrics(args.product)
    
    if not metrics_path or not metrics_path.exists():
        print(f"❌ ERROR: No metrics found for {args.product}")
        print(f"   Expected pattern: {PRODUCTS[args.product]['metrics_pattern']}")
        print(f"   Expected directory: {METRICS_DIR}")
        print(f"   Run mergeproof_eval.py first to generate metrics")
        sys.exit(1)
    
    print(f"\n📊 Loading metrics from: {metrics_path}")
    metrics = load_metrics(metrics_path)
    print(f"   Run ID: {metrics.get('run_id', 'unknown')}")
    print(f"   Dataset: {metrics.get('dataset', 'unknown')}")
    
    # Verify claims
    print(f"\n✅ Verifying claims...")
    passed, failed = verify_claims(args.product, metrics, args.strict)
    
    if passed:
        print(f"\n✅ PASSED ({len(passed)} claims):")
        for claim in passed:
            print(f"   {claim}")
    
    if failed:
        print(f"\n❌ FAILED ({len(failed)} claims):")
        for claim in failed:
            print(f"   {claim}")
    
    # Summary
    total = len(passed) + len(failed)
    if total == 0:
        print("\n⚠️  No claims found to verify")
        sys.exit(0 if not args.strict else 1)
    
    print(f"\n📈 Summary: {len(passed)}/{total} claims passed")
    
    if failed:
        if args.strict:
            print("\n❌ Strict mode: Exiting with error due to failed claims")
            sys.exit(1)
        else:
            print("\n⚠️  Some claims failed (use --strict to fail on errors)")
            sys.exit(0)
    else:
        print("\n✅ All claims passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()
