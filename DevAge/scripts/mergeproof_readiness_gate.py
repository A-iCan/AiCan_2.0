#!/usr/bin/env python3

"""
MergeProof launch readiness gate.

Adversarial, scientific gate around MergeProof evaluation metrics.

Inputs
------
A JSON metrics file (e.g. DevAge/mergeproof_notebook/experiments/.../metrics.json)
that contains, at minimum:

    - precision
    - recall
    - total_decisions  (or n_decisions, decision_count, n_pairs)
    - harmful_decisions (or false_positives, harmful_merges)

Outputs
-------
- Human-readable summary to stdout
- Optional JSON summary to --output-json
- Non-zero exit code if gate fails (for CI wiring)

Default thresholds (aligned with cautious, adversarial analysis):
- precision ≥ 0.98
- recall ≥ 0.85
- harmful merge rate upper bound (95% conf) ≤ 0.005 (0.5%)
- total decisions ≥ 600

Exit codes
----------
- 0: Gate PASSED (service validation safe under current thresholds)
- 1: Gate FAILED (one or more criteria not met)
- 2: Misconfiguration / metrics file invalid
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class MergeProofThresholds:
    precision_min: float = 0.98
    recall_min: float = 0.85
    harmful_rate_max: float = 0.005
    min_decisions: int = 600
    confidence: float = 0.95


@dataclass
class MergeProofMetrics:
    precision: float
    recall: float
    harmful_decisions: int
    total_decisions: int

    @property
    def harmful_rate(self) -> float:
        if self.total_decisions <= 0:
            return 0.0
        return self.harmful_decisions / self.total_decisions


@dataclass
class ReadinessResult:
    is_ready: bool
    reasons: List[str]
    metrics: MergeProofMetrics
    thresholds: MergeProofThresholds
    harmful_rate_upper: float


_Z_FOR_CONFIDENCE = {
    0.90: 1.6448536269514722,
    0.95: 1.959963984540054,
    0.99: 2.5758293035489004,
}


def compute_harmful_rate_upper_bound(
    harmful_decisions: int,
    total_decisions: int,
    confidence: float = 0.95,
) -> float:
    """
    Compute an upper bound on harmful merge rate.

    For 0 observed harmful decisions, use the "rule of three" generalized to
    arbitrary confidence levels:

        upper ≈ -ln(alpha) / n, where alpha = 1 - confidence

    For >0 harmful decisions, use a normal approximation to the binomial
    proportion with the appropriate z-value.

    This is intentionally conservative and sufficient for gating decisions,
    not for publishing a paper.
    """
    if total_decisions <= 0:
        raise ValueError("total_decisions must be positive")

    if harmful_decisions < 0:
        raise ValueError("harmful_decisions cannot be negative")

    alpha = 1.0 - confidence

    if harmful_decisions == 0:
        # Rule-of-three style bound generalized by confidence
        return -math.log(alpha) / float(total_decisions)

    phat = harmful_decisions / float(total_decisions)

    try:
        z = _Z_FOR_CONFIDENCE[confidence]
    except KeyError as exc:
        raise ValueError(
            f"Unsupported confidence level {confidence}. "
            f"Supported values: {sorted(_Z_FOR_CONFIDENCE.keys())}"
        ) from exc

    se = math.sqrt(max(phat * (1.0 - phat) / float(total_decisions), 1e-12))
    upper = phat + z * se
    return min(1.0, max(0.0, upper))


def _find_numeric_in_mapping(mapping: Dict[str, Any], candidates: Iterable[str]) -> Optional[float]:
    """
    Search for the first numeric value among candidate keys (case-insensitive).

    Searches top-level first, then one level of nested dicts. This is intentionally
    simple and robust to small schema variations such as:

        {"precision": 0.9}
        {"metrics": {"precision": 0.9}}
    """
    lowered = {k.lower(): v for k, v in mapping.items()}

    for key in candidates:
        key_l = key.lower()
        if key_l in lowered and isinstance(lowered[key_l], (int, float)):
            return float(lowered[key_l])

    for value in mapping.values():
        if isinstance(value, dict):
            nested = {k.lower(): v for k, v in value.items()}
            for key in candidates:
                key_l = key.lower()
                if key_l in nested and isinstance(nested[key_l], (int, float)):
                    return float(nested[key_l])

    return None


def load_metrics_from_json(path: Path) -> MergeProofMetrics:
    """
    Load MergeProof metrics from a JSON file.

    Expected keys (top-level or nested under "metrics" or similar):
    - precision
    - recall
    - total_decisions | n_decisions | decision_count | n_pairs
    - harmful_decisions | false_positives | harmful_merges

    Raises ValueError if required fields are missing.
    """
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    if not isinstance(raw, dict):
        raise ValueError(f"Metrics JSON must be an object, got {type(raw)!r}")

    precision = _find_numeric_in_mapping(raw, ["precision", "precision_score"])
    recall = _find_numeric_in_mapping(raw, ["recall", "recall_score"])
    total_decisions_val = _find_numeric_in_mapping(
        raw, ["total_decisions", "n_decisions", "decision_count", "n_pairs"]
    )
    harmful_val = _find_numeric_in_mapping(
        raw,
        [
            "harmful_decisions",
            "false_positives",
            "harmful_merges",
            "harmful_merge_count",
        ],
    )

    missing: List[str] = []
    if precision is None:
        missing.append("precision")
    if recall is None:
        missing.append("recall")
    if total_decisions_val is None:
        missing.append("total_decisions")
    if harmful_val is None:
        missing.append("harmful_decisions")

    if missing:
        raise ValueError(
            "Missing required metric fields in metrics JSON: " + ", ".join(missing)
        )

    total_decisions = int(total_decisions_val)
    harmful_decisions = int(harmful_val)

    return MergeProofMetrics(
        precision=float(precision),
        recall=float(recall),
        harmful_decisions=harmful_decisions,
        total_decisions=total_decisions,
    )


def evaluate_readiness(
    metrics: MergeProofMetrics,
    thresholds: MergeProofThresholds,
) -> ReadinessResult:
    harmful_upper = compute_harmful_rate_upper_bound(
        metrics.harmful_decisions,
        metrics.total_decisions,
        confidence=thresholds.confidence,
    )

    reasons: List[str] = []

    if metrics.total_decisions < thresholds.min_decisions:
        reasons.append(
            f"total_decisions {metrics.total_decisions} < min_decisions {thresholds.min_decisions}"
        )

    if metrics.precision < thresholds.precision_min:
        reasons.append(
            f"precision {metrics.precision:.3f} < precision_min {thresholds.precision_min:.3f}"
        )

    if metrics.recall < thresholds.recall_min:
        reasons.append(
            f"recall {metrics.recall:.3f} < recall_min {thresholds.recall_min:.3f}"
        )

    if harmful_upper > thresholds.harmful_rate_max:
        reasons.append(
            "harmful_rate_upper {:.4f} > harmful_rate_max {:.4f}".format(
                harmful_upper,
                thresholds.harmful_rate_max,
            )
        )

    is_ready = len(reasons) == 0

    return ReadinessResult(
        is_ready=is_ready,
        reasons=reasons,
        metrics=metrics,
        thresholds=thresholds,
        harmful_rate_upper=harmful_upper,
    )


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MergeProof launch readiness gate.")
    parser.add_argument(
        "--metrics-json",
        type=Path,
        required=True,
        help="Path to metrics.json produced by mergeproof_core_eval.py or similar.",
    )
    parser.add_argument(
        "--precision-min",
        type=float,
        default=0.98,
        help="Minimum required precision.",
    )
    parser.add_argument(
        "--recall-min",
        type=float,
        default=0.85,
        help="Minimum required recall.",
    )
    parser.add_argument(
        "--harmful-rate-max",
        type=float,
        default=0.005,
        help="Maximum acceptable harmful merge rate upper bound.",
    )
    parser.add_argument(
        "--min-decisions",
        type=int,
        default=600,
        help="Minimum required number of merge decisions.",
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.95,
        help="Confidence level for harmful rate bound (0.90, 0.95, 0.99).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Optional path to write machine-readable readiness summary as JSON.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)

    try:
        metrics = load_metrics_from_json(args.metrics_json)
    except Exception as exc:  # noqa: BLE001
        print(f"❌ Failed to load metrics from {args.metrics_json}: {exc}", file=sys.stderr)
        return 2

    thresholds = MergeProofThresholds(
        precision_min=args.precision_min,
        recall_min=args.recall_min,
        harmful_rate_max=args.harmful_rate_max,
        min_decisions=args.min_decisions,
        confidence=args.confidence,
    )

    result = evaluate_readiness(metrics, thresholds)

    print("=== MergeProof Launch Readiness Gate ===")
    print(f"Metrics JSON:  {args.metrics_json}")
    print(f"Precision:     {metrics.precision:.3f}")
    print(f"Recall:        {metrics.recall:.3f}")
    print(f"Decisions:     {metrics.total_decisions}")
    print(
        f"Harmful rate:  {metrics.harmful_rate:.4f} "
        f"(upper {result.harmful_rate_upper:.4f} @ {thresholds.confidence:.2f} conf)"
    )
    print()
    print("Thresholds:")
    print(f"- precision_min:        {thresholds.precision_min:.3f}")
    print(f"- recall_min:           {thresholds.recall_min:.3f}")
    print(f"- harmful_rate_max:     {thresholds.harmful_rate_max:.4f}")
    print(f"- min_decisions:        {thresholds.min_decisions}")
    print(f"- confidence:           {thresholds.confidence:.2f}")
    print()

    if result.is_ready:
        print("✅ Gate PASSED: MergeProof service validation meets all criteria.")
    else:
        print("❌ Gate FAILED: MergeProof service validation does NOT meet criteria.")
        print("Reasons:")
        for reason in result.reasons:
            print(f"- {reason}")

    if args.output_json is not None:
        summary = {
            "is_ready": result.is_ready,
            "reasons": result.reasons,
            "metrics": asdict(result.metrics),
            "thresholds": asdict(result.thresholds),
            "harmful_rate_upper": result.harmful_rate_upper,
        }

        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        with args.output_json.open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, sort_keys=True)
        print(f"\n📝 Wrote readiness summary to {args.output_json}")

    return 0 if result.is_ready else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

