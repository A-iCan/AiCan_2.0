#!/usr/bin/env python3
"""
P0 DIAGNOSTIC: Why Jules sessions have no output

Query individual session to check full state, error logs, and execution details
"""
import requests
import json
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

print("=" * 80)
print("JULIUS SESSION DIAGNOSTICS - DETAILED STATE INSPECTION")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

# Get recent session IDs from manifests
manifests = [
    ('iteration1', 'jules_fanout_manifest.json'),
    ('iteration2', 'iteration2_dispatch_manifest.json'),
]

for iter_name, manifest_file in manifests:
    print(f"\n{'='*80}")
    print(f"ITERATION: {iter_name}")
    print(f"{'='*80}")
    
    try:
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
    except:
        print(f"❌ Cannot read {manifest_file}")
        continue
    
    # Get first 3 sessions from this iteration
    sessions = manifest.get('sessions', [])[:3]
    
    if not sessions:
        print("❌ No sessions found in manifest")
        continue
    
    for i, session_info in enumerate(sessions, 1):
        session_id = session_info.get('session_id')
        hyp_name = session_info.get('hypothesis_name', 'unknown')
        
        print(f"\n[Session {i}/3] {hyp_name}")
        print(f"Session ID: {session_id}")
        print("-" * 80)
        
        # Query full session state
        try:
            response = requests.get(
                f"https://jules.googleapis.com/v1alpha/sessions/{session_id}",
                headers={"X-Goog-Api-Key": API_KEY},
                timeout=30
            )
            
            if response.status_code == 200:
                session = response.json()
                
                # Extract key fields
                state = session.get('state', 'UNKNOWN')
                create_time = session.get('createTime', 'N/A')
                update_time = session.get('updateTime', 'N/A')
                
                print(f"State: {state}")
                print(f"Created: {create_time}")
                print(f"Updated: {update_time}")
                print()
                
                # Check output field
                output = session.get('output', {})
                output_text = output.get('output', '')
                
                if output_text:
                    print(f"✅ OUTPUT FOUND ({len(output_text)} chars)")
                    # Show first 200 chars
                    print(f"Content preview: {output_text[:200]}...")
                else:
                    print(f"❌ OUTPUT EMPTY")
                    
                # Check error/failure info
                if 'error' in session:
                    print(f"⚠️ ERROR: {session['error']}")
                    
                # Check executionState
                exec_state = session.get('executionState', {})
                if exec_state:
                    print(f"Execution: {exec_state}")
                
                # Check logs field (might store results differently)
                if 'logs' in session:
                    print(f"Logs: {session['logs'][:200] if session['logs'] else 'empty'}")
                    
            else:
                print(f"❌ API Error HTTP {response.status_code}")
                print(f"Response: {response.text[:200]}")
                
        except Exception as e:
            print(f"❌ Exception: {str(e)}")

print("\n" + "=" * 80)
print("DIAGNOSTIC COMPLETE")
print("=" * 80)
