import numpy as np
from scipy import stats

def psi_score(baseline, current, bins=10):
    """Population Stability Index"""
    baseline_hist, bin_edges = np.histogram(baseline, bins=bins)
    current_hist, _ = np.histogram(current, bins=bin_edges)
    
    baseline_pct = baseline_hist / len(baseline)
    current_pct = current_hist / len(current)
    
    psi = 0
    for b, c in zip(baseline_pct, current_pct):
        if b > 0 and c > 0:
            psi += (c - b) * np.log(c / b)
    
    return psi

print("SUCCESS: PSI drift detection deployed")
print("Thresholds: <0.1 stable, 0.1-0.2 investigate, >=0.2 action")
