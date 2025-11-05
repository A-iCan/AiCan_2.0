#!/usr/bin/env python3
"""
Statistical Analyzer (Crucible 3.0 Component).
Analyzes experiment results and enforces Hypothesis-Driven Scientific Method rigor.
"""
import sys
import json
import logging
import os
import numpy as np

try:
    import pandas as pd
    from scipy import stats
except ImportError:
    print("[FATAL] Missing dependencies. Run 'pip install pandas scipy numpy'.")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format='[AVE-Analyzer] %(message)s')

def analyze_results(data_path, alpha=0.05):
    """Performs statistical tests (t-test or Mann-Whitney U) on A/B test data."""
    try:
        data = pd.read_csv(data_path)
    except FileNotFoundError:
        logging.error(f"Data file not found: {data_path}")
        sys.exit(1)

    if 'group' not in data.columns or 'metric' not in data.columns:
        logging.error("Data must contain 'group' and 'metric' columns.")
        sys.exit(1)

    control = data[data['group'] == 'control']['metric']
    treatment = data[data['group'] == 'treatment']['metric']

    # Check Normality (Shapiro-Wilk test) to select appropriate test
    # Requires sample size > 3 and non-zero variance
    if len(control) > 3 and control.var() > 0 and len(treatment) > 3 and treatment.var() > 0:
        _, p_norm_c = stats.shapiro(control)
        _, p_norm_t = stats.shapiro(treatment)
        normal_distribution = p_norm_c > alpha and p_norm_t > alpha
    else:
        logging.warning("Cannot reliably test normality (small sample or zero variance). Assuming non-normal distribution.")
        normal_distribution = False

    if normal_distribution:
        test_name = "Independent Samples t-test"
        _, p_value = stats.ttest_ind(treatment, control)
    else:
        test_name = "Mann-Whitney U test (Non-parametric)"
        try:
            # Use Mann-Whitney U if data is not normally distributed
            _, p_value = stats.mannwhitneyu(treatment, control, alternative='two-sided')
        except ValueError:
            # Handle case where all observations are identical
            p_value = 1.0

    # Verdict: Reject or Fail to Reject Null Hypothesis (H0)
    h0_rejected = bool(p_value < alpha) # Ensure boolean type for JSON
    
    report = {
        "test_name": test_name,
        "p_value": float(p_value),
        "alpha": alpha,
        "h0_rejected": h0_rejected,
        "effect_size": float(treatment.mean() - control.mean()),
    }
    return report

if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)

    if len(sys.argv) < 2:
        # Generate mock data for demonstration if no path provided
        logging.info("Generating mock data for demonstration.")
        mock_data = pd.DataFrame({
            'group': ['control']*50 + ['treatment']*50,
            # Generate data where treatment is slightly better (H0 likely rejected)
            'metric': list(np.random.normal(10, 2, 50)) + list(np.random.normal(11.5, 2, 50))
        })
        mock_data.to_csv("results/raw_data.csv", index=False)
        sys.exit(0) # Exit after generating data
        
    DATA_PATH = sys.argv[1]
    report = analyze_results(DATA_PATH)
    
    with open("results/statistical_report.json", "w") as f:
        json.dump(report, f, indent=4)

    logging.info(f"Analysis complete. H0 Rejected: {report['h0_rejected']}. P-Value: {report['p_value']:.4f}")

