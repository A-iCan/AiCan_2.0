#!/usr/bin/env python3
"""
Run MergeProof experiments in batch mode for CI integration.

This script:
1. Reads experiments from EXPERIMENTS.yaml
2. Executes each active experiment
3. Outputs JSONL metrics to CI artifacts
4. Returns exit code 0 if all experiments pass, 1 otherwise

Usage:
    ./scripts/mergeproof/run_experiments.py
    ./scripts/mergeproof/run_experiments.py --experiment-id mergeproof_pricing_v1
"""

import argparse
import json
import sys
import yaml
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any

# Get repo root
REPO_ROOT = Path(__file__).parent.parent.parent
EXPERIMENTS_PATH = REPO_ROOT / "experiments" / "mergeproof" / "EXPERIMENTS.yaml"
RESULTS_PATH = REPO_ROOT / "experiments" / "mergeproof" / "results.jsonl"
ARTIFACTS_DIR = REPO_ROOT / ".artifacts" / "mergeproof"
METRICS_OUTPUT = ARTIFACTS_DIR / "experiment_metrics.jsonl"


def load_experiments(experiment_id: str = None) -> List[Dict[str, Any]]:
    """Load active experiments from EXPERIMENTS.yaml."""
    if not EXPERIMENTS_PATH.exists():
        print(f"❌ EXPERIMENTS.yaml not found: {EXPERIMENTS_PATH}", file=sys.stderr)
        return []
    
    with open(EXPERIMENTS_PATH, "r") as f:
        config = yaml.safe_load(f)
    
    experiments = config.get("experiments", [])
    
    # Filter by experiment_id if provided
    if experiment_id:
        experiments = [e for e in experiments if e.get("id") == experiment_id]
    
    # Filter to active experiments only
    active = [e for e in experiments if e.get("active", False)]
    
    return active


def run_experiment(experiment: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run a single experiment.
    
    For now, this analyzes existing results. In the future, this could:
    - Trigger actual outbound campaigns
    - Run A/B tests
    - Execute monetization experiments
    """
    experiment_id = experiment.get("id")
    variants = experiment.get("variants", [])
    
    # Import analyze_results functionality
    sys.path.insert(0, str(REPO_ROOT / "scripts" / "mergeproof"))
    from analyze_results import load_events, summarize, decide
    
    # Load events for this experiment
    events = load_events(experiment_id)
    
    if not events:
        return {
            "experiment_id": experiment_id,
            "status": "no_data",
            "message": "No events found for this experiment",
            "variants": {},
        }
    
    # Summarize and decide
    variants_summary = summarize(events)
    decisions = decide(variants_summary, min_leads=experiment.get("experiment_policy", {}).get("pruning", {}).get("criteria", {}).get("min_leads", 10))
    
    # Calculate overall metrics
    total_revenue = sum(v.get("revenue_usd", 0) for v in decisions.values())
    total_leads = sum(v.get("leads", 0) for v in decisions.values())
    total_audits = sum(v.get("audits_sold", 0) for v in decisions.values())
    total_retainers = sum(v.get("retainers_sold", 0) for v in decisions.values())
    
    # Determine overall status
    has_keep = any(v.get("decision") == "KEEP" for v in decisions.values())
    has_omit = all(v.get("decision") == "OMIT" for v in decisions.values())
    
    if has_keep:
        status = "success"
    elif has_omit:
        status = "pruned"
    else:
        status = "inconclusive"
    
    return {
        "experiment_id": experiment_id,
        "status": status,
        "timestamp_iso": datetime.now(timezone.utc).isoformat(),
        "metrics": {
            "total_revenue_usd": total_revenue,
            "total_leads": total_leads,
            "total_audits_sold": total_audits,
            "total_retainers_sold": total_retainers,
            "audit_to_retainer_conversion": (
                total_retainers / total_audits if total_audits > 0 else 0.0
            ),
        },
        "variants": decisions,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run MergeProof experiments in batch mode for CI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--experiment-id",
        help="Run specific experiment (default: all active experiments)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=METRICS_OUTPUT,
        help=f"Output path for metrics JSONL (default: {METRICS_OUTPUT})",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=ARTIFACTS_DIR,
        help=f"Artifacts directory (default: {ARTIFACTS_DIR})",
    )
    
    args = parser.parse_args()
    
    # Load experiments
    experiments = load_experiments(args.experiment_id)
    
    if not experiments:
        print("⚠️  No active experiments found", file=sys.stderr)
        if args.experiment_id:
            print(f"   Experiment ID: {args.experiment_id}", file=sys.stderr)
        return 1
    
    print(f"🚀 Running {len(experiments)} experiment(s)...")
    
    # Create artifacts directory
    args.artifacts_dir.mkdir(parents=True, exist_ok=True)
    
    # Run experiments
    results = []
    exit_code = 0
    
    for experiment in experiments:
        experiment_id = experiment.get("id")
        print(f"\n📊 Experiment: {experiment_id}")
        
        try:
            result = run_experiment(experiment)
            results.append(result)
            
            status = result.get("status")
            metrics = result.get("metrics", {})
            
            print(f"   Status: {status}")
            print(f"   Revenue: ${metrics.get('total_revenue_usd', 0):,.2f}")
            print(f"   Leads: {metrics.get('total_leads', 0)}")
            print(f"   Audits: {metrics.get('total_audits_sold', 0)}")
            print(f"   Retainers: {metrics.get('total_retainers_sold', 0)}")
            
            # Fail CI if experiment is pruned (all variants OMIT)
            if status == "pruned":
                print(f"   ⚠️  Experiment pruned (all variants OMIT)", file=sys.stderr)
                exit_code = 1
            
        except Exception as e:
            print(f"   ❌ Error running experiment: {e}", file=sys.stderr)
            results.append({
                "experiment_id": experiment_id,
                "status": "error",
                "error": str(e),
                "timestamp_iso": datetime.now(timezone.utc).isoformat(),
            })
            exit_code = 1
    
    # Write metrics to JSONL
    with args.output.open("w") as f:
        for result in results:
            f.write(json.dumps(result) + "\n")
    
    print(f"\n✅ Metrics written to: {args.output}")
    print(f"   Total experiments: {len(results)}")
    print(f"   Successful: {sum(1 for r in results if r.get('status') == 'success')}")
    print(f"   Pruned: {sum(1 for r in results if r.get('status') == 'pruned')}")
    print(f"   Errors: {sum(1 for r in results if r.get('status') == 'error')}")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

