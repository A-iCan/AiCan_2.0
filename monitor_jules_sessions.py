#!/usr/bin/env python3
"""
Monitor Jules Sessions - Check Progress of 20 Dispatched Tasks
Correlation: cursor-2-fanout-monitor-1762264889
"""

import json
import requests
import sys
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
SESSION_IDS_FILE = "jules_session_ids.txt"

def get_session_status(session_id):
    """Get status of a single Jules session"""
    try:
        response = requests.get(
            f"https://jules.googleapis.com/v1alpha/sessions/{session_id}",
            headers={"X-Goog-Api-Key": API_KEY},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return {
                "session_id": session_id,
                "state": data.get("state", "UNKNOWN"),
                "create_time": data.get("createTime", ""),
                "update_time": data.get("updateTime", ""),
                "error": data.get("error", {}).get("message", None)
            }
        else:
            return {
                "session_id": session_id,
                "state": "API_ERROR",
                "error": f"HTTP {response.status_code}"
            }
    except Exception as e:
        return {
            "session_id": session_id,
            "state": "EXCEPTION",
            "error": str(e)[:100]
        }

def main():
    print("=" * 70)
    print("JULES SESSION MONITOR")
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print("=" * 70)
    print()
    
    # Load session IDs
    with open(SESSION_IDS_FILE, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]
    
    sessions = []
    for line in lines:
        if ':' in line:
            task_num, session_id = line.split(':', 1)
            sessions.append((task_num, session_id))
        else:
            sessions.append(("??", line))
    
    total = len(sessions)
    print(f"Total sessions: {total}")
    print()
    
    # Check each session
    states = {}
    results = []
    
    for task_num, session_id in sessions:
        print(f"Task {task_num}: {session_id}...", end=" ", flush=True)
        status = get_session_status(session_id)
        state = status["state"]
        states[state] = states.get(state, 0) + 1
        results.append(status)
        
        if state == "COMPLETED":
            print("✅ COMPLETED")
        elif state == "PENDING":
            print("⏳ PENDING")
        elif state == "ACTIVE":
            print("🔄 ACTIVE")
        elif state == "FAILED":
            print(f"❌ FAILED: {status.get('error', 'Unknown')}")
        else:
            print(f"⚠️  {state}")
    
    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for state, count in sorted(states.items()):
        pct = (count / total) * 100
        print(f"{state:15s}: {count:2d}/{total} ({pct:5.1f}%)")
    
    print()
    
    # Save results
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_sessions": total,
        "states": states,
        "sessions": results
    }
    
    with open('jules_monitor_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print("✅ Saved to jules_monitor_report.json")
    print()
    
    # Exit code based on completion
    if states.get("COMPLETED", 0) == total:
        print("🎉 ALL SESSIONS COMPLETED!")
        sys.exit(0)
    elif states.get("FAILED", 0) > 0:
        print(f"⚠️  {states['FAILED']} session(s) failed")
        sys.exit(1)
    else:
        print("⏳ Sessions still in progress...")
        sys.exit(2)

if __name__ == "__main__":
    main()

