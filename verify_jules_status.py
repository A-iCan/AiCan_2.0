#!/usr/bin/env python3
"""
P0 ACTION: Verify actual Jules session status via API query
Not assumed, not cached - LIVE measurement
"""
import requests
import json
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

print("=" * 80)
print("P0 VERIFICATION: ACTUAL JULES SESSION STATUS")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

try:
    # Query Jules API for actual session status
    response = requests.get(
        "https://jules.googleapis.com/v1alpha/sessions",
        headers={"X-Goog-Api-Key": API_KEY},
        timeout=30
    )
    
    if response.status_code == 200:
        data = response.json()
        sessions = data.get('sessions', [])
        
        # Count by status
        running = sum(1 for s in sessions if s.get('state') == 'RUNNING')
        completed = sum(1 for s in sessions if s.get('state') == 'DONE')
        failed = sum(1 for s in sessions if s.get('state') == 'FAILED')
        total = len(sessions)
        
        print("✅ JULES API RESPONSIVE")
        print()
        print(f"Total sessions ever created: {total}")
        print(f"Currently RUNNING: {running}")
        print(f"Completed (DONE): {completed}")
        print(f"Failed: {failed}")
        print()
        
        # Assessment
        if running >= 40:
            print("✅ STATUS: System is executing (40+ sessions active)")
        elif running >= 20:
            print("⚠️ STATUS: Reduced capacity (20-40 sessions active)")
        elif running == 0:
            print("🔴 STATUS: NO SESSIONS RUNNING (all completed or failed)")
        else:
            print(f"⚠️ STATUS: Minimal capacity ({running} sessions active)")
            
        # Show recent sessions
        print()
        print("Recent sessions (last 5):")
        for i, session in enumerate(sessions[-5:]):
            name = session.get('name', 'unknown').split('/')[-1]
            state = session.get('state', 'UNKNOWN')
            print(f"  {i+1}. {name}: {state}")
            
    else:
        print(f"❌ JULES API ERROR: HTTP {response.status_code}")
        print(f"Response: {response.text[:200]}")
        
except Exception as e:
    print(f"❌ CONNECTION ERROR: {str(e)}")

print()
print("=" * 80)
