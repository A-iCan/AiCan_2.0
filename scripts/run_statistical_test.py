#!/usr/bin/env python3
"""
AiDSM Statistical Gate (H0M Implementation).
Performs a two-sample T-test to check for performance regressions.
"""
import sys
import csv
import logging
import json

# --- [INTEGRATE] Scientific/Statistical Dependencies ---
try:
    import numpy as np
    from scipy import stats
except ImportError:
    print("[ERROR] Missing scientific libraries. Run 'pip install numpy scipy'.")
    # Exit 2 to fail the GitHub Actions job
    sys.exit(2)

logging.basicConfig(level=logging.INFO, format='[StatGate] %(message)s')

# H0 (Null Hypothesis): The treatment is NOT worse than the baseline.
# We test for a one-sided regression.
ALPHA = 0.01 # p-value threshold (H0M standard)

def load_metrics_from_csv(filepath):
    """Loads benchmark data from a CSV file."""
    try:
        with open(filepath, 'r') as f:
            reader = csv.reader(f)
            header = next(reader) # Skip header
            # Assumes benchmark data is in the first column
            return [float(row[0]) for row in reader if row]
    except Exception as e:
        logging.error(f"Error loading data from {filepath}: {e}")
        return None

def main(baseline_path, treatment_path):
    baseline_data = load_metrics_from_csv(baseline_path)
    treatment_data = load_metrics_from_csv(treatment_path)

    if not baseline_data or not treatment_data or len(baseline_data) < 5 or len(treatment_data) < 5:
        logging.error(f"Insufficient data for analysis. Baseline (n={len(baseline_data) if baseline_data else 0}), Treatment (n={len(treatment_data) if treatment_data else 0}).")
        logging.error("Failing gate. Both control and treatment must have at least 5 data points.")
        sys.exit(1) # Fail the gate if data is insufficient

    baseline_mean = np.mean(baseline_data)
    treatment_mean = np.mean(treatment_data)
    
    logging.info(f"Baseline (main) mean: {baseline_mean:.4f}")
    logging.info(f"Treatment (PR) mean: {treatment_mean:.4f}")

    # --- [INTEGRATE] Microsoft ExP Pattern (Welch's T-test) ---
    # We use Welch's T-test (equal_var=False) as it's more robust.
    # We are testing if the treatment (PR) is *worse* (slower/higher) than the baseline (main).
    # `alternative='greater'` tests if `treatment_data.mean()` > `baseline_data.mean()`.
    
    t_stat, p_value = stats.ttest_ind(
        treatment_data, 
        baseline_data, 
        equal_var=False, 
        alternative='greater' # Test for regression (treatment > baseline)
    )

    logging.info(f"T-statistic: {t_stat:.4f}, P-value: {p_value:.4f}")

    # --- [INTEGRATE] Zero Regression Mandate ---
    if p_value < ALPHA and t_stat > 0:
        # P-value is significant AND the treatment mean is greater.
        # This is a statistically significant regression.
        logging.error(f"--- ❌ AiDSM GATE FAILED (REGRESSION) ---")
        logging.error(f"Result: Statistically significant performance DEGRADATION detected.")
        logging.error(f"P-value ({p_value:.4f}) < Alpha ({ALPHA}). PR is blocked.")
        sys.exit(1) # Exit 1 to fail the GitHub Actions job
    else:
        # No statistically significant regression detected.
        logging.info(f"--- ✅ AiDSM GATE PASSED (ZERO REGRESSION) ---")
        logging.info(f"Result: No statistically significant regression detected.")
        sys.exit(0)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 run_statistical_test.py <baseline_csv_path> <treatment_csv_path>")
        sys.exit(1)
    
    main(sys.argv[1], sys.argv[2])
