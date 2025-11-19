#!/usr/bin/env python3
"""
MergeProof Evaluation Harness

Runs MergeProof on gold-standard dataset and computes precision, recall, F1, and harmful merge rate.

Statistical Requirement: ≥600 merge decisions for harmful merge rate confidence (≤0.5% with 95% confidence).

CRITICAL: All evaluation runs are logged to Agent Journal for persistence and scientific rigor.
"""
import argparse
import json
import hashlib
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Set, Tuple, Optional

# Agent Journaling integration
try:
    from aican.utils.db_connector import log_agent_action, ensure_db_initialized
    JOURNALING_AVAILABLE = True
except ImportError:
    JOURNALING_AVAILABLE = False
    print("⚠️  Warning: Agent journaling not available. Install SQLAlchemy: pip install sqlalchemy", file=sys.stderr)

try:
    import yaml
except ImportError:
    print("❌ Error: PyYAML not installed. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


def load_dataset(path: Path) -> Tuple[str, Dict, List, List]:
    """
    Load gold-standard dataset from YAML.
    
    Returns:
        (dataset_id, records_dict, gold_clusters, non_duplicate_pairs)
    """
    with path.open() as f:
        data = yaml.safe_load(f)
    
    records = {r["id"]: r for r in data["records"]}
    gold_clusters = data.get("gold_clusters", [])
    non_dup_pairs = data.get("non_duplicate_pairs", [])
    dataset_id = data.get("dataset_id", "unknown")
    
    return dataset_id, records, gold_clusters, non_dup_pairs


def clusters_to_pairs(clusters: List[List[str]]) -> Set[Tuple[str, str]]:
    """
    Convert clusters to set of canonical pairs.
    
    Each cluster [A, B, C] becomes pairs: (A,B), (A,C), (B,C)
    Pairs are canonicalized: (min_id, max_id) to ensure consistent ordering.
    """
    pairs = set()
    for cluster in clusters:
        ids = list(cluster)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                # Canonical ordering (lexicographic)
                if a > b:
                    a, b = b, a
                pairs.add((a, b))
    return pairs


def compute_metrics(
    gold_clusters: List[List[str]],
    non_dup_pairs: List[List[str]],
    predicted_clusters: List[List[str]]
) -> Dict:
    """
    Compute precision, recall, F1, and harmful merge rate.
    
    Args:
        gold_clusters: Clusters that SHOULD be merged (ground truth)
        non_dup_pairs: Pairs that should NOT be merged (explicit negatives)
        predicted_clusters: Clusters that MergeProof proposes to merge
        
    Returns:
        Dict with metrics
    """
    gold_pairs = clusters_to_pairs(gold_clusters)
    pred_pairs = clusters_to_pairs(predicted_clusters)
    
    gold_pairs_set = set(gold_pairs)
    pred_pairs_set = set(pred_pairs)
    
    # Confusion matrix
    tp = len(pred_pairs_set & gold_pairs_set)  # True positives: correctly proposed merges
    fp = len(pred_pairs_set - gold_pairs_set)  # False positives: incorrectly proposed merges
    fn = len(gold_pairs_set - pred_pairs_set)  # False negatives: missed merges
    
    # Precision: Of all merges proposed, what fraction are correct?
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    
    # Recall: Of all merges that should happen, what fraction are caught?
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    
    # F1: Harmonic mean of precision and recall
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    
    # Harmful merges: FP pairs that are explicitly listed as non-duplicates
    non_dup_set = {tuple(sorted(p)) for p in non_dup_pairs}
    harmful_fp = len(pred_pairs_set & non_dup_set)
    
    # Harmful merge rate: Fraction of proposed merges that are harmful
    harmful_rate = harmful_fp / max(len(pred_pairs_set), 1)
    
    # Statistical confidence for harmful merge rate
    # If 0 harmful merges observed, upper bound is approximately 3/N (95% confidence)
    n_decisions = len(pred_pairs_set)
    if harmful_fp == 0 and n_decisions > 0:
        # One-sided 95% upper bound: p_max ≈ 3/N
        harmful_rate_upper_bound = 3.0 / n_decisions
    else:
        harmful_rate_upper_bound = harmful_rate  # Observed rate
    
    return {
        "tp_pairs": tp,
        "fp_pairs": fp,
        "fn_pairs": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "harmful_fp_pairs": harmful_fp,
        "harmful_merge_rate": harmful_rate,
        "harmful_merge_rate_upper_bound_95pct": harmful_rate_upper_bound,
        "pred_pairs_total": len(pred_pairs_set),
        "gold_pairs_total": len(gold_pairs_set),
        "n_decisions": n_decisions,
    }


def run_mergeproof_core(records: Dict, config_path: Optional[Path] = None) -> List[List[str]]:
    """
    Run MergeProof core logic on records.
    
    TODO: Replace with actual MergeProof implementation.
    For now, returns empty list (stub).
    
    Args:
        records: Dict mapping record_id to record data
        config_path: Optional path to config file
        
    Returns:
        List of clusters (each cluster is a list of record IDs)
    """
    # STUB: Replace with actual MergeProof call
    # Example:
    # from mergeproof.core import run_mergeproof
    # clusters = run_mergeproof(list(records.values()), config_path=config_path)
    # return clusters
    
    print("⚠️  WARNING: Using stub implementation. Replace with actual MergeProof core logic.", file=sys.stderr)
    return []


def main():
    parser = argparse.ArgumentParser(
        description="Run MergeProof evaluation on gold-standard dataset"
    )
    parser.add_argument(
        "--dataset",
        required=True,
        type=Path,
        help="Path to gold-standard dataset YAML file"
    )
    parser.add_argument(
        "--config",
        required=False,
        type=Path,
        help="Path to MergeProof config file (optional)"
    )
    parser.add_argument(
        "--output-json",
        required=True,
        type=Path,
        help="Path to output JSON metrics file"
    )
    parser.add_argument(
        "--output-md",
        required=True,
        type=Path,
        help="Path to output Markdown validation report"
    )
    args = parser.parse_args()
    
    # Load dataset
    print(f"📊 Loading dataset: {args.dataset}")
    dataset_id, records, gold_clusters, non_dup_pairs = load_dataset(args.dataset)
    print(f"   Records: {len(records)}")
    print(f"   Gold clusters: {len(gold_clusters)}")
    print(f"   Non-duplicate pairs: {len(non_dup_pairs)}")
    
    # Compute expected merge decisions
    gold_pairs = clusters_to_pairs(gold_clusters)
    expected_decisions = len(gold_pairs)
    print(f"   Expected merge decisions: {expected_decisions}")
    
    # Statistical requirement check
    if expected_decisions < 600:
        print(f"⚠️  WARNING: Dataset has only {expected_decisions} merge decisions.", file=sys.stderr)
        print(f"   For rigorous harmful merge rate bounds (≤0.5% with 95% confidence),", file=sys.stderr)
        print(f"   recommend ≥600 decisions. Current dataset may be insufficient.", file=sys.stderr)
    
    # Load config if provided
    config_digest = None
    if args.config:
        cfg_bytes = args.config.read_bytes()
        config_digest = "sha256:" + hashlib.sha256(cfg_bytes).hexdigest()[:16]
        print(f"   Config: {args.config} (digest: {config_digest})")
    
    # Run MergeProof
    print(f"\n🔬 Running MergeProof on {len(records)} records...")
    predicted_clusters = run_mergeproof_core(records, config_path=args.config)
    print(f"   Predicted clusters: {len(predicted_clusters)}")
    
    # Compute metrics
    print(f"\n📈 Computing metrics...")
    metrics = compute_metrics(gold_clusters, non_dup_pairs, predicted_clusters)
    
    # Print summary
    print(f"\n📊 Results:")
    print(f"   Precision: {metrics['precision']:.4f}")
    print(f"   Recall: {metrics['recall']:.4f}")
    print(f"   F1: {metrics['f1']:.4f}")
    print(f"   Harmful merge rate: {metrics['harmful_merge_rate']:.4f} ({metrics['harmful_fp_pairs']} harmful pairs)")
    if metrics['harmful_fp_pairs'] == 0:
        print(f"   Harmful rate upper bound (95%): {metrics['harmful_merge_rate_upper_bound_95pct']:.4f}")
    
    # Create result object
    run_id = datetime.now(timezone.utc).isoformat() + "Z"
    result = {
        "product": "MERGEPROOF",
        "dataset": dataset_id,
        "run_id": run_id,
        "timestamp": run_id,
        "metrics": metrics,
        "config_digest": config_digest,
        "dataset_stats": {
            "n_records": len(records),
            "n_gold_clusters": len(gold_clusters),
            "n_non_dup_pairs": len(non_dup_pairs),
            "n_expected_decisions": expected_decisions,
        },
    }
    
    # CRITICAL: Update Science Notebook with this experiment
    try:
        import subprocess
        exp_id = datetime.now(timezone.utc).strftime("%Y-%m-%d") + f"_core_{run_id[-8:]}"
        model_version = "core_stub" if len(predicted_clusters) == 0 else "core_v0.1"
        
        notebook_cmd = [
            sys.executable,
            "scripts/update_science_notebook.py",
            "--experiment-id", exp_id,
            "--metrics-json", str(args.output_json),
            "--dataset-id", dataset_id,
            "--model-version", model_version,
        ]
        
        try:
            subprocess.run(notebook_cmd, check=False, capture_output=True, timeout=30)
            print(f"✅ Updated Science Notebook: {exp_id}")
        except Exception as e:
            print(f"⚠️  Warning: Failed to update Science Notebook: {e}", file=sys.stderr)
    except Exception as e:
        print(f"⚠️  Warning: Science Notebook update failed: {e}", file=sys.stderr)
    
    # CRITICAL: Log to Agent Journal for persistence and scientific rigor
    if JOURNALING_AVAILABLE:
        try:
            ensure_db_initialized()
            
            # Calculate monetization impact (estimated value of validation run)
            # High precision/recall = high credibility = higher sales conversion
            monetization_impact = 0.0
            if metrics.get("precision", 0) >= 0.98 and metrics.get("harmful_merge_rate", 1.0) <= 0.005:
                # Validation passes thresholds = credible product = sales enablement
                monetization_impact = 150.0  # Estimated value: enables $1.5k sales
            
            log_agent_action(
                agent_id="MERGEPROOF_EVAL",
                action_type="EVALUATION_COMPLETE",
                status="SUCCESS" if metrics.get("precision", 0) >= 0.98 else "FAILED",
                experiment_id=f"MP-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}-{run_id[-8:]}",
                action_detail={
                    "run_id": run_id,
                    "dataset": dataset_id,
                    "config_digest": config_digest,
                    "output_json": str(args.output_json),
                    "output_md": str(args.output_md),
                },
                monetization_impact=monetization_impact,
                technical_metric={
                    "precision": metrics.get("precision"),
                    "recall": metrics.get("recall"),
                    "f1": metrics.get("f1"),
                    "harmful_merge_rate": metrics.get("harmful_merge_rate"),
                    "harmful_fp_pairs": metrics.get("harmful_fp_pairs"),
                    "n_decisions": metrics.get("n_decisions"),
                },
                correlation_id=run_id,  # Use run_id as correlation
                notes=f"MergeProof evaluation on {dataset_id}: {len(records)} records, {len(gold_clusters)} gold clusters",
            )
            print(f"✅ Logged evaluation to Agent Journal (run_id: {run_id})")
        except Exception as e:
            print(f"⚠️  Warning: Failed to log to Agent Journal: {e}", file=sys.stderr)
            # Don't fail the evaluation if journaling fails
    
    # Write JSON output (for scripts/CI)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output_json, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n✅ JSON metrics saved: {args.output_json}")
    
    # Write Markdown output (for humans)
    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output_md, "w") as f:
        f.write(f"# MergeProof Validation Analysis\n\n")
        f.write(f"- **Run ID**: `{run_id}`\n")
        f.write(f"- **Dataset**: `{dataset_id}`\n")
        if config_digest:
            f.write(f"- **Config digest**: `{config_digest}`\n")
        f.write(f"\n## Dataset Statistics\n\n")
        f.write(f"- Records: {len(records)}\n")
        f.write(f"- Gold clusters: {len(gold_clusters)}\n")
        f.write(f"- Non-duplicate pairs: {len(non_dup_pairs)}\n")
        f.write(f"- Expected merge decisions: {expected_decisions}\n")
        f.write(f"\n## Metrics\n\n")
        f.write(f"| Metric | Value |\n")
        f.write(f"|--------|-------|\n")
        f.write(f"| **Precision** | {metrics['precision']:.4f} |\n")
        f.write(f"| **Recall** | {metrics['recall']:.4f} |\n")
        f.write(f"| **F1 Score** | {metrics['f1']:.4f} |\n")
        f.write(f"| **Harmful Merge Rate** | {metrics['harmful_merge_rate']:.4f} ({metrics['harmful_fp_pairs']} harmful pairs) |\n")
        if metrics['harmful_fp_pairs'] == 0:
            f.write(f"| **Harmful Rate Upper Bound (95%)** | {metrics['harmful_merge_rate_upper_bound_95pct']:.4f} |\n")
        f.write(f"\n### Confusion Matrix\n\n")
        f.write(f"- True Positives (correct merges): {metrics['tp_pairs']}\n")
        f.write(f"- False Positives (incorrect merges): {metrics['fp_pairs']}\n")
        f.write(f"- False Negatives (missed merges): {metrics['fn_pairs']}\n")
        f.write(f"\n### Statistical Notes\n\n")
        if expected_decisions < 600:
            f.write(f"⚠️ **Warning**: Dataset has only {expected_decisions} merge decisions.\n")
            f.write(f"For rigorous harmful merge rate bounds (≤0.5% with 95% confidence), recommend ≥600 decisions.\n\n")
        if metrics['harmful_fp_pairs'] == 0:
            f.write(f"With 0 observed harmful merges and {metrics['n_decisions']} decisions, ")
            f.write(f"the 95% upper bound on harmful merge rate is approximately {metrics['harmful_merge_rate_upper_bound_95pct']:.4f}.\n")
            f.write(f"To achieve ≤0.5% bound, need N ≥ 600 decisions.\n")
    print(f"✅ Markdown report saved: {args.output_md}")
    
    # Exit with error if metrics are below thresholds (for CI)
    thresholds = {
        "precision": 0.98,
        "recall": 0.85,
        "harmful_merge_rate": 0.005,
    }
    
    failed = False
    if metrics["precision"] < thresholds["precision"]:
        print(f"❌ Precision {metrics['precision']:.4f} < threshold {thresholds['precision']}", file=sys.stderr)
        failed = True
    if metrics["recall"] < thresholds["recall"]:
        print(f"❌ Recall {metrics['recall']:.4f} < threshold {thresholds['recall']}", file=sys.stderr)
        failed = True
    if metrics["harmful_merge_rate"] > thresholds["harmful_merge_rate"]:
        print(f"❌ Harmful merge rate {metrics['harmful_merge_rate']:.4f} > threshold {thresholds['harmful_merge_rate']}", file=sys.stderr)
        failed = True
    
    if failed:
        print(f"\n❌ Validation FAILED: Metrics below thresholds", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"\n✅ Validation PASSED: All metrics meet thresholds")
        sys.exit(0)


if __name__ == "__main__":
    main()

