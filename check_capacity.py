#!/usr/bin/env python3
"""Check Jules API capacity - how many sessions are actually running"""
import requests
import json
from datetime import datetime, timezone

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

print("=" * 80)
print("JULES CAPACITY CHECK")
print("=" * 80)
print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
print()

# Check dispatch manifests to count active sessions
manifests = {
    1: "iteration1_dispatch_manifest.json",
    2: "iteration2_dispatch_manifest.json",
    3: "iteration3_dispatch_manifest.json",
}

total_sessions = 0
for iter_num, filename in manifests.items():
    try:
        with open(filename, 'r') as f:
            manifest = json.load(f)
            created = manifest.get('created', 0)
            total_sessions += created
            print(f"Iteration {iter_num}: {created} sessions created")
    except:
        print(f"Iteration {iter_num}: Not found or error")

print()
print(f"Total sessions created: {total_sessions}")
print(f"Jules capacity limit: 60 concurrent")
print(f"Status: {'⚠️ OVER CAPACITY' if total_sessions > 60 else '✅ Within capacity'}")
print()

# Recommendation
if total_sessions > 60:
    excess = total_sessions - 60
    print(f"⚠️ ISSUE: {excess} sessions over limit (exceeds 60 maximum)")
    print()
    print("RECOMMENDATION:")
    print("1. Wait for Iteration 1 results (41 sessions) to complete")
    print("2. Pause Iteration 3-5 dispatch until slots free")
    print("3. Once Iteration 1 results processed, resume with Iteration 4-5")
    print()
    print("Timeline adjustment:")
    print("  • Iter 1 completion: 30-60 minutes from start")
    print("  • After gates applied: 10 minutes")
    print("  • Resume Iter 4-5: Can dispatch immediately after")
