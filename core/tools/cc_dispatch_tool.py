#!/usr/bin/env python3
"""
CC Dispatch Tool - Claude CLI orchestration status and coordination
Provides --status command to verify multi-agent orchestration linkage
"""
import argparse
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

COORD = Path.home() / "DevAge/s23g/coordination"
BRIDGE_HEARTBEAT = COORD / "cc_bridge_heartbeat.json"
AGENT_REGISTRY = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"

def get_bridge_status():
    """Check CC safe bridge status"""
    result = subprocess.run(
        ["ps", "aux"],
        capture_output=True,
        text=True
    )

    bridge_running = "cc_safe_bridge" in result.stdout
    if bridge_running:
        # Extract PID
        for line in result.stdout.splitlines():
            if "cc_safe_bridge" in line and "grep" not in line:
                parts = line.split()
                pid = parts[1]
                return {
                    "status": "running",
                    "pid": pid,
                    "uptime": "active"
                }

    return {"status": "stopped", "pid": None}

def get_cd_orchestrator_status():
    """Check CD orchestrator status (SDK agent)"""
    result = subprocess.run(
        ["ps", "aux"],
        capture_output=True,
        text=True
    )

    # Look for cd_orchestrator or claude-agent process
    for line in result.stdout.splitlines():
        if "cd_orchestrator" in line or ("claude-agent" in line and "8099" in line):
            if "grep" not in line:
                parts = line.split()
                pid = parts[1]
                return {
                    "status": "running",
                    "pid": pid,
                    "port": "8099"
                }

    return {"status": "not_running", "note": "CD SDK orchestrator not detected"}

def get_recent_coordination():
    """Get recent coordination activity"""
    if not AGENT_REGISTRY.exists():
        return []

    recent = []
    with open(AGENT_REGISTRY, 'r') as f:
        lines = f.readlines()
        # Get last 10 events
        for line in lines[-10:]:
            try:
                event = json.loads(line.strip())
                recent.append(event)
            except:
                continue

    return recent

def get_pending_cd_requests():
    """Check for pending CD coordination requests"""
    pending = []
    if COORD.exists():
        for f in COORD.glob("CC_TO_CD_*.json"):
            # Check if there's a corresponding result
            result_file = f.name.replace("CC_TO_CD_", "CD_TO_CC_RESULT_")
            if not (COORD / result_file).exists():
                pending.append(f.name)

    return pending

def print_status():
    """Print comprehensive orchestration status"""
    print("\n" + "="*60)
    print("🔧 Claude CLI Orchestration Status")
    print("="*60)

    # CC Bridge
    bridge = get_bridge_status()
    print(f"\n📡 CC Safe Bridge:")
    if bridge["status"] == "running":
        print(f"  ✅ RUNNING (PID: {bridge['pid']})")
    else:
        print(f"  ❌ STOPPED")

    # Heartbeat
    if BRIDGE_HEARTBEAT.exists():
        try:
            hb = json.loads(BRIDGE_HEARTBEAT.read_text())
            print(f"  Last heartbeat: {hb.get('timestamp', 'unknown')}")
            print(f"  Processed: {hb.get('processed', 0)} requests")
        except:
            print(f"  ⚠️  Heartbeat file corrupt")

    # CD Orchestrator
    cd = get_cd_orchestrator_status()
    print(f"\n🧠 CD Orchestrator (SDK Agent):")
    if cd["status"] == "running":
        print(f"  ✅ RUNNING (PID: {cd['pid']}, Port: {cd.get('port', 'unknown')})")
    else:
        print(f"  ⚠️  NOT RUNNING - Execute SDK setup per CC_TO_CD_SDK_ORCHESTRATOR_REQUEST")

    # Pending requests
    pending = get_pending_cd_requests()
    print(f"\n📋 Pending CD Requests: {len(pending)}")
    for req in pending[:5]:  # Show max 5
        print(f"  - {req}")

    # Recent activity
    recent = get_recent_coordination()
    print(f"\n📊 Recent Coordination Events: {len(recent)}")
    for event in recent[-5:]:  # Show last 5
        agent = event.get('agent', 'unknown')
        action = event.get('event', 'unknown')
        ts = event.get('timestamp', '')[:19]  # Truncate to readable format
        print(f"  [{ts}] {agent}: {action}")

    # Summary
    print("\n" + "="*60)
    if bridge["status"] == "running" and cd["status"] == "running":
        print("✅ ORCHESTRATION STATUS: FULLY OPERATIONAL")
    elif bridge["status"] == "running":
        print("⚠️  ORCHESTRATION STATUS: CC READY, CD PENDING")
    else:
        print("❌ ORCHESTRATION STATUS: INITIALIZATION REQUIRED")
    print("="*60 + "\n")

def main():
    parser = argparse.ArgumentParser(
        description="CC Dispatch Tool - Claude CLI orchestration status"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show comprehensive orchestration status"
    )

    args = parser.parse_args()

    if args.status:
        print_status()
    else:
        # Default: show brief status
        print_status()

if __name__ == "__main__":
    main()
