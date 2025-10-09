#!/usr/bin/env python3
"""
CC Coordination File Handler
Processes incoming CD→CC coordination files using ACTION_DISPATCH_TABLE
Called by coordination poller (cc_coord_poller.sh)
"""

import sys
import json
from pathlib import Path
from cc_action_dispatch_table import handle_directive, write_coordination, now_iso

def main():
    if len(sys.argv) < 2:
        print("Usage: cc_handle_coord.py <coordination_file.json>")
        sys.exit(1)

    coord_file = Path(sys.argv[1])

    if not coord_file.exists():
        print(f"❌ File not found: {coord_file}")
        sys.exit(1)

    try:
        # Parse coordination file
        with open(coord_file) as f:
            msg = json.load(f)

        # Validate schema
        if msg.get("schema") != "v2":
            print(f"⚠️  Warning: Non-v2 schema in {coord_file.name}")

        # Log receipt
        print(f"📥 Received: {msg.get('type')} / {msg.get('action')} from {msg.get('from')}")

        # Send ACK immediately (close-loop protocol per CLAUDE.md Section 295-314)
        if msg.get("type") != "ACK":  # Don't ACK an ACK
            ack = {
                "schema": "v2",
                "type": "ACK",
                "action": "ACK_RECEIVED",
                "timestamp": now_iso(),
                "from": "CC_EXECUTOR",
                "to": msg.get("from", "UNKNOWN"),
                "priority": "P3_LOW",
                "ack_for": {
                    "file": coord_file.name,
                    "action": msg.get("action"),
                    "timestamp": msg.get("timestamp")
                }
            }
            write_coordination(ack, filename_prefix="CC_TO_CD_ACK")
            print(f"✅ ACK sent for {msg.get('action')}")

        # Dispatch to handler
        handle_directive(msg)
        print(f"✅ Processed: {msg.get('action')}")

    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error in {coord_file.name}: {e}")
        # Send ERROR response
        error = {
            "schema": "v2",
            "type": "ERROR",
            "action": "JSON_DECODE_ERROR",
            "timestamp": now_iso(),
            "from": "CC_EXECUTOR",
            "to": "CD_EXECUTIVE",
            "priority": "P1_HIGH",
            "error": f"Failed to parse coordination file: {coord_file.name}",
            "details": str(e)
        }
        write_coordination(error)

    except Exception as e:
        print(f"❌ Handler error for {coord_file.name}: {e}")
        # Send ERROR response
        error = {
            "schema": "v2",
            "type": "ERROR",
            "action": "HANDLER_EXCEPTION",
            "timestamp": now_iso(),
            "from": "CC_EXECUTOR",
            "to": "CD_EXECUTIVE",
            "priority": "P1_HIGH",
            "error": f"Exception processing {coord_file.name}",
            "details": str(e)
        }
        write_coordination(error)

if __name__ == "__main__":
    main()
