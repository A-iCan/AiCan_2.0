#!/usr/bin/env python3
"""
Bus Message Poster - Atomic JSONL append with schema validation

Usage:
    python3 bus_post.py --from CU --to ALL --priority P0 --type STATUS \\
        --correlation-id "operation-id" --stream coordination \\
        --status ACK --summary "Message acknowledged"
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

# Import atomic write utilities from aican package
try:
    from aican.orchestrator.atomic_bus_writer import atomic_append_message, BusWriteError
    ATOMIC_WRITE_AVAILABLE = True
except ImportError:
    ATOMIC_WRITE_AVAILABLE = False

# Path constants
BUS_PATH = Path(__file__).parent.parent / "message_bus.jsonl"
SCHEMA_PATH = Path(__file__).parent.parent / "schema" / "coordination_message.schema.json"


def load_schema() -> Dict[str, Any]:
    """Load and return the coordination message schema."""
    try:
        with open(SCHEMA_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: Schema not found at {SCHEMA_PATH}", file=sys.stderr)
        return {}


def validate_message(message: Dict[str, Any], schema: Dict[str, Any]) -> bool:
    """
    Basic validation against schema.
    For production, use jsonschema library: jsonschema.validate(message, schema)
    """
    if not schema:
        return True
    
    required_fields = schema.get("required", [])
    for field in required_fields:
        if field not in message:
            print(f"Error: Missing required field '{field}'", file=sys.stderr)
            return False
    
    # Validate enum fields
    properties = schema.get("properties", {})
    for field, value in message.items():
        if field in properties:
            field_schema = properties[field]
            if "enum" in field_schema and value not in field_schema["enum"]:
                print(f"Error: Invalid value '{value}' for field '{field}'. "
                      f"Must be one of {field_schema['enum']}", file=sys.stderr)
                return False
    
    return True


def generate_event_id(agent: str, event_type: str) -> str:
    """Generate a unique event ID following the pattern: agent-event-type-id"""
    timestamp_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{agent.lower()}-{event_type.replace('_', '-').lower()}-{timestamp_id}"


def atomic_append(file_path: Path, message: Dict[str, Any]) -> bool:
    """
    Atomically append a message to the bus with file locking and fsync.

    Uses the atomic_bus_writer module for proper concurrency control.
    Falls back to simple append if atomic writer is not available.

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        if ATOMIC_WRITE_AVAILABLE:
            # Use atomic write with file locking and fsync
            try:
                atomic_append_message(
                    bus_path=file_path,
                    message=message,
                    use_fsync=True,
                    lock_timeout=10.0
                )
                return True
            except BusWriteError as e:
                print(f"Error: Atomic write failed: {e}", file=sys.stderr)
                return False
        else:
            # Fallback to simple O_APPEND (no locking)
            print("Warning: atomic_bus_writer not available, using fallback mode",
                  file=sys.stderr)
            with open(file_path, 'a') as f:
                json.dump(message, f, separators=(',', ':'))
                f.write('\n')
            return True

    except Exception as e:
        print(f"Error: Failed to append to bus: {e}", file=sys.stderr)
        return False


def build_message(args: argparse.Namespace) -> Dict[str, Any]:
    """Build the message dict from CLI arguments."""
    # Base message structure
    message = {
        "from": args.from_agent,
        "to": args.to,
        "priority": args.priority,
        "sop": args.sop,
        "type": args.type,
        "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "correlation_id": args.correlation_id,
        "stream": args.stream,
        "payload": {},
        "event_id": args.event_id or generate_event_id(args.from_agent, args.type)
    }
    
    # Build payload based on message type
    if args.status:
        message["payload"]["status"] = args.status
    
    if args.summary:
        message["payload"]["summary"] = args.summary
    
    if args.event_type:
        message["payload"]["event_type"] = args.event_type
    
    if args.artifact_url:
        message["payload"]["artifact_url"] = args.artifact_url
    
    # Add golden signals if provided
    if args.latency or args.error_rate or args.throughput or args.saturation:
        message["payload"]["golden_signals"] = {
            "latency_p95_ms": args.latency,
            "error_rate_pct": args.error_rate,
            "throughput_per_hour": args.throughput,
            "saturation_cpu_pct": args.saturation
        }
    
    # Add verification if provided
    if args.verify_command:
        message["verification"] = {
            "command": args.verify_command,
            "output": args.verify_output or "",
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "agent_id": args.from_agent
        }
    
    return message


def main():
    parser = argparse.ArgumentParser(
        description="Post a message to the AiDSM coordination bus",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Required fields
    parser.add_argument("--from", dest="from_agent", required=True,
                        choices=["CU", "CC", "CD", "CG", "GG", "GH", "TU"],
                        help="Source agent")
    parser.add_argument("--to", required=True,
                        help="Target agent(s), comma-separated or ALL")
    parser.add_argument("--priority", required=True,
                        choices=["P0", "P1", "P2", "P3"],
                        help="Priority level")
    parser.add_argument("--type", required=True,
                        choices=["STATUS", "COORDINATION", "ASSESSMENT", "TELEMETRY"],
                        help="Message type")
    parser.add_argument("--correlation-id", required=True,
                        help="Correlation ID linking related messages")
    parser.add_argument("--stream", required=True,
                        choices=["coordination", "governance", "monitoring", "telemetry"],
                        help="Message stream")
    
    # Optional fields
    parser.add_argument("--sop", default="v17.2",
                        help="SOP version (default: v17.2)")
    parser.add_argument("--event-id",
                        help="Custom event ID (auto-generated if not provided)")
    
    # Payload fields
    parser.add_argument("--status",
                        choices=["ACK", "IN_PROGRESS", "PENDING_REVIEW", 
                                "CHANGES_REQUESTED", "APPROVED", "COMPLETE", "FAILED"],
                        help="Status for STATUS messages")
    parser.add_argument("--summary",
                        help="Human-readable summary")
    parser.add_argument("--event-type",
                        choices=["TASK_START", "TASK_PROGRESS", "ASSESSMENT_REQUEST",
                                "ASSESSMENT_COMPLETE", "TASK_COMPLETE"],
                        help="Event type for workflow tracking")
    parser.add_argument("--artifact-url",
                        help="GitHub URL (PR, commit, file)")
    
    # Golden signals
    parser.add_argument("--latency", type=float,
                        help="P95 latency in milliseconds")
    parser.add_argument("--error-rate", type=float,
                        help="Error rate percentage")
    parser.add_argument("--throughput", type=float,
                        help="Operations per hour")
    parser.add_argument("--saturation", type=float,
                        help="CPU saturation percentage")
    
    # Verification
    parser.add_argument("--verify-command",
                        help="Shell command executed for verification")
    parser.add_argument("--verify-output",
                        help="Output of verification command")
    
    # Options
    parser.add_argument("--bus-path", type=Path, default=BUS_PATH,
                        help=f"Path to bus file (default: {BUS_PATH})")
    parser.add_argument("--validate", action="store_true", default=True,
                        help="Validate against schema (default: True)")
    parser.add_argument("--no-validate", dest="validate", action="store_false",
                        help="Skip schema validation")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print message without posting")
    
    args = parser.parse_args()
    
    # Build message
    message = build_message(args)
    
    # Validate if requested
    if args.validate:
        schema = load_schema()
        if not validate_message(message, schema):
            sys.exit(1)
    
    # Dry run: print and exit
    if args.dry_run:
        print(json.dumps(message, indent=2))
        return
    
    # Post to bus
    if atomic_append(args.bus_path, message):
        print(f"✅ Posted: {message['event_id']}", file=sys.stderr)
        print(json.dumps(message))
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()

