#!/usr/bin/env python3
"""
AiDSM Statistical Gate (H0M Implementation).
Performs a two-sample T-test to check for performance regressions.

TAA1co Compliant Version (v3):
- Fixes W0718 (Catching too general exception)
- Fixes all Pylint errors (W1203, W0612, C0116, W0611, W1309).
- Adds docstrings, removes unused imports, uses lazy logging.
"""
import sys
import csv
import logging
# OMITTED: import json (W0611: Unused import)

# --- [INTEGRATE] Scientific/Statistical Dependencies ---
try:
    import numpy as np
    from scipy import stats
except ImportError:
    print("[ERROR] Missing scientific libraries. Run 'pip install numpy scipy'.")
    sys.exit(2)

logging.basicConfig(level=logging.INFO, format='[StatGate] %(message)s')

ALPHA = 0.01  # p-value threshold (H0M standard)


def load_metrics(filepath):
    """Loads benchmark data from a CSV file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            _ = next(reader)  # FIX: (W0612) Use '_' for unused 'header' variable
            return [float(row[0]) for row in reader if row]
    # FIX: (W0718) Catch specific exceptions, not general 'Exception'
    except (IOError, csv.Error, ValueError) as e:
        logging.error("Error loading data from %s: %s", filepath, e)
        return None


def main(baseline_path, treatment_path):
    """
    Main entry point for the statistical gate.
    Loads data and performs a T-test for regression.
    """  # FIX: (C0116) Added missing function docstring

    baseline_data = load_metrics(baseline_path)
    treatment_data = load_metrics(treatment_path)

    baseline_n = len(baseline_data) if baseline_data else 0
    treatment_n = len(treatment_data) if treatment_data else 0

    if not baseline_data or not treatment_data or baseline_n < 5 or treatment_n < 5:
        logging.error(
            "Insufficient data. Baseline (n=%s), Treatment (n=%s). Both need >= 5 points.",
            baseline_n,
            treatment_n
        )
        sys.exit(1)  # Fail the gate

    baseline_mean = np.mean(baseline_data)
    treatment_mean = np.mean(treatment_data)

    logging.info("Baseline (main) mean: %.4f", baseline_mean)
    logging.info("Treatment (PR) mean: %.4f", treatment_mean)

    t_stat, p_value = stats.ttest_ind(
        treatment_data,
        baseline_data,
        equal_var=False,
        alternative='greater'  # Test for regression (treatment > baseline)
    )

    logging.info("T-statistic: %.4f, P-value: %.4f", t_stat, p_value)

    if p_value < ALPHA and t_stat > 0:
        logging.error("--- ❌ AiDSM GATE FAILED (REGRESSION) ---")
        logging.error("Result: Statistically significant performance DEGRADATION detected.")
        logging.error("P-value (%.4f) < Alpha (%.4f). PR is blocked.", p_value, ALPHA)
        sys.exit(1)  # Exit 1 to fail the GitHub Actions job
    else:
        logging.info("--- ✅ AiDSM GATE PASSED (ZERO REGRESSION) ---")
        logging.info("Result: No statistically significant regression detected.")
        sys.exit(0)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 run_statistical_test.py <baseline_csv_path> <treatment_csv_path>")
        sys.exit(1)

    main(sys.argv[1], sys.argv[2])
