#!/usr/bin/env python3
"""
MergeProof Statistical Metrics & KIO Decision Logic

This module provides:
- Binary classification metrics (precision, recall, accuracy, HMR) with Wilson CIs
- CI-aware stage/tier decision logic (KEEP/INTEGRATE/OMIT)
- Serialization for JSON output

Key principle: Decisions use confidence bounds, not raw point estimates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


@dataclass
class MetricWithCI:
    """A metric value with Wilson 95% confidence interval."""
    value: float
    ci_lower: float
    ci_upper: float
    n: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "value": round(self.value, 4),
            "ci_lower": round(self.ci_lower, 4),
            "ci_upper": round(self.ci_upper, 4),
            "n": self.n,
        }


def wilson_ci(successes: int, trials: int, z: float = 1.96) -> Tuple[float, float, float]:
    """
    Compute Wilson confidence interval for a proportion.
    
    Args:
        successes: Number of successful trials
        trials: Total number of trials
        z: Z-score for confidence level (1.96 for 95%, 2.576 for 99%)
    
    Returns:
        (point_estimate, lower_bound, upper_bound)
    
    Reference: https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval#Wilson_score_interval
    """
    if trials == 0:
        return (0.0, 0.0, 0.0)
    
    p = successes / trials
    z2 = z * z
    
    denominator = 1 + (z2 / trials)
    center = (p + (z2 / (2 * trials))) / denominator
    
    margin = (z / denominator) * math.sqrt(
        (p * (1 - p) / trials) + (z2 / (4 * trials * trials))
    )
    
    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)
    
    return (p, lower, upper)


def compute_binary_metrics(decisions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute binary classification metrics with Wilson 95% CIs.
    
    Assumes decisions have:
    - "ground_truth": "MERGE" | "BLOCK"
    - "prediction": "MERGE" | "BLOCK"
    
    Metrics:
    - precision: TP / (TP + FP) - of predicted MERGE, how many were correct
    - recall: TP / (TP + FN) - of true MERGE, how many did we predict
    - accuracy: (TP + TN) / n - overall correctness
    - harmful_merge_rate (HMR): FP / n - predicted MERGE when truth was BLOCK
    
    Returns dict with MetricWithCI objects for each metric.
    """
    if not decisions:
        # Return empty metrics
        return {
            "precision": MetricWithCI(0.0, 0.0, 0.0, 0),
            "recall": MetricWithCI(0.0, 0.0, 0.0, 0),
            "accuracy": MetricWithCI(0.0, 0.0, 0.0, 0),
            "harmful_merge_rate": MetricWithCI(0.0, 0.0, 0.0, 0),
        }
    
    n = len(decisions)
    
    # Count confusion matrix
    tp = 0  # True Positive: predicted MERGE, truth MERGE
    fp = 0  # False Positive: predicted MERGE, truth BLOCK (harmful)
    tn = 0  # True Negative: predicted BLOCK, truth BLOCK
    fn = 0  # False Negative: predicted BLOCK, truth MERGE
    
    for d in decisions:
        truth = d["ground_truth"]
        pred = d["prediction"]
        
        if pred == "MERGE" and truth == "MERGE":
            tp += 1
        elif pred == "MERGE" and truth == "BLOCK":
            fp += 1
        elif pred == "BLOCK" and truth == "BLOCK":
            tn += 1
        elif pred == "BLOCK" and truth == "MERGE":
            fn += 1
    
    # Precision: TP / (TP + FP) - of predicted MERGE, how many were correct
    precision_p, precision_lower, precision_upper = wilson_ci(tp, tp + fp) if (tp + fp) > 0 else (0.0, 0.0, 0.0)
    
    # Recall: TP / (TP + FN) - of true MERGE, how many did we predict
    recall_p, recall_lower, recall_upper = wilson_ci(tp, tp + fn) if (tp + fn) > 0 else (0.0, 0.0, 0.0)
    
    # Accuracy: (TP + TN) / n - overall correctness
    accuracy_p, accuracy_lower, accuracy_upper = wilson_ci(tp + tn, n)
    
    # Harmful Merge Rate (HMR): FP / n - predicted MERGE when truth was BLOCK
    hmr_p, hmr_lower, hmr_upper = wilson_ci(fp, n)
    
    return {
        "precision": MetricWithCI(precision_p, precision_lower, precision_upper, tp + fp),
        "recall": MetricWithCI(recall_p, recall_lower, recall_upper, tp + fn),
        "accuracy": MetricWithCI(accuracy_p, accuracy_lower, accuracy_upper, n),
        "harmful_merge_rate": MetricWithCI(hmr_p, hmr_lower, hmr_upper, n),
    }


def serialize_metrics(metrics: Dict[str, MetricWithCI]) -> Dict[str, Dict[str, Any]]:
    """Convert MetricWithCI objects to JSON-serializable dicts."""
    return {k: v.to_dict() for k, v in metrics.items()}


def decide_stage_and_tier(
    metrics: Dict[str, MetricWithCI],
) -> Tuple[str, str, List[str]]:
    """
    Decide stage (prototype/pilot/production/premium) and tier (KEEP/INTEGRATE/OMIT)
    based on CI-aware thresholds.
    
    Uses confidence bounds, not raw point estimates.
    
    Stages:
    - prototype: n < 50 or failing basic thresholds
    - pilot: n >= 50, passing basic thresholds but not production
    - production: n >= 200, passing production thresholds
    - premium: n >= 600, passing premium thresholds
    
    Tiers:
    - KEEP: Stage >= pilot, all thresholds met
    - INTEGRATE: Stage == pilot, thresholds partially met (requires refinement)
    - OMIT: Stage == prototype or thresholds failed
    
    Returns: (stage, tier, list_of_reasons)
    """
    n = metrics["accuracy"].n
    precision = metrics["precision"]
    recall = metrics["recall"]
    accuracy = metrics["accuracy"]
    hmr = metrics["harmful_merge_rate"]
    
    reasons: List[str] = []
    
    # Stage decision based on n and thresholds
    if n < 50:
        stage = "prototype"
        reasons.append(f"n={n} < 50 (insufficient data for validation)")
    elif n < 200:
        stage = "pilot"
        reasons.append(f"n={n} (50 <= n < 200, pilot threshold)")
    elif n < 600:
        stage = "production"
        reasons.append(f"n={n} (200 <= n < 600, production threshold)")
    else:
        stage = "premium"
        reasons.append(f"n={n} (>= 600, premium threshold)")
    
    # Threshold checks (using CI upper bounds for safety)
    # For prototype/pilot: basic safety (HMR CI upper <= 0.10)
    # For production: tighter safety (HMR CI upper <= 0.05)
    # For premium: very tight safety (HMR CI upper <= 0.02)
    
    hmr_upper = hmr.ci_upper
    precision_lower = precision.ci_lower
    recall_lower = recall.ci_lower
    
    # HMR thresholds by stage
    hmr_thresholds = {
        "prototype": 0.10,
        "pilot": 0.10,
        "production": 0.05,
        "premium": 0.02,
    }
    
    hmr_threshold = hmr_thresholds.get(stage, 0.10)
    
    # Check HMR (safety gate)
    if hmr_upper > hmr_threshold:
        tier = "OMIT"
        reasons.append(f"HMR CI upper ({hmr_upper:.4f}) > threshold ({hmr_threshold}) - unsafe")
        return (stage, tier, reasons)
    
    # For pilot+, check precision/recall
    if stage in ("pilot", "production", "premium"):
        # Minimum precision/recall thresholds
        min_precision = 0.70  # At least 70% precision
        min_recall = 0.60     # At least 60% recall
        
        if precision_lower < min_precision:
            tier = "INTEGRATE" if stage == "pilot" else "OMIT"
            reasons.append(f"Precision CI lower ({precision_lower:.4f}) < threshold ({min_precision})")
            return (stage, tier, reasons)
        
        if recall_lower < min_recall:
            tier = "INTEGRATE" if stage == "pilot" else "OMIT"
            reasons.append(f"Recall CI lower ({recall_lower:.4f}) < threshold ({min_recall})")
            return (stage, tier, reasons)
    
    # All thresholds met
    if stage == "prototype":
        tier = "OMIT"  # Prototype is always OMIT (not ready)
        reasons.append("Stage is prototype (not ready for integration)")
    elif stage == "pilot":
        tier = "INTEGRATE"  # Pilot can be integrated with refinement
        reasons.append("Stage is pilot (ready for integration with refinement)")
    elif stage in ("production", "premium"):
        tier = "KEEP"  # Production+ is KEEP
        reasons.append(f"Stage is {stage} (ready for production use)")
    
    return (stage, tier, reasons)

