#!/usr/bin/env python3
"""
Compute delta between baseline and post-sprint harness results.
Used to extract case study metrics from JSON artifacts.
"""

import json
from pathlib import Path

def compute_delta():
    """Calculate differences between baseline and post-sprint metrics."""
    
    baseline_file = Path(__file__).parent / "mergeproof_case_baseline.json"
    post_file = Path(__file__).parent / "mergeproof_case_post_sprint.json"
    
    with open(baseline_file) as f:
        baseline = json.load(f)
    
    with open(post_file) as f:
        post = json.load(f)
    
    print("=" * 60)
    print("MergeProof Case Study Delta")
    print("=" * 60)
    print()
    
    print("Baseline Metrics:")
    for key, value in baseline["metrics"].items():
        print(f"  {key}: {value}")
    print()
    
    print("Post-Sprint Metrics:")
    for key, value in post["metrics"].items():
        print(f"  {key}: {value}")
    print()
    
    print("Delta (Post - Baseline):")
    for key in baseline["metrics"].keys():
        baseline_val = baseline["metrics"][key]
        post_val = post["metrics"][key]
        delta = post_val - baseline_val if isinstance(post_val, (int, float)) else "N/A"
        print(f"  {key}: {delta}")
    print()
    
    print("Status: Ready for integration into case study documentation")

if __name__ == "__main__":
    compute_delta()
