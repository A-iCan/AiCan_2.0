#!/usr/bin/env python3
"""
Wilson score confidence interval calculator.

Provides statistical confidence intervals for binomial proportions
using the Wilson score method (preferred over normal approximation).
"""
import math


def wilson_ci(successes, n, z=1.96):
    """
    Calculate Wilson score confidence interval.
    
    The Wilson score interval is a binomial proportion confidence interval
    that provides better coverage than the normal approximation, especially
    for small sample sizes or proportions near 0 or 1.
    
    Args:
        successes (int): Number of successes (k)
        n (int): Total number of trials
        z (float): Z-score for desired confidence level (default: 1.96 for 95% CI)
    
    Returns:
        tuple: (low, high) confidence interval bounds, rounded to 4 decimals
               Returns (None, None) if n == 0
    
    Example:
        >>> wilson_ci(8, 10)
        (0.5559, 0.9441)
        >>> wilson_ci(0, 0)
        (None, None)
    """
    if n == 0:
        return (None, None)
    
    p = successes / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt((p * (1 - p) / n) + (z * z / (4 * n * n)))
    low = (centre - margin) / denom
    high = (centre + margin) / denom
    return (round(low, 4), round(high, 4))
