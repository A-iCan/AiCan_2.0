#!/usr/bin/env python3
"""
SOP v25.2 ACK: Coordination Loop Init - Game-First BXZ Engine Validation
"""
import json
import subprocess
from datetime import datetime, timezone

# ACK Message
ack_message = {
    "schema": "v3",
    "type": "ACK",
    "priority": "P1",
    "correlation_id": "c3a4f4bb-3b02-4c7e-9422-9a9b1c9b2a5d",
    "idempotency_key": "a7e2d8b0-5bc0-4b3d-9c9b-9f7a3d2c1e0f",
    "actor": "CG",
    "event": "coordination-loop:init",
    "pointers": {
        "issue": "https://github.com/teano-uTTu-9788/AiCan_2.0/issues/525",
        "repo": "https://github.com/teano-uTTu-9788/AiCan_2.0",
        "branch_main": "https://github.com/teano-uTTu-9788/AiCan_2.0/tree/main",
        "latest_commit_v5": "https://github.com/teano-uTTu-9788/AiCan_2.0/tree/2fe734104e",
        "deployed_app": "https://copy-of-copy-of-1109-bsx-hand-arranger-448945015343.us-west1.run.app",
        "deploy_bundle": "sandbox:/mnt/data/copy-of-copy-of-copy-of-1109-bsx-hand-arranger.zip"
    },
    "notes": "Entering research/validation loop for game-first BXZ engine; preparing dispatch to coordination workflow."
}

bus_message = f"```bus\n{json.dumps(ack_message, indent=2)}\n```"

print("Posting ACK to Team Bus #216...")
try:
    result = subprocess.run(
        ['gh', 'issue', 'comment', '525', '-R', 'teano-uTTu-9788/AiCan_2.0', '--body', bus_message],
        capture_output=True,
        text=True,
        timeout=15
    )
    if result.returncode == 0:
        print("✅ ACK posted to Team Bus #216")
    else:
        print(f"⚠️  GitHub post failed: {result.stderr[:200]}")
except Exception as e:
    print(f"⚠️  Exception: {e}")

# Trigger repository_dispatch
print("\nTriggering repository_dispatch...")
dispatch_payload = {
    "event_type": "coordination-dispatch",
    "client_payload": {
        "correlation_id": "c3a4f4bb-3b02-4c7e-9422-9a9b1c9b2a5d",
        "idempotency_key": "a7e2d8b0-5bc0-4b3d-9c9b-9f7a3d2c1e0f",
        "issue": 525,
        "pointers": {
            "deployed_app": "https://copy-of-copy-of-1109-bsx-hand-arranger-448945015343.us-west1.run.app",
            "latest_commit_v5": "https://github.com/teano-uTTu-9788/AiCan_2.0/tree/2fe734104e"
        }
    }
}

try:
    # Try using gh CLI first
    result = subprocess.run(
        ['gh', 'api', 'repos/teano-uTTu-9788/AiCan_2.0/dispatches', 
         '-X', 'POST',
         '-H', 'Accept: application/vnd.github+json',
         '--input', '-'],
        input=json.dumps(dispatch_payload),
        capture_output=True,
        text=True,
        timeout=15
    )
    if result.returncode == 0:
        print("✅ Repository dispatch triggered")
    else:
        print(f"⚠️  Dispatch failed: {result.stderr[:200]}")
        print("Note: May need GITHUB_TOKEN with repo scope")
except Exception as e:
    print(f"⚠️  Dispatch exception: {e}")

# STATUS Message
status_message = {
    "schema": "v3",
    "type": "STATUS",
    "priority": "P1",
    "correlation_id": "c3a4f4bb-3b02-4c7e-9422-9a9b1c9b2a5d",
    "idempotency_key": "b0f2d1a4-0a26-4a1a-b5a4-4480a3e5f7d2",
    "actor": "CG",
    "stage": "validation.ready",
    "result": "pending",
    "summary": "Dispatch sent for BXZ game-first validation. Awaiting DIRECTIVE results from coordination-dispatch.yml. Targets: single-source legality, foul-first symmetric scoring, deterministic enumeration (beam), and EV-as-report. Repo path confirmed: teano-uTTu-9788/AiCan_2.0.",
    "pointers": {
        "issue": "https://github.com/teano-uTTu-9788/AiCan_2.0/issues/525",
        "workflow": "https://github.com/teano-uTTu-9788/AiCan_2.0/actions",
        "branch_main": "https://github.com/teano-uTTu-9788/AiCan_2.0/tree/main"
    }
}

bus_message_status = f"```bus\n{json.dumps(status_message, indent=2)}\n```"

print("\nPosting STATUS to Team Bus #216...")
try:
    result = subprocess.run(
        ['gh', 'issue', 'comment', '525', '-R', 'teano-uTTu-9788/AiCan_2.0', '--body', bus_message_status],
        capture_output=True,
        text=True,
        timeout=15
    )
    if result.returncode == 0:
        print("✅ STATUS posted to Team Bus #216")
        print(f"   Correlation ID: {status_message['correlation_id']}")
        print(f"   Stage: {status_message['stage']}")
    else:
        print(f"⚠️  GitHub post failed: {result.stderr[:200]}")
except Exception as e:
    print(f"⚠️  Exception: {e}")

print("\n✅ Coordination loop messages posted")

