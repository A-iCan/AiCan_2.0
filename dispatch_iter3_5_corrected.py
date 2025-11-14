#!/usr/bin/env python3
"""
CORRECTED Jules Dispatch: Iterations 3-5 with automationMode: AUTO_CREATE_PR
Full deployment with all hypotheses and proper error handling
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"

print("=" * 80)
print("AICAN SCIENTIFIC METHOD - ITERATIONS 3-5 CORRECTED DISPATCH")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()
print("✅ CRITICAL FIX: automationMode: AUTO_CREATE_PR")
print("   Jules will create Pull Requests with hypothesis results")
print()

def generate_iteration_hypotheses(iteration_num, base_id=1):
    """Generate hypotheses for an iteration"""
    hyps = []
    
    # Refined betting spreads (Kelly fractions 0.35-0.65, units 16-32)
    for kelly in [0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65]:
        for max_units in [16, 20, 24, 28, 32]:
            hyps.append({
                "id": len(hyps) + base_id,
                "type": "betting_spread",
                "name": f"Iter{iteration_num} Kelly {kelly} Spread {max_units}u",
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
            "type": "pair_split",
            "name": f"Iter{iteration_num} Split {pair}",
            "parameters": {
                "pair": pair,
                "tc_threshold": 0.5 + (len(hyps) % 5) * 0.3,
            }
        })
    
    # Soft hand strategies
    for total in [14, 15, 16, 17, 18, 19]:
        hyps.append({
            "id": len(hyps) + base_id,
            "type": "soft_hand",
            "name": f"Iter{iteration_num} Soft {total}",
            "parameters": {
                "total": total,
                "hit_threshold": 0.3 + (len(hyps) % 5) * 0.2,
            }
        })
    
    return hyps[:47]

# Generate all hypotheses
print("Generating hypotheses for Iterations 3-5...")
print()

all_hypotheses = {}
base_id = 1
for iter_num in [3, 4, 5]:
    hyps = generate_iteration_hypotheses(iter_num, base_id)
    all_hypotheses[iter_num] = hyps
    base_id += 50
    print(f"  ✅ Iteration {iter_num}: {len(hyps)} hypotheses")

print()

# Dispatch all iterations
total_created = 0
total_failed = 0
manifests = {}

for iter_num in [3, 4, 5]:
    hypotheses = all_hypotheses[iter_num]
    print(f"\n{'='*80}")
    print(f"Dispatching Iteration {iter_num} ({len(hypotheses)} hypotheses)")
    print(f"{'='*80}")
    
    session_ids = []
    failed = 0
    
    for i, hyp in enumerate(hypotheses, 1):
        hyp_id = hyp['id']
        name = hyp['name']
        params = json.dumps(hyp['parameters'])
        
        if i % 5 == 1:
            print(f"  [{i:02d}-{min(i+4, len(hypotheses)):02d}]", end=" ")
        
        task_prompt = f"""BLACKJACK STRATEGY HYPOTHESIS TEST - Iteration {iter_num}

Hypothesis: {name}
ID: {hyp_id}
Type: {hyp['type']}
Parameters: {params}

INSTRUCTIONS:
1. Implement this blackjack strategy variant using the parameters above
2. Run 10,000 hands in Monte Carlo simulation (lib/blackjack.ts sim.ts)
3. Calculate metrics:
   - Win rate (player wins / total hands) 
   - Expected value per hand
   - Standard deviation
   - P-value vs baseline (baseline: 41.73% win rate, -0.0826 EV/hand)
   - Cohen's d effect size

4. Apply zero-regression gates:
   KEEP if: p-value < 0.01 AND effect_size > +0.50
   OMIT if: does not meet both criteria

5. Create result file: hypothesis_iter{iter_num}_{hyp_id}_results.json
   {{
     "hypothesis_id": "{hyp_id}",
     "iteration": {iter_num},
     "name": "{name}",
     "win_rate": <float>,
     "expected_value": <float>,
     "std_dev": <float>,
     "p_value": <float>,
     "effect_size": <float>,
     "decision": "KEEP|OMIT",
     "timestamp": "<ISO 8601>"
   }}

6. Commit file to new branch
7. Create Pull Request with this result
""".strip()
        
        payload = {
            "prompt": task_prompt,
            "title": f"Iteration {iter_num} Hypothesis #{hyp_id}: {name}",
            "sourceContext": {
                "source": SOURCE_REPO,
                "githubRepoContext": {
                    "startingBranch": "main"
                }
            },
            "automationMode": "AUTO_CREATE_PR"  # ✅ CRITICAL: Enable PR creation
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
                    session_ids.append({
                        "task_number": i,
                        "hypothesis_id": hyp_id,
                        "hypothesis_name": name,
                        "session_id": session_id
                    })
                    if i % 5 == 0:
                        print("✅")
                    elif i == len(hypotheses):
                        print("✅")
                else:
                    failed += 1
                    if i % 5 == 0:
                        print("❌")
            else:
                failed += 1
                if i % 5 == 0:
                    print(f"❌ HTTP {response.status_code}")
        except Exception as e:
            failed += 1
            if i % 5 == 0:
                print(f"❌ Error")
        
        # Rate limiting
        time.sleep(0.3)
    
    manifests[iter_num] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "iteration": iter_num,
        "total_hypotheses": len(hypotheses),
        "sessions_created": len(session_ids),
        "sessions_failed": failed,
        "sessions": session_ids
    }
    
    total_created += len(session_ids)
    total_failed += failed
    
    print()
    print(f"  Result: {len(session_ids)}/{len(hypotheses)} sessions created ✅")
    print(f"  Failed: {failed} (rate limit or error)")
    print()

# Save manifests
print("=" * 80)
print("SAVING MANIFESTS")
print("=" * 80)

for iter_num, manifest in manifests.items():
    filename = f'iteration{iter_num}_dispatch_manifest_corrected.json'
    with open(filename, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"✅ {filename}")
    print(f"   {manifest['sessions_created']} sessions created")

print()
print("=" * 80)
print("DISPATCH COMPLETE - CORRECTED FORMAT")
print("=" * 80)
print()
print(f"Total Iterations 3-5 Sessions: {total_created}")
print(f"Total Failed: {total_failed}")
print(f"Success Rate: {total_created/(total_created+total_failed)*100:.1f}%")
print()
print("Expected Timeline:")
print(f"  • Jules execution: 5-10 minutes per session")
print(f"  • PR creation: 5-10 minutes after completion")
print(f"  • Total for {total_created} sessions: ~1-2 hours")
print()
print("Monitor for Pull Requests with pattern: hypothesis_iter*_*_results.json")
print()

