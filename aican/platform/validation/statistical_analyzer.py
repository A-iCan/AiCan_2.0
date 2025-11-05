#!/usr/bin/env python3
"""
Statistical Validation Engine (Crucible 3.0)

Implements H0M statistical testing for hypothesis validation:
- Normality testing (Shapiro-Wilk)
- Independent samples t-test (parametric)
- Mann-Whitney U test (non-parametric)
- Effect size calculation
- Configurable alpha threshold

Part of the Autonomous Validation Engine (AVE) - Option A+ Integration
"""

import sys
import json
import logging
import os

try:
    import numpy as np
    import pandas as pd
    from scipy import stats
except ImportError:
    print("[FATAL] Missing dependencies. Install: pip install pandas scipy numpy")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format='[AVE-Analyzer] %(message)s')
logger = logging.getLogger(__name__)


def analyze_results(data_path: str, alpha: float = 0.05) -> dict:
    """
    Analyze experimental results using appropriate statistical tests.
    
    Args:
        data_path: Path to CSV with 'group' and 'metric' columns
        alpha: Significance threshold (default: 0.05)
    
    Returns:
        Dictionary with test results including:
        - test_name: Which test was used
        - p_value: Statistical significance
        - h0_rejected: Whether null hypothesis was rejected
        - effect_size: Difference between treatment and control means
        - alpha: The threshold used
    """
    # Load data
    data = pd.read_csv(data_path)
    
    # Validate required columns
    if 'group' not in data.columns or 'metric' not in data.columns:
        raise ValueError("Data must contain 'group' and 'metric' columns.")
    
    # Extract control and treatment groups
    control = data[data.group == 'control'].metric
    treatment = data[data.group == 'treatment'].metric
    
    # Check for sufficient sample size
    if len(control) < 3 or len(treatment) < 3:
        logger.warning("Sample size < 3 per group. Results may be unreliable.")
    
    # Test for normality using Shapiro-Wilk test
    normal = False
    if len(control) > 3 and len(treatment) > 3 and control.var() > 0 and treatment.var() > 0:
        _, p_control = stats.shapiro(control)
        _, p_treatment = stats.shapiro(treatment)
        normal = (p_control > alpha and p_treatment > alpha)
        
        if normal:
            logger.info(f"Data is normally distributed (Shapiro-Wilk p-values: {p_control:.4f}, {p_treatment:.4f})")
        else:
            logger.info(f"Data is NOT normally distributed. Using non-parametric test.")
    
    # Choose appropriate test
    if normal:
        test_name = "Independent Samples t-test"
        test_result = stats.ttest_ind(treatment, control)
        p_value = test_result.pvalue
    else:
        test_name = "Mann-Whitney U test (Non-parametric)"
        test_result = stats.mannwhitneyu(treatment, control, alternative='two-sided')
        p_value = test_result.pvalue
    
    # Calculate effect size (Cohen's d for t-test, difference in means for U-test)
    effect_size = float(treatment.mean() - control.mean())
    
    # Calculate Cohen's d if using t-test
    if normal and len(control) > 1 and len(treatment) > 1:
        pooled_std = np.sqrt(((len(control) - 1) * control.std() ** 2 + 
                              (len(treatment) - 1) * treatment.std() ** 2) / 
                             (len(control) + len(treatment) - 2))
        if pooled_std > 0:
            cohens_d = effect_size / pooled_std
        else:
            cohens_d = 0.0
    else:
        cohens_d = None
    
    # Construct report
    report = {
        "test_name": test_name,
        "p_value": float(p_value),
        "alpha": alpha,
        "h0_rejected": bool(p_value < alpha),
        "effect_size": effect_size,
        "control_mean": float(control.mean()),
        "treatment_mean": float(treatment.mean()),
        "control_n": len(control),
        "treatment_n": len(treatment),
    }
    
    if cohens_d is not None:
        report["cohens_d"] = float(cohens_d)
    
    return report


def generate_demo_data(output_path: str = "results/raw_data.csv"):
    """
    Generate demo experimental data for testing.
    
    Creates synthetic data with:
    - 50 control samples (mean=10, std=2)
    - 50 treatment samples (mean=11.2, std=2)
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    np.random.seed(42)  # For reproducibility
    data = pd.DataFrame({
        'group': ['control'] * 50 + ['treatment'] * 50,
        'metric': list(np.random.normal(10, 2, 50)) + 
                 list(np.random.normal(11.2, 2, 50)),
    })
    
    data.to_csv(output_path, index=False)
    logger.info(f"Generated demo data at {output_path}")


if __name__ == "__main__":
    # Ensure results directory exists
    os.makedirs("results", exist_ok=True)
    
    # If no arguments, generate demo data for pipeline testing
    if len(sys.argv) < 2:
        logger.info("No data file provided. Generating demo data...")
        generate_demo_data()
        sys.exit(0)
    
    # Analyze provided data
    data_file = sys.argv[1]
    alpha_threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
    
    logger.info(f"Analyzing {data_file} with alpha={alpha_threshold}")
    
    try:
        report = analyze_results(data_file, alpha=alpha_threshold)
        
        # Write report to JSON
        report_path = "results/statistical_report.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        
        # Log summary
        logger.info(f"Analysis complete:")
        logger.info(f"  Test: {report['test_name']}")
        logger.info(f"  p-value: {report['p_value']:.4f}")
        logger.info(f"  H0 rejected: {report['h0_rejected']}")
        logger.info(f"  Effect size: {report['effect_size']:.4f}")
        logger.info(f"  Report saved to {report_path}")
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        sys.exit(1)

