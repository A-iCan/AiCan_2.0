#!/usr/bin/env python3
"""
Jules Fan-Out Dispatcher v3 - CORRECT API FORMAT
Using format from run_automation_pipeline.sh (working example)
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SOURCE_REPO_NAME = "sources/github/teano-uTTu-9788/AiCan_2.0"
STARTING_BRANCH = "main"
TASKS_FILE = "automation_backlog.json"

print("=== JULES FAN-OUT DISPATCHER V3 (CORRECT FORMAT) ===")
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"Source Repo: {SOURCE_REPO_NAME}")
print(f"Branch: {STARTING_BRANCH}")
print()

# Read tasks
with open(TASKS_FILE, 'r') as f:
    tasks = json.load(f)

print(f"Total tasks: {len(tasks)}")
print()

session_ids = []
failed = 0

for i, task_prompt in enumerate(tasks, 1):
    print(f"[{i:02d}/{len(tasks)}] {task_prompt[:65]}...")
    
    # Build payload using CORRECT format from working script
    payload = {
        "prompt": task_prompt,
        "title": f"Phase 3 Task {i:02d}: {task_prompt[:80]}",
        "sourceContext": {
            "source": SOURCE_REPO_NAME,
            "githubRepoContext": {
                "startingBranch": STARTING_BRANCH
            }
        }
        # Note: NOT including automationMode as it doesn't work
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
                print(f"     ✅ {session_id}")
                session_ids.append(f"{i:02d}:{session_id}")
            else:
                print(f"     ❌ No session name in response")
                failed += 1
        else:
            print(f"     ❌ HTTP {response.status_code}")
            error_msg = response.json().get('error', {}).get('message', '')
            if error_msg:
                print(f"        {error_msg[:80]}")
            failed += 1
    
    except Exception as e:
        print(f"     ❌ Exception: {str(e)[:70]}")
        failed += 1
    
    # Rate limit delay
    time.sleep(1.0)

print()
print("=" * 70)
print(f"✅ Sessions created: {len(session_ids)}/{len(tasks)}")
print(f"❌ Failed: {failed}/{len(tasks)}")
print()

if session_ids:
    print("Session IDs:")
    for sid in session_ids:
        task_num, session_id = sid.split(':', 1)
        print(f"  Task {task_num}: {session_id}")
    
    # Save to file
    with open('jules_session_ids.txt', 'w') as f:
        for sid in session_ids:
            f.write(f"{sid}\n")
    
    # Save manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_repo": SOURCE_REPO_NAME,
        "starting_branch": STARTING_BRANCH,
        "total_tasks": len(tasks),
        "sessions_created": len(session_ids),
        "failed": failed,
        "sessions": []
    }
    
    for sid_entry in session_ids:
        task_num, session_id = sid_entry.split(':', 1)
        manifest["sessions"].append({
            "task_number": int(task_num),
            "session_id": session_id,
            "task_description": tasks[int(task_num) - 1]
        })
    
    with open('jules_fanout_manifest.json', 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print()
    print("✅ Saved to jules_session_ids.txt")
    print("✅ Saved manifest to jules_fanout_manifest.json")
else:
    print("❌ No sessions created")

print()
print("Done.")
