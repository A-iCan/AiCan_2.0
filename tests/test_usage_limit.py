#!/usr/bin/env python3
"""
Test script to simulate usage limit detection
"""

import json
import time
from datetime import datetime
from pathlib import Path

# Create a fake rate limit error in logs
log_file = Path("/Users/nguythe/AiCan_2.0/logs/test_rate_limit.log")
log_file.parent.mkdir(exist_ok=True)

with open(log_file, "a") as f:
    f.write(f"{datetime.now()} - ERROR - Rate limit exceeded: 429 Too Many Requests\n")
    f.write(f"{datetime.now()} - ERROR - Usage limit reached, please wait for reset\n")

print("✅ Created test rate limit errors in log")

# Wait a moment for the monitor to detect it
print("⏳ Waiting 90 seconds for monitor to detect (checks every minute)...")
time.sleep(90)

# Check if agents were paused
pause_marker = Path("/Users/nguythe/AiCan_2.0/data/agents_paused.marker")
if pause_marker.exists():
    print("✅ SUCCESS: Monitor detected limit and paused agents!")
    with open(pause_marker, "r") as f:
        print(f"Pause marker contents: {f.read()}")
else:
    print("❌ No pause marker found - monitor may not have detected the test")

# Check monitor state
state_file = Path("/Users/nguythe/AiCan_2.0/data/usage_monitor_state.json")
if state_file.exists():
    with open(state_file, "r") as f:
        state = json.load(f)
        print(f"\n📊 Monitor State:")
        print(f"  - Limit reached: {state.get('limit_reached_time', 'Not set')}")
        print(f"  - Agents paused: {state.get('agents_paused', False)}")
        print(f"  - Last updated: {state.get('last_updated', 'Unknown')}")

# Clean up test log
log_file.unlink()
print("\n🧹 Cleaned up test log file")
