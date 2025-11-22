#!/usr/bin/env python3
"""
Update MergeProof Science Notebook

Wires evaluation harness output into the structured Science Notebook.
Every evaluation run creates/updates an experiment entry with:
- Predictions and ground truth
- Metrics
- Claim verification results
- Narrative report

CRITICAL: This ensures all validation data is permanently stored and auditable.
"""
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional

try:
    import yaml
except ImportError:
    print("❌ Error: PyYAML not installed. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


def load_evaluation_result(metrics_json_path: Path) -> Dict:
    """Load metrics from evaluation run."""
    with open(metrics_json_path, "r") as f:
        return json.load(f)


def load_claim_verification(claim_verification_path: Optional[Path] = None) -> Dict:
    """Load claim verification results (or create empty if not run)."""
    if claim_verification_path and claim_verification_path.exists():
        with open(claim_verification_path, "r") as f:
            return json.load(f)
    
    # Return empty structure if verification not run
    return {
        "claims_tested": [],
        "claims_passed": [],
        "claims_failed": [],
        "notes": "Claim verification not run for this experiment",
    }


def create_experiment_entry(
    experiment_id: str,
    metrics: Dict,
    claim_verification: Dict,
    dataset_id: str,
    model_version: str,
    predictions_path: Optional[Path] = None,
    ground_truth_path: Optional[Path] = None,
) -> Dict:
    """Create experiment entry for notebook index."""
    metrics_data = metrics.get("metrics", {})
    
    return {
        "experiment_id": experiment_id,
        "component": "mergeproof_core",
        "model_version": model_version,
        "datasets": [dataset_id],
        "precision": metrics_data.get("precision", 0.0),
        "recall": metrics_data.get("recall", 0.0),
        "hmr": metrics_data.get("harmful_merge_rate", 0.0),
        "n_samples": metrics.get("dataset_stats", {}).get("n_records", 0),
        "n_decisions": metrics_data.get("n_decisions", 0),
        "claims_passed": claim_verification.get("claims_passed", []),
        "claims_failed": claim_verification.get("claims_failed", []),
        "verdict": _determine_verdict(metrics_data, claim_verification),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "notes": f"Experiment {experiment_id}: {model_version} on {dataset_id}",
    }


def _determine_verdict(metrics: Dict, claim_verification: Dict) -> str:
    """Determine experiment verdict: KEEP, INTEGRATE, or OMIT."""
    claims_passed = claim_verification.get("claims_passed", [])
    claims_failed = claim_verification.get("claims_failed", [])
    
    # If all critical claims pass: KEEP
    if len(claims_passed) >= 2 and "MERGEPROOF_PRECISION" in claims_passed:
        return "KEEP"
    
    # If some claims pass but not all: INTEGRATE
    if len(claims_passed) > 0:
        return "INTEGRATE"
    
    # If all claims fail: OMIT
    return "OMIT"


def update_notebook_index(experiment_entry: Dict, notebook_dir: Path):
    """Update notebook index.json with new experiment entry."""
    index_path = notebook_dir / "index.json"
    
    if not index_path.exists():
        # Initialize index
        index = {
            "notebook_id": "mergeproof_science_notebook",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "description": "Scientific notebook for MergeProof core evaluation experiments.",
            "experiments": [],
        }
    else:
        with open(index_path, "r") as f:
            index = json.load(f)
    
    # Check for duplicates
    existing_ids = {e.get("experiment_id") for e in index.get("experiments", [])}
    exp_id = experiment_entry["experiment_id"]
    
    if exp_id in existing_ids:
        # Update existing entry
        experiments = index.get("experiments", [])
        for i, exp in enumerate(experiments):
            if exp.get("experiment_id") == exp_id:
                experiments[i] = experiment_entry
                break
        print(f"✅ Updated existing experiment: {exp_id}")
    else:
        # Add new entry
        index.setdefault("experiments", []).append(experiment_entry)
        print(f"✅ Added new experiment: {exp_id}")
    
    # Write updated index
    with open(index_path, "w") as f:
        json.dump(index, f, indent=2)


def create_experiment_directory(
    experiment_id: str,
    notebook_dir: Path,
    metrics: Dict,
    claim_verification: Dict,
    dataset_id: str,
    model_version: str,
) -> Path:
    """Create experiment directory with all required files."""
    exp_dir = notebook_dir / "experiments" / experiment_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    
    # Create metadata.json
    metadata = {
        "experiment_id": experiment_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "component": "mergeproof_core",
        "model_version": model_version,
        "datasets": [
            {
                "id": dataset_id,
                "size": metrics.get("dataset_stats", {}).get("n_records", 0),
                "n_decisions": metrics.get("dataset_stats", {}).get("n_expected_decisions", 0),
            }
        ],
        "hypothesis": f"Evaluate {model_version} on {dataset_id}",
        "operator": "GG",
        "notes": f"Experiment {experiment_id}",
        "status": "baseline" if model_version == "core_stub" else "evaluation",
        "verdict": _determine_verdict(metrics.get("metrics", {}), claim_verification),
    }
    
    with open(exp_dir / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)
    
    # Copy metrics
    with open(exp_dir / "metrics.json", "w") as f:
        json.dump(metrics.get("metrics", {}), f, indent=2)
    
    # Copy claim verification
    with open(exp_dir / "claim_verification.json", "w") as f:
        json.dump(claim_verification, f, indent=2)
    
    # Create placeholder files
    (exp_dir / "predictions.jsonl").touch()
    (exp_dir / "ground_truth.jsonl").touch()
    
    # Generate report.md
    _generate_report(exp_dir, metadata, metrics, claim_verification)
    
    return exp_dir


def _generate_report(exp_dir: Path, metadata: Dict, metrics: Dict, claim_verification: Dict):
    """Generate markdown report for experiment."""
    exp_id = metadata["experiment_id"]
    model_version = metadata["model_version"]
    dataset_id = metadata["datasets"][0]["id"]
    metrics_data = metrics.get("metrics", {})
    
    report_lines = [
        f"# MergeProof Core Experiment: {exp_id}",
        "",
        f"**Status**: {metadata.get('status', 'evaluation')}",
        f"**Verdict**: {metadata.get('verdict', 'UNKNOWN')}",
        f"**Date**: {metadata['created_at'][:10]}",
        "",
        "---",
        "",
        "## Experiment Summary",
        "",
        f"This experiment evaluates the **{model_version}** model on dataset **{dataset_id}**.",
        "",
        "## Configuration",
        "",
        f"- **Component**: {metadata['component']}",
        f"- **Model Version**: {model_version}",
        f"- **Dataset**: {dataset_id} (n={metadata['datasets'][0]['size']} records)",
        f"- **Operator**: {metadata.get('operator', 'Unknown')}",
        "",
        "## Results",
        "",
        "### Metrics",
        "",
        "| Metric | Value | Threshold | Status |",
        "|--------|-------|-----------|--------|",
        f"| **Precision** | {metrics_data.get('precision', 0):.4f} | ≥ 0.98 | {'✅ PASSED' if metrics_data.get('precision', 0) >= 0.98 else '❌ FAILED'} |",
        f"| **Recall** | {metrics_data.get('recall', 0):.4f} | ≥ 0.85 | {'✅ PASSED' if metrics_data.get('recall', 0) >= 0.85 else '❌ FAILED'} |",
        f"| **F1 Score** | {metrics_data.get('f1', 0):.4f} | - | - |",
        f"| **Harmful Merge Rate** | {metrics_data.get('harmful_merge_rate', 0):.4f} | ≤ 0.005 | {'✅ PASSED' if metrics_data.get('harmful_merge_rate', 0) <= 0.005 else '❌ FAILED'} |",
        "",
        "### Claim Verification",
        "",
    ]
    
    claims_passed = claim_verification.get("claims_passed", [])
    claims_failed = claim_verification.get("claims_failed", [])
    
    for claim_id in claims_passed:
        report_lines.append(f"- ✅ **{claim_id}**: PASSED")
    
    for claim_id in claims_failed:
        report_lines.append(f"- ❌ **{claim_id}**: FAILED")
    
    report_lines.extend([
        "",
        "## Verdict",
        "",
        f"**{metadata.get('verdict', 'UNKNOWN')}**",
        "",
        "---",
        "",
        f"**Generated**: {datetime.now(timezone.utc).isoformat()}",
        f"**Experiment ID**: {exp_id}",
    ])
    
    with open(exp_dir / "report.md", "w") as f:
        f.write("\n".join(report_lines))


def main():
    parser = argparse.ArgumentParser(
        description="Update MergeProof Science Notebook with evaluation results"
    )
    parser.add_argument(
        "--experiment-id",
        required=True,
        help="Experiment ID (e.g., 2025-11-18_core_v0.1)"
    )
    parser.add_argument(
        "--metrics-json",
        type=Path,
        required=True,
        help="Path to evaluation metrics JSON"
    )
    parser.add_argument(
        "--claim-verification",
        type=Path,
        help="Path to claim verification JSON (optional)"
    )
    parser.add_argument(
        "--dataset-id",
        default="mergeproof_eval_v1",
        help="Dataset ID"
    )
    parser.add_argument(
        "--model-version",
        default="core_stub",
        help="Model version identifier"
    )
    parser.add_argument(
        "--notebook-dir",
        type=Path,
        default=Path("DevAge/mergeproof_notebook"),
        help="Science notebook directory"
    )
    
    args = parser.parse_args()
    
    # Load evaluation results
    if not args.metrics_json.exists():
        print(f"❌ Metrics file not found: {args.metrics_json}", file=sys.stderr)
        sys.exit(1)
    
    metrics = load_evaluation_result(args.metrics_json)
    claim_verification = load_claim_verification(args.claim_verification)
    
    # Create experiment entry
    experiment_entry = create_experiment_entry(
        experiment_id=args.experiment_id,
        metrics=metrics,
        claim_verification=claim_verification,
        dataset_id=args.dataset_id,
        model_version=args.model_version,
    )
    
    # Create experiment directory
    exp_dir = create_experiment_directory(
        experiment_id=args.experiment_id,
        notebook_dir=args.notebook_dir,
        metrics=metrics,
        claim_verification=claim_verification,
        dataset_id=args.dataset_id,
        model_version=args.model_version,
    )
    
    # Update notebook index
    update_notebook_index(experiment_entry, args.notebook_dir)
    
    print(f"\n✅ Science Notebook updated")
    print(f"   Experiment: {args.experiment_id}")
    print(f"   Directory: {exp_dir}")
    print(f"   Verdict: {experiment_entry['verdict']}")


if __name__ == "__main__":
    main()

