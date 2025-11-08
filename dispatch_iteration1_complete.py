#!/usr/bin/env python3
"""
Jules Dispatch: Iteration 1 Complete Execution
Delegates the entire hypothesis validation + refinement cycle to Jules
"""

import json
import requests
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO = "sources/github/A-iCan/AiCan_2.0"
STARTING_BRANCH = "main"

print("=" * 80)
print("AICAN SCIENTIFIC METHOD - ITERATION 1 COMPLETION DISPATCH")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

# Task 1: Monitor & Collect Jules Results
task1 = """
TASK: Monitor Jules Sessions & Collect Iteration 1 Results

Context: 41 hypothesis testing sessions were dispatched. 
Each session runs 10,000 hands of Monte Carlo simulation.

What to do:
1. Query Jules API for all 41 session statuses
2. Collect results as they complete (RUNNING → COMPLETED)
3. Parse each result to extract:
   - hypothesis_id
   - win_rate
   - expected_value
   - std_dev
   - p_value
   - effect_size
   - decision (KEEP or OMIT based on gates)

4. Create results JSON with all 41 outcomes

Output format:
{
  "iteration": 1,
  "timestamp": "2025-11-06T...",
  "total_sessions": 41,
  "completed": <count>,
  "results": [
    {
      "hypothesis_id": "hyp_xxx",
      "win_rate": 0.42,
      "expected_value": -0.075,
      "std_dev": 0.48,
      "p_value": 0.005,
      "effect_size": 0.52,
      "vs_baseline": true,
      "passes_gate1": true,
      "passes_gate2": true,
      "decision": "KEEP"
    },
    ...
  ],
  "summary": {
    "total_tested": 41,
    "keepers": <count>,
    "pass_rate": <percentage>,
    "best_effect_size": <float>,
    "worst_effect_size": <float>
  }
}

Save to: iteration1_results.json
"""

# Task 2: Apply Zero-Regression Gates
task2 = """
TASK: Apply Zero-Regression Statistical Gates to Results

Input: iteration1_results.json (from previous task)

What to do:
1. Load the 41 hypothesis results
2. Apply BOTH gates to each result:
   - Gate 1: p_value < 0.01 (99% statistical significance)
   - Gate 2: effect_size > +0.50 (material improvement threshold)
3. Only KEEP hypotheses that pass BOTH gates
4. OMIT all others

Decision matrix:
IF (p < 0.01 AND effect_size > 0.50) THEN
  Status = "KEEP" (add to next iteration)
ELSE
  Status = "OMIT" (prune, don't use)
END IF

4. Rank all KEEPERS by effect_size (highest first)
5. Create validation report with:
   - Total tested: 41
   - Total keepers: <count>
   - Pass rate: <percentage>
   - Ranked keepers (by effect size)
   - Omitted hypotheses (rejected)

Output format:
{
  "iteration": 1,
  "gates": {
    "gate1": "p_value < 0.01",
    "gate2": "effect_size > 0.50"
  },
  "results": {
    "total_tested": 41,
    "total_keepers": <count>,
    "pass_rate": <percentage>
  },
  "keepers": [
    {
      "rank": 1,
      "hypothesis_id": "hyp_xxx",
      "effect_size": 0.78,
      "p_value": 0.001,
      "win_rate": 0.425,
      "expected_value": -0.075,
      "reason": "Betting spread optimization"
    },
    ...
  ],
  "omitted": [
    {
      "hypothesis_id": "hyp_yyy",
      "effect_size": 0.35,
      "reason": "Below effect_size threshold (0.35 < 0.50)"
    },
    ...
  ]
}

Save to: iteration1_validation.json
"""

# Task 3: Bayesian Optimization on Keepers
task3 = """
TASK: Bayesian Optimization - Refine Winning Directions

Input: iteration1_validation.json (from previous task)

What to do:
1. Load the KEEPER hypotheses (those that passed both gates)
2. For each keeper, extract the strategy parameters that made it win
3. Apply Bayesian optimization logic to find the parameter space that maximizes expected value

For example:
- If "Kelly 0.5 spread, Max 24 units" was a keeper, explore:
  - Kelly fractions near 0.5 (0.45, 0.50, 0.55)
  - Spread maximums near 24 (20, 24, 28)
  - Interaction effects

4. Identify which parameter combinations are most promising

5. Create guidance JSON for next iteration's hypothesis generator

Output format:
{
  "iteration": 1,
  "keepers_analyzed": <count>,
  "hypothesis_clusters": [
    {
      "type": "betting_spread",
      "winning_parameters": {
        "kelly_fraction": [0.45, 0.50, 0.55],
        "max_units": [20, 24, 28],
        "min_units": [1, 2]
      },
      "recommended_focus": "Kelly 0.50 with max 24 units shows strongest edge",
      "suggest_next_variants": 10
    },
    {
      "type": "pair_split_threshold",
      "winning_parameters": {...},
      "recommended_focus": "...",
      "suggest_next_variants": 8
    }
  ],
  "total_variants_to_generate_iteration2": 50
}

Save to: iteration1_bayesian_guidance.json
"""

# Task 4: Generate Iteration 2 Hypotheses
task4 = """
TASK: Generate Iteration 2 Hypotheses (50 variants)

Input: iteration1_bayesian_guidance.json (from previous task)

What to do:
1. Load the Bayesian guidance (winning parameter spaces)
2. Generate 50 new strategy hypotheses FOCUSED on the winning directions
3. Use the recommended parameter ranges to generate variants

Example:
If Kelly betting was a winner, generate 10 variants:
  - Kelly 0.40 with max 20 units
  - Kelly 0.45 with max 22 units
  - Kelly 0.50 with max 24 units
  - Kelly 0.50 with max 28 units
  - Kelly 0.55 with max 24 units
  - ... (5 more variations)

4. Distribute across all winning hypothesis types
5. Create iteration2_automation_backlog.json with 50 task prompts

Output format:
{
  "iteration": 2,
  "total_hypotheses": 50,
  "source": "Bayesian optimization on iteration 1 winners",
  "distribution": {
    "betting_spread": 10,
    "pair_split_threshold": 8,
    "hard_totals": 7,
    "soft_17_strategy": 7,
    "deviation_threshold": 7,
    "double_down": 4
  },
  "hypotheses": [
    {
      "id": 1,
      "type": "betting_spread",
      "name": "Kelly 0.45 Spread 22u",
      "description": "Kelly 0.45 with max 22 units (refined from winner)",
      "parameters": {...}
    },
    ...
  ]
}

Save to: iteration2_automation_backlog.json
"""

# Task 5: Create Iteration 2 Task Manifest
task5 = """
TASK: Create Jules Task Manifest for Iteration 2

Input: iteration2_automation_backlog.json (from previous task)

What to do:
1. Load the 50 iteration 2 hypotheses
2. Create a Jules task for each hypothesis
3. Each task should:
   - Run 10,000 hands of Monte Carlo simulation
   - Test the hypothesis parameters
   - Measure win_rate, EV, p_value, effect_size
   - Apply zero-regression gates (p<0.01, effect>+0.50)
   - Output JSON with decision (KEEP/OMIT)

Format each task as a detailed prompt (same format as iteration 1)

Output:
- automation_backlog_iteration2.json (50 task descriptions ready for Jules dispatch)
- Ready to pass to dispatch_julius_correct.py script
"""

# Task 6: Dispatch Iteration 2 to Jules
task6 = """
TASK: Dispatch Iteration 2 to Jules for Parallel Testing

What to do:
1. Update dispatch_julius_correct.py to read from automation_backlog_iteration2.json
2. Execute: python3 dispatch_julius_correct.py
3. This will create 50 new Jules sessions for iteration 2 hypothesis testing
4. 50 new hypothesis tests will run in parallel
5. Each will simulate 10,000 hands
6. Total: 500,000 hands in this iteration

Expected timeline:
- Dispatch: 5 minutes (50 tasks × 1 sec each)
- Execution: 30-60 minutes (parallelized across Jules agents)
- Collection: 5 minutes
- Total: ~1 hour for complete iteration 2 cycle

Output:
- julius_fanout_manifest_iteration2.json
- julius_session_ids_iteration2.txt
- Ready for monitoring with: python3 monitor_julius_sessions.py
"""

# Task 7: Generate Iteration 2 Results Report
task7 = """
TASK: Generate Iteration 2 Summary Report

What to do:
1. After iteration 2 completes, collect all results
2. Compare against iteration 1 pass rate
3. Generate executive summary with:
   - Iteration 1 vs Iteration 2 comparison
   - Pass rate improvement (expected: 12% → 13%)
   - Best performers in iteration 2
   - Cumulative progress (510k hands → 1M hands)
   - Next steps for iteration 3

Output: iteration2_summary_report.md
"""

tasks = [task1, task2, task3, task4, task5, task6, task7]

print(f"Creating {len(tasks)} automation tasks for Iteration 1 completion...\n")

session_ids = []
failed = 0

for i, task_prompt in enumerate(tasks, 1):
    title = task_prompt.split('\n')[0].replace('TASK: ', '').strip()
    print(f"[{i}/{len(tasks)}] {title[:70]}...", end=" ", flush=True)
    
    payload = {
        "prompt": task_prompt,
        "title": f"AiCan Iteration 1 Task {i:02d}: {title[:80]}",
        "sourceContext": {
            "source": SOURCE_REPO,
            "githubRepoContext": {
                "startingBranch": STARTING_BRANCH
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
                session_ids.append(f"{i:02d}:{title}:{session_id}")
            else:
                print(f"❌ No session name")
                failed += 1
        else:
            print(f"❌ HTTP {response.status_code}")
            failed += 1
    
    except Exception as e:
        print(f"❌ Exception: {str(e)[:50]}")
        failed += 1
    
    import time
    time.sleep(1.0)

print()
print("=" * 80)
print(f"✅ Tasks created: {len(session_ids)}/{len(tasks)}")
print(f"❌ Failed: {failed}/{len(tasks)}")
print()

if session_ids:
    # Save manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "execution_cycle": "Iteration 1 Completion",
        "source_repo": SOURCE_REPO,
        "total_tasks": len(tasks),
        "sessions_created": len(session_ids),
        "failed": failed,
        "tasks": []
    }
    
    for entry in session_ids:
        parts = entry.split(':', 2)
        manifest["tasks"].append({
            "task_number": int(parts[0]),
            "task_name": parts[1],
            "session_id": parts[2]
        })
    
    with open('iteration1_completion_manifest.json', 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print("✅ Saved to iteration1_completion_manifest.json")
    print()
    print("EXECUTION PLAN:")
    print("1. Jules will execute all 7 tasks in sequence")
    print("2. Task 1: Collect & monitor iteration 1 results")
    print("3. Task 2: Apply zero-regression gates")
    print("4. Task 3: Run Bayesian optimization on keepers")
    print("5. Task 4: Generate iteration 2 hypotheses (50 variants)")
    print("6. Task 5: Create iteration 2 task manifest")
    print("7. Task 6: Dispatch iteration 2 to Jules (50 new sessions)")
    print("8. Task 7: Generate summary report")
    print()
    print("Result: Complete hands-off automation of Iteration 1→2 transition")
else:
    print("❌ No sessions created - check API key and connectivity")

print()
print("=" * 80)

