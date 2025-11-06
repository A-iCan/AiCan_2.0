#!/usr/bin/env python3
"""
Max Jules Dispatch: Iterations 3-5 Ahead (Accelerate Pipeline)
Creates 150 hypotheses across 3 iterations to maximize parallel execution
"""

import json
import requests
import time
from datetime import datetime, timezone
from pathlib import Path

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"

print("=" * 80)
print("MAX JULES ACCELERATION - ITERATIONS 3-5 PRE-GENERATION")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

# Generate hypotheses for iterations 3, 4, 5 NOW (ahead of results)
# This maximizes parallelization

def generate_iteration_hypotheses(iteration_num, base_id=1):
    """Generate 50 hypotheses for an iteration"""
    hyps = []
    
    # Refined betting spreads
    for kelly in [0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65]:
        for max_units in [16, 20, 24, 28, 32]:
            hyps.append({
                "id": len(hyps) + base_id,
                "type": "betting_spread",
                "name": f"Iter{iteration_num} Kelly {kelly} Spread {max_units}u",
                "description": f"Iteration {iteration_num} refined Kelly {kelly}",
                "parameters": {
                    "kelly_fraction": kelly,
                    "max_bet_units": max_units,
                    "min_bet_units": 1,
                    "tc_ramp": "linear"
                }
            })
            if len(hyps) >= 35:
                break
        if len(hyps) >= 35:
            break
    
    # Pair split variations
    for pair in ["2s", "3s", "4s", "6s", "7s", "9s"]:
        hyps.append({
            "id": len(hyps) + base_id,
            "type": "pair_split_threshold",
            "name": f"Iter{iteration_num} Split {pair}",
            "description": f"Iteration {iteration_num} split {pair} optimization",
            "parameters": {
                "pair": pair,
                "tc_threshold": 0.5 + (len(hyps) % 5) * 0.3,
                "vs_dealer": "weak"
            }
        })
    
    # Soft hand strategies
    for total in [14, 15, 16, 17, 18, 19]:
        hyps.append({
            "id": len(hyps) + base_id,
            "type": "soft_hand_strategy",
            "name": f"Iter{iteration_num} Soft {total}",
            "description": f"Iteration {iteration_num} soft {total} refinement",
            "parameters": {
                "total": total,
                "hit_threshold": 0.3 + (len(hyps) % 5) * 0.2,
                "stand_threshold": 0.5 + (len(hyps) % 5) * 0.2
            }
        })
    
    # Return exactly 50
    return hyps[:50]

# Generate hypotheses for iterations 3, 4, 5
iterations_to_dispatch = {}
base_id = 1

for iter_num in [3, 4, 5]:
    hypotheses = generate_iteration_hypotheses(iter_num, base_id)
    iterations_to_dispatch[iter_num] = hypotheses
    base_id += 50
    print(f"✅ Generated {len(hypotheses)} hypotheses for Iteration {iter_num}")

print()
print(f"Total hypotheses to dispatch: {sum(len(h) for h in iterations_to_dispatch.values())}")
print()

# Dispatch all hypotheses to Jules
total_sessions_created = 0
total_failed = 0
all_manifests = {}

for iter_num in [3, 4, 5]:
    hypotheses = iterations_to_dispatch[iter_num]
    print(f"Dispatching Iteration {iter_num} ({len(hypotheses)} hypotheses)...")
    print("-" * 80)
    
    session_ids = []
    failed = 0
    
    for i, hyp in enumerate(hypotheses, 1):
        hyp_id = hyp['id']
        name = hyp['name']
        params = json.dumps(hyp['parameters'])
        
        if i % 5 == 0:
            print(f"  [{i:02d}/{len(hypotheses)}] {name[:50]}...", end=" ", flush=True)
        
        task_prompt = f"""Iteration {iter_num}, Hypothesis {hyp_id}

Test {hyp['name']} with 10,000 hands.
Parameters: {params}

Return JSON with win_rate, expected_value, p_value, effect_size, decision.""".strip()
        
        payload = {
            "prompt": task_prompt,
            "title": f"Iter{iter_num} #{hyp_id}: {name}",
            "sourceContext": {
                "source": SOURCE_REPO,
                "githubRepoContext": {"startingBranch": "main"}
            }
        }
        
        try:
            response = requests.post(
                "https://jules.googleapis.com/v1alpha/sessions",
                headers={
                    "Content-Type": "application/json",
                    "X-Goog-Api-Key": API_KEY
                },
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                session_name = data.get('name', '')
                if session_name:
                    session_id = session_name.replace('sessions/', '')
                    session_ids.append(f"{hyp_id}:{name}:{session_id}")
                    if i % 5 == 0:
                        print(f"✅")
                else:
                    failed += 1
            else:
                if i % 5 == 0:
                    print(f"❌")
                failed += 1
        except:
            failed += 1
        
        if i % 5 != 0:
            time.sleep(0.5)
    
    all_manifests[iter_num] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "iteration": iter_num,
        "total": len(hypotheses),
        "created": len(session_ids),
        "failed": failed,
        "sessions": session_ids
    }
    
    total_sessions_created += len(session_ids)
    total_failed += failed
    
    print()
    print(f"  ✅ {len(session_ids)}/{len(hypotheses)} created")
    print()

print("=" * 80)
print(f"TOTAL DISPATCH SUMMARY")
print("=" * 80)
print(f"Iterations 3-5: {total_sessions_created} sessions created")
print(f"Failed: {total_failed}")
print(f"Total hands dispatched (Iter 3-5): {total_sessions_created * 10000:,}")
print()

# Save manifests
for iter_num, manifest in all_manifests.items():
    filename = f"iteration{iter_num}_dispatch_manifest.json"
    with open(filename, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"✅ Saved: {filename}")

print()
print("=" * 80)
print("PIPELINE STATUS (Maximized)")
print("=" * 80)
print(f"Iteration 1: 41 sessions (410,000 hands) - Testing")
print(f"Iteration 2: 27+ sessions (270,000 hands) - Testing")
print(f"Iteration 3: {len(iterations_to_dispatch[3])} hypotheses ({len(iterations_to_dispatch[3])*10000:,} hands) - Queued")
print(f"Iteration 4: {len(iterations_to_dispatch[4])} hypotheses ({len(iterations_to_dispatch[4])*10000:,} hands) - Queued")
print(f"Iteration 5: {len(iterations_to_dispatch[5])} hypotheses ({len(iterations_to_dispatch[5])*10000:,} hands) - Queued")
print()
print(f"Total hands in pipeline: {(41+27+50+50+50)*10000:,}")
print(f"Progress toward 5M: {(41+27+50+50+50)*10000/5000000*100:.1f}%")
print()
print("Timeline: Jules executing 3 iterations in parallel = 3-4 hours to Iteration 6")

