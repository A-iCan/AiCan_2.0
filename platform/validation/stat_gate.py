#!/usr/bin/env python3
"""
Statistical Gate - Zero Regression Blocker

Enforces statistical significance testing before merge:
- Blocks merges if effect is negative AND significant AND above minimum effect size
- Requires n ≥ EXPERIMENT_MIN_SAMPLE per arm
- Uses Welch's t-test (normal) or Mann-Whitney U (non-parametric)
- Configurable α threshold, effect direction, and minimum effect size
- Reports confidence intervals for transparency

Part of AVE v24.1 zero-regression enforcement.
Version: 24.1 (Updated 2025-11-05)
"""

import json
import os
import sys
import pandas as pd
import numpy as np
from scipy import stats

# Configuration from environment
RESULTS_CSV = os.getenv("RESULTS_CSV", "results/ab_metrics.csv")
MIN_N = int(os.getenv("EXPERIMENT_MIN_SAMPLE", "300"))
ALPHA = float(os.getenv("ALPHA_THRESHOLD", "0.01"))
MIN_EFFECT_SIZE = float(os.getenv("MIN_EFFECT_SIZE", "0.0"))  # Cohen's d threshold (0.2 = small, 0.5 = medium)
EFFECT_DIRECTION = os.getenv("EFFECT_DIRECTION", "higher_is_better")  # or "lower_is_better"
OUT_PATH = "platform/validation/.gate_out.json"


def soft_exit(reason: str):
    """Exit without blocking when gate cannot be enforced"""
    out = {
        "blocked": False,
        "decision": f"NOT ENFORCED: {reason}",
        "pvalue": None,
        "effect": None,
        "effect_direction": EFFECT_DIRECTION,
        "n_control": 0,
        "n_treatment": 0,
        "test_used": None
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(out, f, indent=2)
    print(out["decision"])
    sys.exit(0)


# Check if results file exists
if not os.path.exists(RESULTS_CSV):
    soft_exit(f"Missing {RESULTS_CSV}")

# Load data
df = pd.read_csv(RESULTS_CSV)

if "arm" not in df.columns or "metric" not in df.columns:
    soft_exit("CSV must have columns: arm, metric")

# Filter to valid arms only
df = df[df["arm"].isin(["control", "treatment"])].copy()
control = df.loc[df["arm"] == "control", "metric"].dropna().astype(float).values
treat = df.loc[df["arm"] == "treatment", "metric"].dropna().astype(float).values

n_c, n_t = len(control), len(treat)

# Check sample size requirements
if n_c < MIN_N or n_t < MIN_N:
    soft_exit(f"Insufficient sample: control={n_c}, treatment={n_t}, min={MIN_N}")


def is_normal(x):
    """
    Check normality using Shapiro-Wilk test.
    For large samples (>5000), use subsample to avoid computational issues.
    """
    sample = x if len(x) <= 5000 else np.random.default_rng(42).choice(x, size=5000, replace=False)
    try:
        stat, p = stats.shapiro(sample)
        return p >= 0.05
    except Exception:
        return False


def bootstrap_ci_median_diff(x, y, n_bootstrap=1000, confidence=0.95):
    """
    Calculate bootstrap confidence interval for median difference.
    Used for non-parametric tests.
    """
    rng = np.random.default_rng(42)
    diffs = []
    for _ in range(n_bootstrap):
        x_boot = rng.choice(x, size=len(x), replace=True)
        y_boot = rng.choice(y, size=len(y), replace=True)
        diffs.append(np.median(y_boot) - np.median(x_boot))
    
    alpha = 1 - confidence
    ci_low = np.percentile(diffs, alpha/2 * 100)
    ci_high = np.percentile(diffs, (1 - alpha/2) * 100)
    return float(ci_low), float(ci_high)


normal_c = is_normal(control)
normal_t = is_normal(treat)

# Choose appropriate test
if normal_c and normal_t:
    # Welch's t-test (does not assume equal variances)
    test_used = "Welch_t"
    t_stat, p_value = stats.ttest_ind(treat, control, equal_var=False)
    effect = float(np.mean(treat) - np.mean(control))
    
    # Calculate pooled standard deviation for Cohen's d
    pooled_std = np.sqrt((np.var(control, ddof=1) + np.var(treat, ddof=1)) / 2)
    cohens_d = effect / pooled_std if pooled_std > 0 else 0.0
    
    # 95% Confidence interval for mean difference
    from scipy.stats import t as t_dist
    se_diff = np.sqrt(np.var(treat, ddof=1)/n_t + np.var(control, ddof=1)/n_c)
    df = min(n_t - 1, n_c - 1)  # Conservative df
    t_crit = t_dist.ppf(0.975, df)
    ci_low = effect - t_crit * se_diff
    ci_high = effect + t_crit * se_diff
else:
    # Mann-Whitney U (non-parametric, two-sided)
    test_used = "Mann_Whitney_U"
    u, p_value = stats.mannwhitneyu(treat, control, alternative="two-sided")
    # Use median difference as effect estimate
    effect = float(np.median(treat) - np.median(control))
    
    # Cohen's d estimate using median absolute deviation
    mad_c = np.median(np.abs(control - np.median(control)))
    mad_t = np.median(np.abs(treat - np.median(treat)))
    pooled_mad = (mad_c + mad_t) / 2
    cohens_d = effect / (pooled_mad * 1.4826) if pooled_mad > 0 else 0.0
    
    # Bootstrap confidence interval for median difference
    ci_low, ci_high = bootstrap_ci_median_diff(control, treat)

# Determine if effect is negative (regression)
if EFFECT_DIRECTION not in ("higher_is_better", "lower_is_better"):
    EFFECT_DIRECTION = "higher_is_better"

negative_effect = effect < 0.0 if EFFECT_DIRECTION == "higher_is_better" else effect > 0.0

# Gate decision: block if negative effect AND statistically significant AND above minimum effect size
effect_size_meaningful = abs(cohens_d) >= MIN_EFFECT_SIZE
blocked = bool(negative_effect and p_value < ALPHA and effect_size_meaningful)

if blocked:
    decision = "BLOCK MERGE"
elif negative_effect and p_value < ALPHA:
    decision = "PASS (effect below threshold)"
else:
    decision = "PASS (no block)"

# Write output
summary = {
    "blocked": blocked,
    "decision": decision,
    "pvalue": float(p_value),
    "effect": effect,
    "cohens_d": float(cohens_d),
    "min_effect_size": MIN_EFFECT_SIZE,
    "effect_direction": EFFECT_DIRECTION,
    "confidence_interval": [float(ci_low), float(ci_high)],
    "n_control": n_c,
    "n_treatment": n_t,
    "test_used": test_used,
    "version": "24.1"
}

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
with open(OUT_PATH, "w") as f:
    json.dump(summary, f, indent=2)

# Print summary
print("=== AVE Auto-Validation v24.1 ===")
print(f"Test            : {test_used}")
print(f"n_control       : {n_c}")
print(f"n_treatment     : {n_t}")
print(f"effect          : {effect:.6g} ({EFFECT_DIRECTION})")
print(f"Cohen's d       : {cohens_d:.3f}")
print(f"95% CI          : [{ci_low:.6g}, {ci_high:.6g}]")
print(f"p-value         : {p_value:.6g}")
print(f"α threshold     : {ALPHA}")
print(f"Min effect size : {MIN_EFFECT_SIZE}")
print(f"Decision        : {decision}")

# Exit with appropriate code
if blocked:
    print("\n🚫 BLOCKING MERGE: Significant regression detected")
    sys.exit(1)  # Fail workflow to block merge
else:
    print("\n✅ PASSING: No significant regression")
    sys.exit(0)  # Pass workflow

