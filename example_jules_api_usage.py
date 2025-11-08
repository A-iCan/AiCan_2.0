#!/usr/bin/env python3
"""
Example: Correct Jules API Usage with automationMode

This demonstrates the PROPER way to use Jules API with AUTO_CREATE_PR.
Based on user correction: automationMode goes in sourceContext, not issue body.
"""

import os
from aican.agents.jules_integration import JulesClient

# Initialize Jules client
jules = JulesClient(
    api_key=os.getenv("JULES_API_KEY"),
    source_repo="sources/github/A-iCan/Black_Jack_v2",
    starting_branch="main",
    daily_task_limit=300
)

# Check capacity
has_capacity, used, remaining = jules.check_capacity()
print(f"Jules capacity: {used}/{jules.daily_task_limit} (remaining: {remaining})")

if has_capacity:
    # Dispatch task with AUTO_CREATE_PR mode
    result = jules.dispatch_task(
        prompt="""Create comprehensive unit tests for Hard hand totals (5-21) vs dealer 2.

Requirements:
- Test all Hard totals from 5 to 21
- Assert getBestAction() returns correct decision per basic strategy
- Cover both S17 and H17 rule variations
- Include edge cases (5-card 21, etc.)
- Achieve 100% coverage for Hard totals vs dealer 2

Files to modify: tests/strategy/hard-vs-2.test.ts""",
        title="Hard totals vs Dealer 2 tests",
        automation_mode="AUTO_CREATE_PR"  # ← CORRECT USAGE
    )
    
    if result.status == "success":
        print(f"✅ Task dispatched!")
        print(f"   Session ID: {result.session_id}")
        print(f"   Monitor: https://jules.google.com/task/{result.session_id}")
        print(f"   PR will be created automatically")
    else:
        print(f"❌ Error: {result.error}")
else:
    print(f"❌ Capacity exceeded: {used}/{jules.daily_task_limit}")

# Example: Batch dispatch
tasks = [
    {"title": "Soft vs D2", "prompt": "Test Soft hands vs dealer 2..."},
    {"title": "Pairs vs D2", "prompt": "Test pair splits vs dealer 2..."},
]

print("\nBatch dispatching...")
for i, task in enumerate(tasks, 1):
    result = jules.dispatch_task(
        prompt=task["prompt"],
        title=task["title"],
        automation_mode="AUTO_CREATE_PR"  # Enable auto-PR for each
    )
    print(f"{i}. {task['title']}: {result.status}")
    if result.status == "success":
        print(f"   Session: {result.session_id}")

print(f"\nTotal capacity used: {jules.daily_task_count}/{jules.daily_task_limit}")
