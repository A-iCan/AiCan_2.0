#!/usr/bin/env python3
"""
AiDSM Statistical Gate (Human-Orchestrated Model Implementation).
Performs a two-sample T-test on baseline (main) vs. experiment (PR) metrics.

Exits 0 (Pass) if the experiment is not significantly worse than the baseline.
Exits 1 (Fail) if a statistically significant regression is detected.

Authority: SOP v24.1 - AiDSM Statistical Validation
"""

import json
import sys
import numpy as np
from scipy import stats
import logging

# --- Configuration ---
METRIC_KEY = "execution_time_ms"  # The key to extract from the JSON test results
ALPHA_LEVEL = 0.01                 # p-value threshold for significance (H0M)
REGRESSION_THRESHOLD = 0.05        # 5% slowdown is the max tolerable effect
# ---------------------

logging.basicConfig(level=logging.INFO, format='[StatGate] %(message)s')

def load_metrics(filepath):
    """Loads test results from a JSON file."""
    try:
        with open(filepath, 'r') as f:
            # Assumes file is a list of metric objects: [{"execution_time_ms": 120}, ...]
            data = json.load(f)
        
        metrics = [record.get(METRIC_KEY) for record in data if record.get(METRIC_KEY) is not None]
        
        if len(metrics) < 5:
            logging.error(f"Error: Insufficient data (N={len(metrics)} < 5) in {filepath}.")
            return None
        
        return metrics
    except Exception as e:
        logging.error(f"Error loading or parsing {filepath}: {e}")
        return None

def main(control_file, treatment_file):
    logging.info(f"Analyzing {control_file} (Control) vs. {treatment_file} (Treatment)...")
    
    control_metrics = load_metrics(control_file)
    treatment_metrics = load_metrics(treatment_file)

    if control_metrics is None or treatment_metrics is None:
        logging.error("Failed to load metrics. Aborting analysis.")
        sys.exit(1)  # FAIL (Data Error)

    # Perform an independent two-sample T-test (Welch's T-test)
    # H0 (Null Hypothesis): The two samples have identical average values.
    # We are looking for a *regression* (treatment > control)
    try:
        t_stat, p_value = stats.ttest_ind(
            control_metrics, 
            treatment_metrics, 
            equal_var=False, 
            alternative='less'  # Test if control mean is LESS than treatment mean
        )
    except Exception as e:
        logging.error(f"Statistical test failed: {e}")
        sys.exit(1)

    mean_control = np.mean(control_metrics)
    mean_treatment = np.mean(treatment_metrics)
    effect_size = (mean_treatment - mean_control) / mean_control

    logging.info(f"Control Mean: {mean_control:.2f}ms (N={len(control_metrics)})")
    logging.info(f"Treatment Mean: {mean_treatment:.2f}ms (N={len(treatment_metrics)})")
    logging.info(f"Effect Size (Regression): {effect_size*100:.2f}%")
    logging.info(f"P-Value (for regression): {p_value:.4f}")

    # --- Decision Logic (H0M Gate) ---
    is_significant = p_value < ALPHA_LEVEL
    is_regression = effect_size > REGRESSION_THRESHOLD

    if is_significant and is_regression:
        logging.error(f"❌ FAIL: Statistically significant REGRESSION detected.")
        logging.error(f"   (P-Value: {p_value:.4f} < {ALPHA_LEVEL})")
        logging.error(f"   (Effect: {effect_size*100:.2f}% > {REGRESSION_THRESHOLD*100}%)")
        sys.exit(1)  # FAIL (Regression)
    
    logging.info(f"✅ PASS: No statistically significant regression detected.")
    sys.exit(0)  # PASS

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 run_statistical_test.py <control_results.json> <treatment_results.json>")
        sys.exit(1)
    
    main(sys.argv[1], sys.argv[2])

