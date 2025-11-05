#!/usr/bin/env python3
"""
Jules Fan-Out Dispatcher - 21 Phase 3 Tasks
Correlation: cursor-2-fanout-1762264656
SOP v23.0 Compliance
"""

import json
import requests
import time
from datetime import datetime

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
REPO_URL = "https://github.com/teano-uTTu-9788/AiCan_2.0"
BASE_BRANCH = "main"
TASKS_FILE = "automation_backlog.json"

print("=== JULES FAN-OUT DISPATCHER ===")
print(f"Timestamp: {datetime.utcnow().isoformat()}Z")
print(f"Repo: {REPO_URL}")
print(f"Branch: {BASE_BRANCH}")
print()

# Read tasks from backlog
with open(TASKS_FILE, 'r') as f:
    tasks = json.load(f)

total_tasks = len(tasks)
print(f"Total tasks: {total_tasks}")
print()

# Dispatch each task
session_ids = []
for i, task_desc in enumerate(tasks, 1):
    print(f"[{i}/{total_tasks}] Dispatching: {task_desc[:80]}...")
    
    # Create Jules session
    try:
        response = requests.post(
            "https://jules.googleapis.com/v1alpha/sessions",
            headers={
                "X-Goog-Api-Key": API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "github": {
                    "repositoryUrl": REPO_URL,
                    "baseBranch": BASE_BRANCH
                },
                "userMessage": f"Phase 3 Task {i:02d}: {task_desc}"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            session_id = data.get('name', '').replace('sessions/', '')
            if session_id:
                print(f"  ✅ Session created: {session_id}")
                session_ids.append(session_id)
            else:
                print(f"  ❌ No session ID in response")
                print(f"  Response: {json.dumps(data)[:200]}")
        else:
            print(f"  ❌ HTTP {response.status_code}")
            print(f"  Response: {response.text[:200]}")
    
    except Exception as e:
        print(f"  ❌ Exception: {str(e)[:100]}")
    
    # Small delay to avoid rate limiting
    time.sleep(0.5)

print()
print("=== DISPATCH COMPLETE ===")
print(f"Sessions created: {len(session_ids)}/{total_tasks}")
print()

if session_ids:
    print("Session IDs:")
    for sid in session_ids:
        print(sid)
    print()
    
    # Save to file
    with open('jules_session_ids.txt', 'w') as f:
        for sid in session_ids:
            f.write(f"{sid}\n")
    print("✅ Saved to jules_session_ids.txt")
else:
    print("❌ No sessions created")
