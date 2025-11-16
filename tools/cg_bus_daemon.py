#!/usr/bin/env python3
"""
CG Bus Daemon - Local Message Processing
=========================================

Monitors local bus (message_bus.jsonl) for messages directed to CG,
processes them (generates CG responses), and writes to bus_outbox.jsonl.

This script is a LOCAL daemon that runs on the user's machine where CG (ChatGPT)
is accessible. It does NOT call the CG API directly but instead:
1. Reads messages from bus
2. Filters for CG-directed messages
3. Writes them to outbox for manual CG processing
4. (Future: integrate with CG API when available)

Usage:
    # Single run (process all pending messages)
    python tools/cg_bus_daemon.py --once

    # Daemon mode (continuous monitoring)
    python tools/cg_bus_daemon.py --monitor --interval 30

    # Dry run (show what would be processed)
    python tools/cg_bus_daemon.py --once --dry-run

Environment Variables:
    BUS_PATH: Path to message_bus.jsonl (default: DevAge/bus/message_bus.jsonl)
    OUTBOX_PATH: Path to bus_outbox.jsonl (default: DevAge/bus/outbox/bus_outbox.jsonl)
"""

import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set

PROJECT_ROOT = Path(__file__).parent.parent
BUS_PATH = Path(os.getenv("BUS_PATH", PROJECT_ROOT / "DevAge" / "bus" / "message_bus.jsonl"))
OUTBOX_PATH = Path(os.getenv("OUTBOX_PATH", PROJECT_ROOT / "DevAge" / "bus" / "outbox" / "bus_outbox.jsonl"))
STATE_FILE = PROJECT_ROOT / "DevAge" / "bus" / ".cg_daemon_state.json"


def load_daemon_state() -> Dict[str, Any]:
    """Load daemon state (last processed line number, etc.)."""
    if not STATE_FILE.exists():
        return {"last_processed_line": 0, "processed_correlation_ids": []}

    try:
        with STATE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"last_processed_line": 0, "processed_correlation_ids": []}


def save_daemon_state(state: Dict[str, Any]) -> None:
    """Save daemon state to disk."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def load_bus_messages(bus_path: Path, start_line: int = 0) -> List[Dict[str, Any]]:
    """
    Load messages from bus JSONL file starting from given line.

    Args:
        bus_path: Path to bus file
        start_line: Line number to start from (0-indexed)

    Returns:
        List of messages
    """
    if not bus_path.exists():
        return []

    messages = []
    with bus_path.open("r", encoding="utf-8") as f:
        for line_num, line in enumerate(f):
            if line_num < start_line:
                continue

            line = line.strip()
            if not line:
                continue

            try:
                msg = json.loads(line)
                messages.append(msg)
            except json.JSONDecodeError as e:
                print(f"WARNING: Invalid JSON at line {line_num + 1}: {e}", file=sys.stderr)
                continue

    return messages


def is_message_for_cg(msg: Dict[str, Any]) -> bool:
    """
    Check if message is directed to CG.

    Checks:
    - msg["to"] contains "CG"
    - msg["to"] contains "ALL"
    - msg["role"] == "CG" and msg["kind"] == "DIRECTIVE"
    """
    to_list = msg.get("to", [])

    # Handle old schema where 'to' might be a string
    if isinstance(to_list, str):
        to_list = [to_list]

    # Check if CG is in recipient list
    if "CG" in to_list or "ALL" in to_list:
        return True

    # Check if role-based directive
    if msg.get("role") == "CG" and msg.get("kind") == "DIRECTIVE":
        return True

    return False


def build_cg_response(incoming: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build CG response message for a given incoming message.

    This is a PLACEHOLDER. In production, this would:
    1. Extract directive from incoming message
    2. Call CG API (or prompt user to provide CG response)
    3. Parse CG's response
    4. Build structured v3 STATUS message

    For now, it creates an ACK response.
    """
    correlation_id = incoming.get("correlation_id", str(uuid.uuid4()))
    from_agent = incoming.get("from", "UNKNOWN")
    priority = incoming.get("priority", "P2")
    kind = incoming.get("kind", "MESSAGE")

    response = {
        "schema": "v3",
        "kind": "STATUS",
        "role": "CG",
        "from": "CG",
        "to": [from_agent, "ALL"],
        "priority": priority,
        "idempotency_key": f"cg:{correlation_id}:ack:{int(time.time())}",
        "correlation_id": correlation_id,
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "pointers": {
            "bus_inbox": str(BUS_PATH.relative_to(PROJECT_ROOT))
        },
        "summary": f"CG received {kind} from {from_agent}",
        "body": f"CG has acknowledged receipt of {kind} message.\n\n**Note:** This is an automated ACK. Full CG processing requires manual intervention or CG API integration.",
        "status": {
            "state": "received",
            "directives_processed": [],
            "errors": [],
            "warnings": ["CG daemon is in stub mode - full processing not yet implemented"]
        },
        "meta": {
            "source": "cg_bus_daemon.py",
            "mode": "stub",
            "upstream_correlation_id": correlation_id
        }
    }

    return response


def append_to_outbox(outbox_path: Path, messages: List[Dict[str, Any]]) -> None:
    """Append messages to outbox JSONL file."""
    if not messages:
        return

    outbox_path.parent.mkdir(parents=True, exist_ok=True)

    with outbox_path.open("a", encoding="utf-8") as f:
        for msg in messages:
            json.dump(msg, f, separators=(",", ":"))
            f.write("\n")

    print(f"✅ Wrote {len(messages)} messages to outbox: {outbox_path}")


def process_messages(dry_run: bool = False) -> int:
    """
    Process new messages directed to CG.

    Returns:
        Number of messages processed
    """
    # Load state
    state = load_daemon_state()
    last_processed_line = state.get("last_processed_line", 0)
    processed_corr_ids = set(state.get("processed_correlation_ids", []))

    # Load new messages
    messages = load_bus_messages(BUS_PATH, start_line=last_processed_line)

    if not messages:
        print("No new messages to process")
        return 0

    print(f"Processing {len(messages)} new messages from line {last_processed_line + 1}...")

    # Filter for CG-directed messages
    cg_messages = [msg for msg in messages if is_message_for_cg(msg)]

    # Filter out already processed correlation IDs
    new_messages = []
    for msg in cg_messages:
        corr_id = msg.get("correlation_id")
        if corr_id not in processed_corr_ids:
            new_messages.append(msg)
            processed_corr_ids.add(corr_id)

    if not new_messages:
        print(f"All {len(cg_messages)} CG-directed messages already processed")
        # Update line counter
        state["last_processed_line"] = last_processed_line + len(messages)
        save_daemon_state(state)
        return 0

    print(f"Found {len(new_messages)} new CG-directed messages")

    # Build responses
    responses = []
    for msg in new_messages:
        response = build_cg_response(msg)
        responses.append(response)

        print(f"  - {msg.get('kind')} from {msg.get('from')} [corr_id={msg.get('correlation_id')}]")

    # Write to outbox
    if dry_run:
        print("\n[DRY RUN] Would write to outbox:")
        for resp in responses:
            print(f"  - {json.dumps(resp, indent=2)}")
    else:
        append_to_outbox(OUTBOX_PATH, responses)

    # Update state
    state["last_processed_line"] = last_processed_line + len(messages)
    state["processed_correlation_ids"] = list(processed_corr_ids)[-1000:]  # Keep last 1000
    save_daemon_state(state)

    return len(new_messages)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="CG Bus Daemon - Local Message Processing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Process once and exit (default: continuous monitoring)"
    )

    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Monitor mode (continuous polling)"
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Polling interval in seconds (default: 30)"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Dry run mode (show what would be processed)"
    )

    args = parser.parse_args()

    print(f"CG Bus Daemon")
    print(f"  Bus: {BUS_PATH}")
    print(f"  Outbox: {OUTBOX_PATH}")
    print(f"  Mode: {'dry-run' if args.dry_run else 'live'}")
    print()

    if args.once:
        # Single run
        count = process_messages(dry_run=args.dry_run)
        print(f"\n✅ Processed {count} messages")
        sys.exit(0)

    elif args.monitor:
        # Monitor mode
        print(f"Monitoring bus (interval: {args.interval}s)...")
        print("Press Ctrl+C to stop\n")

        try:
            while True:
                count = process_messages(dry_run=args.dry_run)
                if count > 0:
                    print(f"  Processed {count} messages")

                time.sleep(args.interval)

        except KeyboardInterrupt:
            print("\n\nStopping daemon...")
            sys.exit(0)

    else:
        # Default: single run
        count = process_messages(dry_run=args.dry_run)
        print(f"\n✅ Processed {count} messages")


if __name__ == "__main__":
    main()
