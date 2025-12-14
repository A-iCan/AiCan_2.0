#!/usr/bin/env python3
"""
TAA1st skeleton: power analysis & experiment pre-registration checks.
Usage:
  python src/aican/testing/taa1st.py --sample-size 100 --alpha 0.05 --power 0.8 --baseline 0.01 --delta 0.2
"""
import argparse
import math
import sys
from math import sqrt

def compute_z(alpha):
    # two-sided alpha -> z_{1-alpha/2}
    import scipy.stats as st
    return st.norm.ppf(1 - alpha/2)

def compute_sample_size(baseline_p, delta_rel, alpha=0.05, power=0.8):
    # delta_rel is relative change (e.g., 0.2 -> 20% relative)
    p1 = baseline_p
    p2 = baseline_p * (1 + delta_rel)
    pbar = (p1 + p2)/2
    z_alpha = compute_z(alpha)
    import scipy.stats as st
    z_beta = st.norm.ppf(power)
    numerator = (z_alpha * sqrt(2 * pbar * (1 - pbar)) + z_beta * sqrt(p1*(1-p1) + p2*(1-p2)))**2
    denom = (p2 - p1)**2
    n = numerator / denom
    return math.ceil(n)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=float, required=True)
    parser.add_argument("--delta", type=float, required=True, help="Absolute delta e.g., 0.002")
    parser.add_argument("--delta-rel", type=float, default=None, help="Relative delta (e.g., 0.2 = 20%)")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--power", type=float, default=0.8)
    args = parser.parse_args()

    baseline = args.baseline
    if args.delta_rel is not None:
        delta_rel = args.delta_rel
    else:
        if baseline == 0:
            print("Cannot compute relative delta when baseline=0; provide --delta-rel")
            sys.exit(1)
        delta_rel = args.delta / baseline

    n = compute_sample_size(baseline, delta_rel, alpha=args.alpha, power=args.power)
    print(f"Baseline: {baseline}, relative delta requested: {delta_rel*100:.2f}%")
    print(f"Required sample size per arm: {n}")

if __name__ == "__main__":
    main()
