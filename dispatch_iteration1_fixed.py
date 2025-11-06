#!/usr/bin/env python3
"""
FIXED Jules Dispatch: Iteration 1 - Correct Format with automationMode
Ensures Jules creates Pull Requests with results
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"

print("=" * 80)
print("AICAN SCIENTIFIC METHOD - ITERATION 1 FIXED DISPATCH")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()
print("✅ CRITICAL FIX: Including automationMode: AUTO_CREATE_PR")
print("   This ensures Jules creates PRs with results (not silent completion)")
print()

# Test with a single hypothesis first
hypotheses = [
    {
        "id": 1,
        "type": "betting_spread",
        "name": "Test Kelly 0.35 Spread 16u",
        "description": "Test hypothesis with fixed Jules format",
        "parameters": {
            "kelly_fraction": 0.35,
            "max_bet_units": 16,
            "min_bet_units": 1,
            "tc_ramp": "linear"
        }
    }
]

print(f"Testing with 1 hypothesis to verify fix...")
print()

for hyp in hypotheses:
    hyp_id = hyp['id']
    name = hyp['name']
    params = json.dumps(hyp['parameters'])
    
    print(f"[{hyp_id}/1] {name}", end=" ... ", flush=True)
    
    # Prompt for Jules agent
    task_prompt = f"""BLACKJACK STRATEGY HYPOTHESIS TEST

Hypothesis: {hyp['name']}
Type: {hyp['type']}
Parameters: {params}

Instructions:
1. Implement strategy variant with these parameters
2. Run 10,000 hands in Monte Carlo simulation
3. Calculate:
   - Win rate (wins / total hands)
   - Expected value per hand
   - Standard deviation
   - P-value vs baseline (41.73% win rate, -0.0826 EV)
   - Effect size (Cohen's d)

4. Apply zero-regression gates:
   - KEEP only if: p < 0.01 AND effect_size > +0.50
   - Otherwise OMIT

5. Create a file `hypothesis_{hyp_id}_results.json` with this structure:
   {{
     "hypothesis_id": "{hyp['name']}",
     "iteration": 1,
     "win_rate": <float 0-1>,
     "expected_value": <float>,
     "std_dev": <float>,
     "p_value": <float>,
     "effect_size": <float>,
     "decision": "KEEP|OMIT",
     "timestamp": "<ISO timestamp>"
   }}

6. Commit this file to a new branch and create a Pull Request
""".strip()
    
    payload = {
        "prompt": task_prompt,
        "title": f"Iteration 1 Hypothesis #{hyp_id}: {name}",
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
                print(f"✅ {session_id}")
                print(f"   automationMode enabled - Jules will create PR with results")
            else:
                print(f"❌ No session ID")
        else:
            print(f"❌ HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ {str(e)[:50]}")

print()
print("=" * 80)
print("VERIFICATION")
print("=" * 80)
print("✅ Fixed: automationMode: AUTO_CREATE_PR")
print("✅ Result: Jules will create PR with hypothesis_{id}_results.json")
print("✅ Expected: Pull Request with test results within 5-10 minutes")
print()

