#!/usr/bin/env python3
"""
Claim Verification Script

Verifies product claims against measured metrics.
Used by CI/Scientific Gate to block PRs that violate thresholds.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional


def load_experiments_config(config_path: Path) -> Dict:
    """Load EXPERIMENTS_MERGEPROOF.yaml (or similar product config)."""
    import yaml
    with open(config_path, "r") as f:
        # Handle both YAML and JSON formats
        if config_path.suffix in ['.yaml', '.yml']:
            data = yaml.safe_load(f)
        else:
            data = json.load(f)
    return data


def load_metrics(metrics_path: Path) -> Dict:
    """Load metrics JSON file."""
    with open(metrics_path, "r") as f:
        data = json.load(f)
    return data


def verify_claims(config: Dict, metrics: Dict) -> tuple[bool, List[str]]:
    """
    Verify all claims in config against metrics.
    
    Returns:
        (all_passed, error_messages)
    """
    claims = config.get("claims", [])
    metrics_data = metrics.get("metrics", {})
    
    all_passed = True
    errors = []
    
    for claim in claims:
        claim_id = claim.get("id", "unknown")
        metric_key = claim.get("metric_key")
        min_value = claim.get("min_value")
        max_value = claim.get("max_value")
        description = claim.get("description", claim_id)
        
        if not metric_key:
            errors.append(f"❌ Claim {claim_id}: Missing metric_key")
            all_passed = False
            continue
        
        if metric_key not in metrics_data:
            errors.append(f"❌ Claim {claim_id}: Metric '{metric_key}' not found in metrics")
            all_passed = False
            continue
        
        metric_value = metrics_data[metric_key]
        
        # Check min_value (e.g., precision ≥ 0.98)
        if min_value is not None:
            if metric_value < min_value:
                errors.append(
                    f"❌ Claim {claim_id} ({description}): "
                    f"Metric '{metric_key}' = {metric_value:.4f} < threshold {min_value}"
                )
                all_passed = False
            else:
                print(f"✅ Claim {claim_id}: {metric_key} = {metric_value:.4f} ≥ {min_value}")
        
        # Check max_value (e.g., harmful_merge_rate ≤ 0.005)
        if max_value is not None:
            if metric_value > max_value:
                errors.append(
                    f"❌ Claim {claim_id} ({description}): "
                    f"Metric '{metric_key}' = {metric_value:.4f} > threshold {max_value}"
                )
                all_passed = False
            else:
                print(f"✅ Claim {claim_id}: {metric_key} = {metric_value:.4f} ≤ {max_value}")
    
    return all_passed, errors


def main():
    parser = argparse.ArgumentParser(
        description="Verify product claims against measured metrics"
    )
    parser.add_argument(
        "--product",
        required=True,
        help="Product name (e.g., MERGEPROOF)"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to experiments config (default: monetization/EXPERIMENTS_<PRODUCT>.yaml)"
    )
    parser.add_argument(
        "--metrics",
        type=Path,
        help="Path to metrics JSON (default: from config.metrics_file)"
    )
    args = parser.parse_args()
    
    # Determine config path
    if args.config:
        config_path = args.config
    else:
        config_path = Path(f"monetization/EXPERIMENTS_{args.product}.yaml")
    
    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)
    
    # Load config
    print(f"📊 Loading config: {config_path}")
    config = load_experiments_config(config_path)
    
    # Determine metrics path
    if args.metrics:
        metrics_path = args.metrics
    else:
        metrics_file = config.get("metrics_file")
        if not metrics_file:
            print(f"❌ No metrics_file specified in config", file=sys.stderr)
            sys.exit(1)
        metrics_path = Path(metrics_file)
    
    if not metrics_path.exists():
        print(f"❌ Metrics file not found: {metrics_path}", file=sys.stderr)
        print(f"   Run evaluation first: python scripts/mergeproof_eval.py ...", file=sys.stderr)
        sys.exit(1)
    
    # Load metrics
    print(f"📈 Loading metrics: {metrics_path}")
    metrics = load_metrics(metrics_path)
    
    # Verify claims
    print(f"\n🔬 Verifying claims for {args.product}...")
    all_passed, errors = verify_claims(config, metrics)
    
    # Print results
    if all_passed:
        print(f"\n✅ All claims PASSED")
        sys.exit(0)
    else:
        print(f"\n❌ Claims FAILED:")
        for error in errors:
            print(f"   {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

