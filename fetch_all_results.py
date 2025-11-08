#!/usr/bin/env python3
"""
Fetch actual results from all 30 Jules sessions
Measurement-first approach: get real data before analyzing
"""
import requests
import json
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

print("=" * 80)
print("FETCHING ACTUAL JULES SESSION RESULTS")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

# Get all sessions
response = requests.get(
    "https://jules.googleapis.com/v1alpha/sessions",
    headers={"X-Goog-Api-Key": API_KEY},
    timeout=30
)

if response.status_code != 200:
    print(f"❌ Failed to fetch sessions: HTTP {response.status_code}")
    exit(1)

data = response.json()
sessions = data.get('sessions', [])

print(f"Total sessions found: {len(sessions)}")
print()

# Collect results
results = []
failed_sessions = []

for session in sessions:
    session_id = session.get('name', '').split('/')[-1]
    state = session.get('state', 'UNKNOWN')
    
    print(f"Session {session_id}: {state}", end=" ... ", flush=True)
    
    # Try to fetch output
    try:
        output = session.get('output', {})
        output_text = output.get('output', '')
        
        if output_text:
            # Try to parse as JSON
            try:
                result_json = json.loads(output_text)
                results.append({
                    'session_id': session_id,
                    'state': state,
                    'data': result_json
                })
                print("✅ JSON found")
            except:
                # Not valid JSON, save raw
                results.append({
                    'session_id': session_id,
                    'state': state,
                    'raw_output': output_text[:200]
                })
                print("⚠️ Raw output (not JSON)")
        else:
            failed_sessions.append(session_id)
            print("❌ No output")
    except Exception as e:
        failed_sessions.append(session_id)
        print(f"❌ Error: {str(e)[:30]}")

print()
print("=" * 80)
print("RESULTS SUMMARY")
print("=" * 80)
print(f"Sessions with output: {len(results)}")
print(f"Sessions without output: {len(failed_sessions)}")
print()

# Show successful results
print("SUCCESSFUL RESULTS (with JSON data):")
print("-" * 80)
successful = [r for r in results if 'data' in r]
print(f"Count: {len(successful)}")

if successful:
    print("\nFirst result structure:")
    print(json.dumps(successful[0], indent=2)[:500])
    
    # Extract hypothesis results
    print("\nHypothesis results:")
    for r in successful[:5]:
        data = r.get('data', {})
        hyp_id = data.get('hypothesis_id', 'unknown')
        win_rate = data.get('win_rate', 'N/A')
        ev = data.get('expected_value', 'N/A')
        p_val = data.get('p_value', 'N/A')
        effect = data.get('effect_size', 'N/A')
        decision = data.get('decision', 'N/A')
        print(f"  {hyp_id}: WR={win_rate:.4f}, EV={ev:.4f}, p={p_val:.4f}, effect={effect:.2f}, decision={decision}")

print()
print("FAILED SESSIONS (no output):")
print("-" * 80)
print(f"Count: {len(failed_sessions)}")
if failed_sessions:
    for sid in failed_sessions[:5]:
        print(f"  {sid}")

# Save all results to file
with open('/Users/nguythe/DevAge/blackjack-multiplayer-ais/all_jules_results.json', 'w') as f:
    json.dump({
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'total_sessions': len(sessions),
        'successful_results': len(successful),
        'failed_sessions': len(failed_sessions),
        'results': successful
    }, f, indent=2)

print()
print("✅ Results saved to all_jules_results.json")
print()

