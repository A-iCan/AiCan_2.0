#!/usr/bin/env python3
# scripts/nnp_scoring.py
# Quick CLI to compute autonomy score for given metadata
import json
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.policies.autonomy_policy import compute_autonomy_score

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: nnp_scoring.py meta.json")
        sys.exit(1)
    meta = json.load(open(sys.argv[1]))
    paths = meta.get("changed_paths", [])
    task_meta = meta.get("task_meta", {})
    quality = meta.get("check_run_quality", 1.0)
    score = compute_autonomy_score(paths, task_meta, quality)
    print("autonomy_score:", score)
