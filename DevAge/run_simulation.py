import argparse
import json
import random
import time
from typing import Dict, List

# --- Simulation Constants ---

# Phase 3 suites are defined as workflows from the WorkflowTemplateLibrary
PHASE_3_SUITES = [
    "system_health_check",
    "data_backup",
    "log_rotation",
    "security_scan",
    "user_provisioning",
    "data_ingestion_pipeline",
    "model_retraining_workflow",
    "incident_response_drill",
]

# Baseline performance metrics (simulated)
BASELINE_LATENCY_MS = {
    "system_health_check": 120,
    "data_backup": 1500,
    "log_rotation": 80,
    "security_scan": 300,
    "user_provisioning": 250,
    "data_ingestion_pipeline": 800,
    "model_retraining_workflow": 2500,
    "incident_response_drill": 180,
}

VERIFICATION_SUCCESS_RATE = 0.985
UNAUTHORIZED_ATTEMPTS_BASELINE = 0
LOCK_HITS_BASELINE = 0

# --- Simulation Logic ---

def simulate_workflow_run(suite_name: str, num_decks: int) -> Dict:
    """Simulates a single run of a Phase 3 workflow suite."""
    start_time = time.time()

    # Simulate latency with some variance
    latency_ms = BASELINE_LATENCY_MS[suite_name] * (1 + (random.random() - 0.5) * 0.2)

    # Simulate impact of deck count (more decks = slightly higher latency)
    latency_ms *= 1 + (num_decks - 1) * 0.05

    # Simulate verification success
    verification_passed = random.random() < VERIFICATION_SUCCESS_RATE

    # Simulate rare anomalies
    unauthorized_attempts = 1 if random.random() < 0.001 else 0
    lock_hits = 1 if random.random() < 0.01 else 0

    end_time = time.time()
    duration_s = end_time - start_time

    return {
        "suite": suite_name,
        "timestamp": int(start_time),
        "duration_seconds": round(duration_s, 4),
        "metrics": {
            "latency_p95_ms": round(latency_ms, 2),
            "verification_success": verification_passed,
            "unauthorized_dispatch_attempts": unauthorized_attempts,
            "coordination_lock_hits": lock_hits,
        },
        "parameters": {
            "deck_count": num_decks,
        },
    }

def run_phase3_simulation(num_decks: int) -> List[Dict]:
    """Runs the full Phase 3 simulation for all suites."""
    print(f"Running Phase 3 simulation with {num_decks}-deck shoe...")
    results = [simulate_workflow_run(suite, num_decks) for suite in PHASE_3_SUITES]
    print("Simulation complete.")
    return results

# --- Main Execution ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run Phase 3 simulation with a specified number of decks."
    )
    parser.add_argument(
        "--decks",
        type=int,
        default=1,
        help="Number of decks in the shoe (e.g., 1, 2, 6).",
    )
    parser.add_argument(
        "--output-file",
        type=str,
        required=True,
        help="Path to the output JSON file.",
    )
    args = parser.parse_args()

    # Run the simulation
    simulation_results = run_phase3_simulation(args.decks)

    # Prepare the final output structure
    output_data = {
        "variant": f"Phase 3 Variant {args.decks}-Deck",
        "timestamp": int(time.time()),
        "parameters": {
            "deck_count": args.decks,
        },
        "results": simulation_results,
    }

    # Write to the output file
    try:
        with open(args.output_file, "w") as f:
            json.dump(output_data, f, indent=2)
        print(f"Results successfully written to {args.output_file}")
    except IOError as e:
        print(f"Error writing to file {args.output_file}: {e}")
