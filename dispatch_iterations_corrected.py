#!/usr/bin/env python3
"""
CORRECTED Jules Dispatch: Iterations 2-5 with automationMode
Fixes the critical issue: Jules needs automationMode: AUTO_CREATE_PR to capture results
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"

print("=" * 80)
print("AICAN SCIENTIFIC METHOD - CORRECTED ITERATIONS 2-5 DISPATCH")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()
print("✅ CRITICAL FIX: automationMode: AUTO_CREATE_PR")
print("   Jules will now create Pull Requests with hypothesis results")
print()

# Load iteration 2 hypotheses
with open('iteration2_hypotheses.json', 'r') as f:
    iteration2_data = json.load(f)

iterations = {
    2: iteration2_data['hypotheses']
}

# For iterations 3-5, use existing manifests or regenerate
for iter_num in [3, 4, 5]:
    manifest_file = f'iteration{iter_num}_dispatch_manifest.json'
    try:
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
            # Extract original hypotheses from session info
            sessions = manifest.get('sessions', [])
            if sessions:
                iterations[iter_num] = sessions
    except:
        pass

print(f"Iterations to dispatch: {list(iterations.keys())}")
print()

for iter_num in sorted(iterations.keys()):
    hypotheses = iterations[iter_num]
    
    # Handle both dict (from manifest) and list types
    if hypotheses and isinstance(hypotheses[0], dict):
        hyp_list = hypotheses
    else:
        hyp_list = hypotheses[:10]  # Limit to 10 for quick test
    
    print(f"\nDispatching Iteration {iter_num} ({len(hyp_list)} hypotheses)...")
    print("-" * 80)
    
    session_ids = []
    failed = 0
    
    for i, hyp in enumerate(hyp_list, 1):
        # Handle both manifest entries and full hypothesis dicts
        if 'hypothesis_name' in hyp:
            hyp_id = i
            name = hyp.get('hypothesis_name', f'Hyp{i}')
            params = '{}'
        else:
            hyp_id = hyp.get('id', i)
            name = hyp.get('name', f'Hypothesis {i}')
            params = json.dumps(hyp.get('parameters', {}))
        
        print(f"  [{i:02d}/{len(hyp_list)}] {str(name)[:50]:50s}", end=" ", flush=True)
        
        task_prompt = f"""BLACKJACK STRATEGY HYPOTHESIS TEST

Hypothesis: {name}
Iteration: {iter_num}
Parameters: {params}

Instructions:
1. Implement this blackjack strategy variant
2. Run 10,000 hands in Monte Carlo simulation
3. Measure: win_rate, expected_value, std_dev, p_value (vs baseline 41.73% WR, -0.0826 EV), effect_size
4. Apply gates: KEEP if p < 0.01 AND effect_size > +0.50, else OMIT
5. Create file: hypothesis_iter{iter_num}_{hyp_id}_results.json with results
6. Commit and create Pull Request
""".strip()
        
        payload = {
            "prompt": task_prompt,
            "title": f"Iter{iter_num} Hypothesis #{hyp_id}: {name}",
            "sourceContext": {
                "source": SOURCE_REPO,
                "githubRepoContext": {
                    "startingBranch": "main"
                }
            },
            "automationMode": "AUTO_CREATE_PR"  # ✅ CRITICAL FIX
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
                    session_ids.append(session_id)
                    print(f"✅ {session_id}")
                else:
                    print(f"❌ No session ID")
                    failed += 1
            else:
                print(f"❌ HTTP {response.status_code}")
                failed += 1
        except Exception as e:
            print(f"❌ {str(e)[:30]}")
            failed += 1
        
        # Rate limit
        time.sleep(0.5)
    
    print()
    print(f"✅ Iteration {iter_num}: {len(session_ids)}/{len(hyp_list)} sessions created")
    print(f"  Jules will create PRs with results in 5-10 minutes")
    print()

print("=" * 80)
print("CORRECTED DISPATCH COMPLETE")
print("=" * 80)
print()
print("Next steps:")
print("  1. Monitor GitHub for Pull Requests (hypothesis_*_results.json)")
print("  2. Each PR contains one test result")
print("  3. Gates automatically applied (p < 0.01 AND effect_size > +0.50)")
print("  4. Merge PRs with KEEP decision to main branch")
print("  5. Repeat for Iterations 3-5")
print()

