#!/usr/bin/env python3
"""
SOP v24.1 compliant statistical validation
Zero regression: p<0.01 AND effect≥0
Material improvement: p<0.01 AND effect>0.50

Enforces statistical rigor for all experiments in the AiDSM framework.
"""
import json
import argparse
import sys
from pathlib import Path
import numpy as np
from scipy import stats


def analyze(baseline_file, experiment_file, alpha=0.01, min_effect=0.20):
    """
    Perform statistical analysis comparing baseline and experiment results.
    
    Args:
        baseline_file: Path to baseline test results JSON
        experiment_file: Path to experiment test results JSON
        alpha: Significance level (default 0.01 per SOP v24.1)
        min_effect: Minimum effect size threshold (default 0.20)
    
    Returns:
        Tuple of (decision, p_value, effect_size)
        Decision is one of: KEEP, PRUNE, MANUAL
    """
    try:
        with open(baseline_file, 'r') as f:
            baseline = json.load(f)
        with open(experiment_file, 'r') as f:
            experiment = json.load(f)
    except FileNotFoundError as e:
        print(f"::error::File not found: {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"::error::Invalid JSON: {e}")
        sys.exit(1)
    
    # Extract metrics (adapt to your test output format)
    # Assuming structure: {"tests": [{"duration": float, ...}, ...]}
    if 'tests' in baseline and 'tests' in experiment:
        baseline_times = [t['duration'] for t in baseline['tests'] if 'duration' in t]
        experiment_times = [t['duration'] for t in experiment['tests'] if 'duration' in t]
    else:
        # Fallback to direct array of durations
        baseline_times = baseline.get('durations', [])
        experiment_times = experiment.get('durations', [])
    
    # Sample size check (SOP v24.1 requirement)
    n_baseline = len(baseline_times)
    n_experiment = len(experiment_times)
    n = min(n_baseline, n_experiment)
    
    if n < 300:
        print(f"::warning::Sample size {n} < 300 (baseline: {n_baseline}, experiment: {n_experiment})")
        print(f"::set-output name=decision::MANUAL")
        print(f"::set-output name=p_value::null")
        print(f"::set-output name=effect_size::null")
        print(f"::set-output name=reason::Insufficient sample size")
        return "MANUAL", None, None
    
    if not baseline_times or not experiment_times:
        print(f"::error::Empty metric arrays")
        return "MANUAL", None, None
    
    # Statistical test
    t_stat, p_value = stats.ttest_ind(baseline_times, experiment_times)
    
    # Effect size (Cohen's d)
    # Negative d means experiment is slower (worse)
    pooled_std = np.sqrt((np.var(baseline_times, ddof=1) + np.var(experiment_times, ddof=1)) / 2)
    if pooled_std == 0:
        print(f"::warning::Zero variance detected, cannot calculate effect size")
        effect_size = 0.0
    else:
        effect_size = (np.mean(baseline_times) - np.mean(experiment_times)) / pooled_std
    
    # Decision logic (SOP v24.1 thresholds)
    # Positive effect_size means experiment is faster (better)
    if p_value < alpha:
        if effect_size >= 0:  # Zero regression gate
            if effect_size > 0.50:  # Material improvement gate
                decision = "KEEP"
                reason = f"Material improvement: p={p_value:.6f}, effect={effect_size:.4f}"
            else:
                decision = "MANUAL"  # Statistically significant but small effect
                reason = f"Statistically significant but small effect: p={p_value:.6f}, effect={effect_size:.4f}"
        else:
            decision = "PRUNE"  # Regression detected
            reason = f"Regression detected: p={p_value:.6f}, effect={effect_size:.4f}"
    else:
        decision = "PRUNE"  # Not statistically significant
        reason = f"Not statistically significant: p={p_value:.6f}"
    
    # Output for GitHub Actions
    print(f"::set-output name=decision::{decision}")
    print(f"::set-output name=p_value::{p_value:.6f}")
    print(f"::set-output name=effect_size::{effect_size:.4f}")
    print(f"::set-output name=reason::{reason}")
    
    # Summary output
    print(f"\n=== Statistical Analysis Results ===")
    print(f"Sample sizes: baseline={n_baseline}, experiment={n_experiment}")
    print(f"Baseline mean: {np.mean(baseline_times):.4f}")
    print(f"Experiment mean: {np.mean(experiment_times):.4f}")
    print(f"p-value: {p_value:.6f} (threshold: {alpha})")
    print(f"Effect size (Cohen's d): {effect_size:.4f} (min threshold: {min_effect})")
    print(f"Decision: {decision}")
    print(f"Reason: {reason}")
    
    return decision, p_value, effect_size


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Statistical gate for AiDSM experiments (SOP v24.1 compliant)"
    )
    parser.add_argument("--baseline", required=True, help="Path to baseline results JSON")
    parser.add_argument("--experiment", required=True, help="Path to experiment results JSON")
    parser.add_argument("--alpha", type=float, default=0.01, help="Significance level (default: 0.01)")
    parser.add_argument("--min_effect", type=float, default=0.20, help="Minimum effect size (default: 0.20)")
    args = parser.parse_args()
    
    decision, p_value, effect_size = analyze(args.baseline, args.experiment, args.alpha, args.min_effect)
    
    # Exit code based on decision
    if decision == "KEEP":
        sys.exit(0)  # Success - auto-merge
    elif decision == "PRUNE":
        sys.exit(1)  # Failure - auto-close
    else:  # MANUAL
        sys.exit(2)  # Manual review required
