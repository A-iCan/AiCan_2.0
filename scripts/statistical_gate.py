#!/usr/bin/env python3
"""
Statistical Gate: Welch's t-test for experiment validation
SOP v24.1: Zero-Regression Enforcement
"""
import sys, json, os
try:
  import numpy as np
  from scipy import stats
except Exception:
  print("[ERROR] pip install numpy scipy"); exit(2)

A = sys.argv[1] if len(sys.argv)>1 else "baseline.json"
B = sys.argv[2] if len(sys.argv)>2 else "experiment.json"

def load(p):
  if not os.path.exists(p): return []
  with open(p) as f: 
    data = json.load(f)
    if isinstance(data, list): return data
    if isinstance(data, dict) and "tests" in data: return data["tests"]
    return []

ba, ex = load(A), load(B)

# Extract metrics (execution_time_ms or duration)
ba = [r.get("execution_time_ms", r.get("duration", 0)) for r in ba if isinstance(r, dict)]
ex = [r.get("execution_time_ms", r.get("duration", 0)) for r in ex if isinstance(r, dict)]

# Require minimum sample size
if len(ba)<5 or len(ex)<5:
  print(json.dumps({"decision":"FAIL_INSUFFICIENT_DATA","n_baseline":len(ba),"n_experiment":len(ex)}))
  sys.exit(0)

# Welch's t-test (unequal variances)
t,p = stats.ttest_ind(ba, ex, equal_var=False)
mean_ba = np.mean(ba)
mean_ex = np.mean(ex)
improvement = (mean_ba - mean_ex) / max(mean_ba, 1e-9)

# Decision logic
if p < 0.01:
  if improvement >= 0.05:
    decision = "PASS"  # Significant improvement
  elif improvement < -0.05:
    decision = "FAIL_REGRESSION"  # Significant regression
  else:
    decision = "INCONCLUSIVE"  # No meaningful change
else:
  decision = "INCONCLUSIVE"  # Not statistically significant

print(json.dumps({
  "decision": decision,
  "p_value": p,
  "improvement_pct": improvement * 100,
  "baseline_mean_ms": mean_ba,
  "experiment_mean_ms": mean_ex,
  "n_baseline": len(ba),
  "n_experiment": len(ex)
}))
