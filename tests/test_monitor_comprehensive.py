#!/usr/bin/env python3
"""
Comprehensive test of the usage limit monitoring system
"""

import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

print("🧪 COMPREHENSIVE USAGE MONITOR TEST")
print("=" * 40)

# 1. Check monitor status
print("\n1️⃣ Checking Monitor Status:")
result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
monitor_running = "usage_limit_monitor_standalone" in result.stdout
print(f"   Monitor running: {'✅ YES' if monitor_running else '❌ NO'}")

# 2. Check current state
print("\n2️⃣ Current Monitor State:")
state_file = Path("/Users/nguythe/AiCan_2.0/data/usage_monitor_state.json")
if state_file.exists():
    with open(state_file, "r") as f:
        state = json.load(f)
    print(f"   Last updated: {state['last_updated']}")
    print(f"   Agents paused: {state['agents_paused']}")
    print(f"   Reset duration: {state['reset_duration_seconds']/3600:.1f} hours")
    print(f"   Patterns learned: {len(state['usage_patterns'])}")

# 3. Test Claude availability check
print("\n3️⃣ Testing Claude Availability:")
try:
    result = subprocess.run(
        ["claude", "--version"], capture_output=True, text=True, timeout=5
    )
    claude_available = result.returncode == 0
    print(f"   Claude CLI: {'✅ Available' if claude_available else '❌ Not available'}")
except Exception as e:
    print(f"   Claude CLI: ❌ Error - {str(e)}")

# 4. Check active agents
print("\n4️⃣ Active Agents:")
agents = {
    "Task Processor": "task_processor",
    "Deployment Monitor": "deployment_monitor",
    "Usage Monitor": "usage_limit_monitor",
}

for name, pattern in agents.items():
    result = subprocess.run(["pgrep", "-f", pattern], capture_output=True)
    running = result.returncode == 0
    print(f"   {name}: {'✅ Running' if running else '❌ Stopped'}")

# 5. Check logs for recent activity
print("\n5️⃣ Recent Monitor Activity:")
log_file = Path("/Users/nguythe/AiCan_2.0/logs/monitoring/usage_limit_monitor.log")
if log_file.exists():
    result = subprocess.run(
        ["tail", "-5", str(log_file)], capture_output=True, text=True
    )
    lines = result.stdout.strip().split("\n")
    for line in lines[-3:]:
        if "status:" in line or "INFO" in line:
            print(f"   {line.strip()}")

# 6. Test restart mechanism
print("\n6️⃣ Restart Mechanism Test:")
restart_script = Path("/Users/nguythe/AiCan_2.0/scripts/emergency_restart_agents.sh")
print(f"   Restart script exists: {'✅ YES' if restart_script.exists() else '❌ NO'}")
print(
    f"   Restart script executable: {'✅ YES' if restart_script.stat().st_mode & 0o111 else '❌ NO'}"
)

# 7. Summary
print("\n📊 SYSTEM HEALTH SUMMARY:")
health_checks = {
    "Monitor Running": monitor_running,
    "State Tracking": state_file.exists(),
    "Restart Ready": restart_script.exists() and restart_script.stat().st_mode & 0o111,
    "Logs Active": log_file.exists(),
}

all_healthy = all(health_checks.values())
for check, status in health_checks.items():
    print(f"   {check}: {'✅' if status else '❌'}")

print(f"\n{'✅ SYSTEM READY' if all_healthy else '⚠️  ISSUES DETECTED'}")
print(f"The monitor will automatically restart agents when usage limits reset.")

# Show next steps
print("\n📋 Next Steps:")
print("   1. Monitor will detect when Claude becomes unavailable")
print("   2. Agents will pause automatically")
print("   3. When Claude is available again, agents restart")
print("   4. System learns your reset patterns over time")

print("\n✨ Test complete!")
