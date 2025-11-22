#!/usr/bin/env python3

"""
MergeProof core evaluation harness (baseline).

This script evaluates a simple baseline deduplication strategy against a synthetic
(or real) MergeProof gold-standard dataset.

Baseline strategy:
- Treat two records as duplicates (predict-merge) if they share EXACT email OR phone.
- Otherwise treat them as non-duplicates.

Gold-standard dataset schema (YAML):

    records:           # list of {id, name, email, phone, company, ...}
    gold_clusters:     # list of lists of record IDs that are true duplicates
    non_duplicate_pairs:  # list of [id1, id2] known to be non-duplicates

We derive:
- Positive (duplicate) pairs: all unordered pairs within each gold cluster.
- Negative pairs: all listed non_duplicate_pairs.

Metrics:
- precision = TP / (TP + FP)  where TP = correct duplicate predictions,
                               FP = predicted duplicate but actually non-duplicate.
- recall = TP / (TP + FN)     where FN = gold duplicate pairs not predicted as such.
- harmful_decisions = FP      (false positive merges)
- total_decisions = (TP + FP + FN + TN)  across all labeled pairs

Outputs:
- A JSON file with metrics suitable for mergeproof_readiness_gate.py.

Usage:
    python scripts/mergeproof_core_eval.py \
        --dataset data/mergeproof/eval_customers_synthetic_v1.yaml \
        --output DevAge/mergeproof_notebook/experiments/core_baseline_v1/metrics.json
"""

from __future__ import annotations

import argparse
import json
import itertools
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Set, Tuple

import yaml


@dataclass
class MergeProofCoreMetrics:
    precision: float
    recall: float
    harmful_decisions: int
    total_decisions: int
    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate MergeProof core baseline on a gold-standard dataset."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        required=True,
        help="Path to YAML dataset (records + gold_clusters + non_duplicate_pairs).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Path to write metrics.json.",
    )
    return parser.parse_args()


def _load_dataset(path: Path) -> Mapping[str, object]:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError(f"Dataset must be a mapping, got {type(data)!r}")

    for key in ["records", "gold_clusters", "non_duplicate_pairs"]:
        if key not in data:
            raise ValueError(f"Dataset missing required key: {key}")

    return data


def _generate_gold_positive_pairs(
    gold_clusters: Sequence[Sequence[str]],
) -> Set[Tuple[str, str]]:
    """
    Return a set of unordered record-id pairs that are true duplicates.
    """
    pairs: Set[Tuple[str, str]] = set()
    for cluster in gold_clusters:
        ids = list(cluster)
        for a, b in itertools.combinations(ids, 2):
            pair = tuple(sorted((a, b)))
            pairs.add(pair)
    return pairs


def _build_index(records: Sequence[Mapping[str, object]]) -> Dict[str, Mapping[str, object]]:
    by_id: Dict[str, Mapping[str, object]] = {}
    for rec in records:
        rec_id = str(rec.get("id"))
        if not rec_id:
            raise ValueError(f"Record missing 'id' field: {rec}")
        if rec_id in by_id:
            raise ValueError(f"Duplicate record id in dataset: {rec_id}")
        by_id[rec_id] = rec
    return by_id


def _predict_duplicate(
    a: Mapping[str, object],
    b: Mapping[str, object],
) -> bool:
    """
    Baseline MergeProof decision function.

    Predicts "merge" (True) if:
    - email is equal and non-empty, OR
    - phone is equal and non-empty.

    This is intentionally simple and auditable; you can upgrade it later, but
    this gives you a baseline that is honest and easy to reason about.
    """
    email_a = str(a.get("email") or "").strip().lower()
    email_b = str(b.get("email") or "").strip().lower()
    phone_a = str(a.get("phone") or "").strip()
    phone_b = str(b.get("phone") or "").strip()

    if email_a and email_a == email_b:
        return True

    if phone_a and phone_a == phone_b:
        return True

    return False


def evaluate_core(
    records: Sequence[Mapping[str, object]],
    gold_clusters: Sequence[Sequence[str]],
    non_duplicate_pairs: Sequence[Sequence[str]],
) -> MergeProofCoreMetrics:
    """
    Compute precision/recall/harmful_decisions/total_decisions for the baseline.
    """
    by_id = _build_index(records)
    gold_pos_pairs = _generate_gold_positive_pairs(gold_clusters)

    gold_neg_pairs: Set[Tuple[str, str]] = set()
    for id1, id2 in non_duplicate_pairs:
        pair = tuple(sorted((str(id1), str(id2))))
        if pair in gold_pos_pairs:
            raise ValueError(
                f"Pair {pair} appears both as duplicate and non-duplicate "
                "in gold standard."
            )
        gold_neg_pairs.add(pair)

    tp = fp = tn = fn = 0

    # Evaluate all labeled pairs: positives (gold duplicates) and explicit negatives
    for pair in sorted(gold_pos_pairs | gold_neg_pairs):
        a_id, b_id = pair
        a = by_id.get(a_id)
        b = by_id.get(b_id)
        if a is None or b is None:
            raise ValueError(f"Unknown record id in pair {pair}")

        pred_dup = _predict_duplicate(a, b)
        is_gold_dup = pair in gold_pos_pairs

        if is_gold_dup and pred_dup:
            tp += 1
        elif is_gold_dup and not pred_dup:
            fn += 1
        elif (not is_gold_dup) and pred_dup:
            fp += 1
        else:
            tn += 1

    total = tp + fp + tn + fn
    if total == 0:
        raise ValueError("No labeled decisions in dataset.")

    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    return MergeProofCoreMetrics(
        precision=precision,
        recall=recall,
        harmful_decisions=fp,
        total_decisions=total,
        true_positives=tp,
        false_positives=fp,
        true_negatives=tn,
        false_negatives=fn,
    )


def main() -> None:
    args = _parse_args()
    data = _load_dataset(args.dataset)

    metrics = evaluate_core(
        records=data["records"],
        gold_clusters=data["gold_clusters"],
        non_duplicate_pairs=data["non_duplicate_pairs"],
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(asdict(metrics), f, indent=2, sort_keys=True)

    print("=== MergeProof core baseline metrics ===")
    print(f"Dataset:          {args.dataset}")
    print(f"Metrics JSON:     {args.output}")
    print(f"Precision:        {metrics.precision:.4f}")
    print(f"Recall:           {metrics.recall:.4f}")
    print(f"Harmful decisions (FP): {metrics.harmful_decisions}")
    print(f"Total decisions:  {metrics.total_decisions}")
    print(f"TP: {metrics.true_positives}  FP: {metrics.false_positives}  "
          f"TN: {metrics.true_negatives}  FN: {metrics.false_negatives}")


if __name__ == "__main__":  # pragma: no cover
    main()

