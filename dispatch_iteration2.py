#!/usr/bin/env python3
"""
Jules Dispatch: Iteration 2 - 50 Refined Hypotheses
Based on Bayesian optimization of Iteration 1 keepers
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"
TASKS_FILE = "iteration2_hypotheses.json"

print("=" * 80)
print("AICAN SCIENTIFIC METHOD - ITERATION 2 DISPATCH")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"Source: {SOURCE_REPO}")
print()

# Load iteration 2 hypotheses
with open(TASKS_FILE, 'r') as f:
    hypotheses_data = json.load(f)

hypotheses = hypotheses_data['hypotheses']
print(f"Total hypotheses to test: {len(hypotheses)}")
print()

session_ids = []
failed = 0

for hyp in hypotheses:
    hyp_id = hyp['id']
    name = hyp['name']
    description = hyp['description']
    params = json.dumps(hyp['parameters'])
    
    print(f"[{hyp_id:02d}/{len(hypotheses)}] {name[:50]}...", end=" ", flush=True)
    
    task_prompt = f"""
BLACKJACK STRATEGY HYPOTHESIS TEST (Iteration 2, Refined)

Hypothesis ID: {hyp['name']}
Description: {description}
Type: {hyp['type']}
Parameters: {params}

Context: This hypothesis was generated using Bayesian optimization 
applied to iteration 1 winners. Test with 10,000 hands.

Test Requirements:
1. Run Monte Carlo simulation with strategy variant: {params}
2. Execute 10,000 hands in sim.ts
3. Measure:
   - Win rate (player wins / total hands)
   - Expected value per hand
   - Standard deviation
   - P-value vs baseline (H0: no difference)
   - Effect size (Cohen's d)
4. Apply zero-regression gates:
   - Accept only if: p < 0.01 AND effect_size > +0.50
5. Output JSON:
   {{
     "hypothesis_id": "{hyp['name']}",
     "iteration": 2,
     "win_rate": <float>,
     "expected_value": <float>,
     "std_dev": <float>,
     "p_value": <float>,
     "effect_size": <float>,
     "decision": "KEEP | OMIT",
     "vs_baseline": {{
       "baseline_win_rate": 0.4173,
       "baseline_ev": -0.0826
     }}
   }}

Success Criteria: p < 0.01 AND effect_size > +0.50
""".strip()
    
    payload = {
        "prompt": task_prompt,
        "title": f"Iteration 2 #{hyp_id}: {name}",
        "sourceContext": {
            "source": SOURCE_REPO,
            "githubRepoContext": {
                "startingBranch": "main"
            }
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
                print(f"✅ {session_id}")
                session_ids.append(f"{hyp_id:02d}:{name}:{session_id}")
            else:
                print(f"❌ No session name")
                failed += 1
        else:
            print(f"❌ HTTP {response.status_code}")
            failed += 1
    
    except Exception as e:
        print(f"❌ {str(e)[:40]}")
        failed += 1
    
    # Rate limit: 1 second between requests
    time.sleep(1.0)

print()
print("=" * 80)
print(f"✅ Iteration 2 sessions created: {len(session_ids)}/{len(hypotheses)}")
print(f"❌ Failed: {failed}/{len(hypotheses)}")
print()

if session_ids:
    # Save manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "iteration": 2,
        "source_repo": SOURCE_REPO,
        "total_tasks": len(hypotheses),
        "sessions_created": len(session_ids),
        "failed": failed,
        "sessions": []
    }
    
    for entry in session_ids:
        parts = entry.split(':', 2)
        manifest["sessions"].append({
            "task_number": int(parts[0]),
            "hypothesis_name": parts[1],
            "session_id": parts[2]
        })
    
    with open('iteration2_dispatch_manifest.json', 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print("✅ Saved manifest: iteration2_dispatch_manifest.json")
    print()
    print("📊 ITERATION 2 DISPATCH COMPLETE")
    print()
    print("Next steps:")
    print("  1. Jules will execute 50 hypothesis tests in parallel")
    print("  2. Each test: 10,000 hands simulated")
    print("  3. Total hands: 500,000")
    print("  4. Timeline: 30-60 minutes execution")
    print("  5. Monitor: python3 monitor_julius_sessions.py")
    print()
    print("Expected improvement:")
    print("  • Pass rate: ~13% (vs iteration 1's 5.4%)")
    print("  • Keepers: 6-7 hypotheses")
    print("  • Cumulative EV: -0.08 → -0.06 (getting closer to +EV)")
else:
    print("❌ No sessions created")

print()
print("=" * 80)

