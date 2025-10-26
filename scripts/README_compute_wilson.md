# compute_wilson.py

## Purpose

Provides Wilson score confidence interval calculation for binomial proportions.

## Usage

```python
from compute_wilson import wilson_ci

# Calculate 95% CI for 8 successes out of 10 trials
low, high = wilson_ci(8, 10)
# Returns approximately: (0.49, 0.94)

# Handle edge case: no data
low, high = wilson_ci(0, 0)
# Returns: (None, None)
```

## Parameters

- `successes` (int): Number of successful outcomes
- `n` (int): Total number of trials
- `z` (float): Z-score for confidence level (default: 1.96 for 95% CI)

## Returns

Tuple of `(low, high)` representing the confidence interval bounds, or `(None, None)` if n=0.

## Integration

This module is used by `auto_merge_dry_run.py` to calculate confidence intervals for the Service Validation Coverage (SVC) metric.
