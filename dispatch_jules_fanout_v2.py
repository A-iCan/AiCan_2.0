#!/usr/bin/env python3
"""
Jules Fan-Out Dispatcher v2 - Corrected API Format
Correlation: cursor-2-fanout-1762264656
SOP v23.0 Compliance
"""

import json
import requests
import time
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
GITHUB_REPO = "teano-uTTu-9788/AiCan_2.0"
TASKS_FILE = "automation_backlog.json"

print("=== JULES FAN-OUT DISPATCHER V2 ===")
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print(f"GitHub Repo: {GITHUB_REPO}")
print()

# Read tasks from backlog
with open(TASKS_FILE, 'r') as f:
    tasks = json.load(f)

total_tasks = len(tasks)
print(f"Total tasks: {total_tasks}")
print()

# Dispatch each task
session_ids = []
failed_count = 0

for i, task_desc in enumerate(tasks, 1):
    print(f"[{i}/{total_tasks}] {task_desc[:70]}...")
    
    # Create Jules session with simplified payload
    try:
        payload = {
            "userMessage": f"[Phase 3 Task {i:02d}] {task_desc}\n\nGitHub Repo: https://github.com/{GITHUB_REPO}\nBranch: main\nWorking Dir: blackjack-multiplayer-ais/"
        }
        
        response = requests.post(
            "https://jules.googleapis.com/v1alpha/sessions",
            headers={
                "X-Goog-Api-Key": API_KEY,
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            session_id = data.get('name', '').replace('sessions/', '')
            if session_id:
                print(f"  ✅ {session_id}")
                session_ids.append(f"{i:02d}:{session_id}")
            else:
                print(f"  ❌ No session ID")
                failed_count += 1
        else:
            print(f"  ❌ HTTP {response.status_code}")
            if response.status_code == 400:
                print(f"     {response.json().get('error', {}).get('message', '')[:100]}")
            failed_count += 1
    
    except Exception as e:
        print(f"  ❌ {str(e)[:80]}")
        failed_count += 1
    
    # Rate limiting delay
    time.sleep(0.6)

print()
print("=" * 60)
print(f"Sessions created: {len(session_ids)}/{total_tasks}")
print(f"Failed: {failed_count}/{total_tasks}")
print()

if session_ids:
    print("Session IDs:")
    for sid in session_ids:
        print(f"  {sid}")
    print()
    
    # Save to file
    with open('jules_session_ids.txt', 'w') as f:
        for sid in session_ids:
            f.write(f"{sid}\n")
    print("✅ Saved to jules_session_ids.txt")
    
    # Save detailed manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tasks": total_tasks,
        "sessions_created": len(session_ids),
        "failed": failed_count,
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
    print("✅ Saved manifest to jules_fanout_manifest.json")
else:
    print("❌ No sessions created - check API key and payload format")

print()
print("Done.")
