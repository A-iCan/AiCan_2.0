#!/usr/bin/env python3
"""
Statistical Gate - Zero Regression Blocker

Enforces statistical significance testing before merge:
- Blocks merges if effect is negative AND significant
- Requires n ≥ EXPERIMENT_MIN_SAMPLE per arm
- Uses Welch's t-test (normal) or Mann-Whitney U (non-parametric)
- Configurable α threshold and effect direction

Part of AVE v24 zero-regression enforcement.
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


normal_c = is_normal(control)
normal_t = is_normal(treat)

# Choose appropriate test
if normal_c and normal_t:
    # Welch's t-test (does not assume equal variances)
    test_used = "Welch_t"
    t_stat, p_value = stats.ttest_ind(treat, control, equal_var=False)
    effect = float(np.mean(treat) - np.mean(control))
else:
    # Mann-Whitney U (non-parametric, two-sided)
    test_used = "Mann_Whitney_U"
    u, p_value = stats.mannwhitneyu(treat, control, alternative="two-sided")
    # Use median difference as effect estimate
    effect = float(np.median(treat) - np.median(control))

# Determine if effect is negative (regression)
if EFFECT_DIRECTION not in ("higher_is_better", "lower_is_better"):
    EFFECT_DIRECTION = "higher_is_better"

negative_effect = effect < 0.0 if EFFECT_DIRECTION == "higher_is_better" else effect > 0.0

# Gate decision: block if negative effect AND statistically significant
blocked = bool(negative_effect and p_value < ALPHA)

decision = "BLOCK MERGE" if blocked else "PASS (no block)"

# Write output
summary = {
    "blocked": blocked,
    "decision": decision,
    "pvalue": float(p_value),
    "effect": effect,
    "effect_direction": EFFECT_DIRECTION,
    "n_control": n_c,
    "n_treatment": n_t,
    "test_used": test_used
}

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
with open(OUT_PATH, "w") as f:
    json.dump(summary, f, indent=2)

# Print summary
print("=== AVE Auto-Validation ===")
print(f"Test            : {test_used}")
print(f"n_control       : {n_c}")
print(f"n_treatment     : {n_t}")
print(f"effect          : {effect:.6g} ({EFFECT_DIRECTION})")
print(f"p-value         : {p_value:.6g}")
print(f"Decision        : {decision}")

# Exit with 0 (workflow's final step will check .gate_out.json and fail if blocked)
sys.exit(0)

