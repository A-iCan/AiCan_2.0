#!/usr/bin/env python3
"""
Bridge Agent Bus events into the Team Bus (message_bus.jsonl).

Usage examples:
    python3 scripts/mergeproof/bridge_agent_bus_event.py --event-id evt-123
    python3 scripts/mergeproof/bridge_agent_bus_event.py --post

The script locates an event inside bus/events.jsonl, converts it into the
Team Bus JSON schema, and optionally appends it to /Users/nguythe/DevAge/bus/message_bus.jsonl
using the standard append script.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EVENTS_FILE = REPO_ROOT / "bus" / "events.jsonl"
DEFAULT_BUS_FILE = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
BUS_APPEND_SCRIPT = Path("/Users/nguythe/DevAge/bus/cc_bus_append.sh")


def load_events(events_file: Path) -> List[Dict[str, Any]]:
    if not events_file.exists():
        raise FileNotFoundError(f"Agent Bus events file not found: {events_file}")

    events: List[Dict[str, Any]] = []
    with events_file.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    if not events:
        raise ValueError(f"No events found in {events_file}")
    return events


def find_event(events: List[Dict[str, Any]], event_id: str | None) -> Dict[str, Any]:
    if event_id:
        for event in events:
            if event.get("event_id") == event_id:
                return event
        raise ValueError(f"Event ID {event_id} not found in events file")
    return events[-1]


def build_bus_message(
    *,
    event: Dict[str, Any],
    sender: str,
    targets: List[str],
    priority: str,
    sop: str,
    message_type: str,
    stream: str,
) -> Dict[str, Any]:
    timestamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    payload = {
        "task_id": event.get("task_id"),
        "capability": event.get("capability"),
        "event_type": event.get("event_type"),
        "details": event.get("details", {}),
        "agent_bus_event_id": event.get("event_id"),
        "agent_bus_timestamp": event.get("timestamp_iso"),
    }
    message = {
        "from": sender,
        "to": targets,
        "priority": priority,
        "sop": sop,
        "type": message_type,
        "ts": timestamp,
        "correlation_id": event.get("event_id", f"{sender.lower()}-agent-bus-bridge"),
        "stream": stream,
        "payload": payload,
    }
    return message


def append_to_bus(message_json: str, bus_file: Path) -> None:
    if not BUS_APPEND_SCRIPT.exists():
        raise FileNotFoundError(f"Bus append script not found: {BUS_APPEND_SCRIPT}")
    subprocess.run(
        [str(BUS_APPEND_SCRIPT), message_json],
        check=True,
        cwd=str(bus_file.parent.parent),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bridge Agent Bus events to message_bus.jsonl")
    parser.add_argument("--event-id", help="Specific event_id from bus/events.jsonl (default: latest event)")
    parser.add_argument(
        "--events-file",
        type=Path,
        default=DEFAULT_EVENTS_FILE,
        help=f"Path to Agent Bus events file (default: {DEFAULT_EVENTS_FILE})",
    )
    parser.add_argument(
        "--bus-file",
        type=Path,
        default=DEFAULT_BUS_FILE,
        help=f"Path to Team Bus message_bus.jsonl (default: {DEFAULT_BUS_FILE})",
    )
    parser.add_argument("--sender", default="CU3", help="Sender field for Team Bus message (default: CU3)")
    parser.add_argument(
        "--targets",
        default="GG,CU,ALL",
        help="Comma-separated recipients for the Team Bus message (default: GG,CU,ALL)",
    )
    parser.add_argument("--priority", default="P1", help="Priority for Team Bus message (default: P1)")
    parser.add_argument("--sop", default="AiDP-SOP v25.2", help="SOP reference string (default: AiDP-SOP v25.2)")
    parser.add_argument(
        "--message-type",
        default="STATUS/BRIDGE",
        help="Team Bus message type (default: STATUS/BRIDGE)",
    )
    parser.add_argument(
        "--stream",
        default="agent_bus_bridge",
        help="Team Bus stream identifier (default: agent_bus_bridge)",
    )
    parser.add_argument(
        "--post",
        action="store_true",
        help="If set, append the bridged message directly to message_bus.jsonl",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        events = load_events(args.events_file)
        event = find_event(events, args.event_id)
        message = build_bus_message(
            event=event,
            sender=args.sender,
            targets=[target.strip() for target in args.targets.split(",") if target.strip()],
            priority=args.priority,
            sop=args.sop,
            message_type=args.message_type,
            stream=args.stream,
        )
        message_json = json.dumps(message)

        if args.post:
            append_to_bus(message_json, args.bus_file)
        else:
            sys.stdout.write(message_json + "\n")

        return 0
    except Exception as exc:  # pylint: disable=broad-except
        sys.stderr.write(f"[bridge_agent_bus_event] ERROR: {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())



