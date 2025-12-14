# src/aican/monetization/calibrate.py
"""
Simple calibration for MergeProof pricing heuristics.

CSV input columns:
  performance_delta, accessibility_delta, case_study_mentioned (0/1), actual_price_usd

Outputs a simple linear model mapping features -> price USD and prints suggested env var thresholds.
"""

import argparse
import csv
import math
import sys

def load_csv(path):
    rows = []
    with open(path) as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            rows.append(r)
    return rows

def fit_linear_model(rows):
    # features: intercept, performance_delta, accessibility_delta, case_study
    X = []
    y = []
    for r in rows:
        try:
            perf = float(r.get("performance_delta", 0))
            acc = float(r.get("accessibility_delta", 0))
            cs = float(r.get("case_study_mentioned", 0))
            price = float(r.get("actual_price_usd", 0))
        except Exception:
            continue
        X.append([1.0, perf, acc, cs])
        y.append(price)
    # compute normal eq: w = (X^T X)^{-1} X^T y
    import numpy as np
    X = np.array(X)
    y = np.array(y)
    if X.shape[0] < 4:
        raise RuntimeError("Too few rows to fit model; need at least 4")
    w = np.linalg.pinv(X.T.dot(X)).dot(X.T).dot(y)
    return w  # [intercept, perf_coef, acc_coef, cs_coef]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    args = parser.parse_args()
    rows = load_csv(args.csv)
    w = fit_linear_model(rows)
    print("Fitted linear model (price_usd) = intercept + perf*coef + acc*coef + case_study*coef")
    print("intercept, perf_coef, acc_coef, case_study_coef")
    print(",".join(map(str, w)))
    print("\nSuggested env vars:")
    # Suggest thresholds: standard at perf_coef > 10, premium at perf_coef > 20 using median perf
    import numpy as np
    perfs = [float(r.get("performance_delta", 0)) for r in rows]
    median_perf = np.median(perfs) if perfs else 0
    print(f"MERGEPROOF_PREMIUM_THRESHOLD={int(median_perf*2 + 10)}")
    print(f"MERGEPROOF_STANDARD_THRESHOLD={int(max(1, median_perf + 5))}")
    print("Tune MERGEPROOF_BASE_VALUE to intercept or price baseline")

if __name__ == "__main__":
    main()
