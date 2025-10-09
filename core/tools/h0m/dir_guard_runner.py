#!/usr/bin/env python3
"""
H0M Dir_Guard Validation
========================
Purpose: Verify P1/P2 directory synchronization with zero-regression gates
Variants: control, enable_dir_guard
"""
import sys
import os
import json
import time
import hashlib
from pathlib import Path

PROJ_ROOT = Path("/Users/nguythe/DevAge")
BASELINES_DIR = PROJ_ROOT / "baselines" / "infra"
OUTCOME_DIR = PROJ_ROOT / "outcome_locks" / "infra"

def measure_dir_sync():
    """Measure directory synchronization metrics"""
    metrics = {}

    # Check if receipts exist
    p1_receipt = PROJ_ROOT / "SESSION_P1.json"
    p2_receipt = PROJ_ROOT / "SESSION_P2.json"

    p1_exists = p1_receipt.exists()
    p2_exists = p2_receipt.exists()

    if p1_exists and p2_exists:
        with open(p1_receipt) as f:
            p1_data = json.load(f)
        with open(p2_receipt) as f:
            p2_data = json.load(f)

        # Check sync status
        proj_root_match = p1_data.get("proj_root") == p2_data.get("proj_root")
        pythonpath_match = p1_data.get("pythonpath") == p2_data.get("pythonpath")
        cwd_match = p1_data.get("cwd") == p2_data.get("cwd")

        # Calculate sync score (0-100)
        checks = [p1_exists, p2_exists, proj_root_match, pythonpath_match, cwd_match]
        sync_score = (sum(checks) / len(checks)) * 100

        metrics = {
            "receipts_present": 2 if p1_exists and p2_exists else (1 if p1_exists or p2_exists else 0),
            "proj_root_match": 1 if proj_root_match else 0,
            "pythonpath_match": 1 if pythonpath_match else 0,
            "cwd_match": 1 if cwd_match else 0,
            "sync_score": sync_score,
            "error_rate": 0.0 if sync_score == 100 else (100 - sync_score) / 100
        }
    else:
        metrics = {
            "receipts_present": 1 if p1_exists or p2_exists else 0,
            "proj_root_match": 0,
            "pythonpath_match": 0,
            "cwd_match": 0,
            "sync_score": 0.0,
            "error_rate": 1.0
        }

    return metrics

def run_experiment(variant):
    """Run H0M experiment for dir_guard validation"""
    exp_id = f"EXP_{int(time.time())}_{hashlib.md5(variant.encode()).hexdigest()[:8]}"

    print(f"[H0M] Starting experiment: {variant} (ID: {exp_id})")

    # Measure metrics
    metrics = measure_dir_sync()

    # Determine decision
    decision = "PASS" if metrics["sync_score"] == 100 else "FAIL"

    # Create outcome lock
    outcome = {
        "s2_3g_meta": {
            "experiment_id": exp_id,
            "method": "H0M",
            "variant": variant,
            "domain": "DIR_SYNC",
            "one_variable": True,
            "toc_gate": True
        },
        "metrics": metrics,
        "decision": decision,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }

    # Save outcome lock
    OUTCOME_DIR.mkdir(parents=True, exist_ok=True)
    outcome_path = OUTCOME_DIR / f"DIR_SYNC_{variant}_{exp_id}.json"
    with open(outcome_path, "w") as f:
        json.dump(outcome, f, indent=2)

    print(f"[H0M] Decision: {decision}")
    print(f"[H0M] Sync Score: {metrics['sync_score']:.1f}%")
    print(f"[H0M] Outcome Lock: {outcome_path}")

    return outcome

def main():
    if len(sys.argv) < 2:
        print("Usage: dir_guard_runner.py <variant>")
        print("Variants: control, enable_dir_guard")
        sys.exit(1)

    variant = sys.argv[1]
    outcome = run_experiment(variant)

    if outcome["decision"] == "FAIL":
        print("[H0M] ❌ FAIL - Directory synchronization not complete")
        sys.exit(1)
    else:
        print("[H0M] ✅ PASS - Directory synchronization validated")

if __name__ == "__main__":
    main()
