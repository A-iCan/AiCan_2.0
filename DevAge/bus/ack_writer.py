#!/usr/bin/env python3
"""
ACK Writer for Zero-Relay Bridge Publisher

Writes acknowledgement messages to the bus after successful directive processing.
Supports both direct bus writes and outbox pattern.

Usage:
  python3 DevAge/bus/ack_writer.py --correlation-id CID-123 --status success --message "Processed"
  python3 DevAge/bus/ack_writer.py --file directive.json --status success
"""
from __future__ import annotations
import argparse
import json
import os
import pathlib
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

# Default paths
BUS_FILE = pathlib.Path(os.getenv("ACK_BUS_FILE", "DevAge/bus/message_bus.jsonl"))
OUTBOX_FILE = pathlib.Path(os.getenv("ACK_OUTBOX_FILE", "DevAge/bus/outbox/ack_outbox.jsonl"))
USE_OUTBOX = os.getenv("ACK_USE_OUTBOX", "false").lower() in ("true", "1", "yes")

def iso_now_z() -> str:
    """Return current UTC timestamp in ISO8601 format with Z suffix"""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def write_ack(
    correlation_id: str,
    status: str,
    message: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    directive: Optional[Dict[str, Any]] = None
) -> None:
    """
    Write an ACK message to the bus or outbox.
    
    Args:
        correlation_id: Correlation ID from the original directive
        status: Status of processing (success, failure, pending, etc.)
        message: Optional human-readable message
        metadata: Optional metadata dictionary
        directive: Original directive envelope (for reference)
    """
    ack_msg = {
        "type": "ACK",
        "correlation_id": correlation_id,
        "status": status,
        "ts": iso_now_z(),
        "source": "ack_writer/v22"
    }
    
    if message:
        ack_msg["message"] = message
    
    if metadata:
        ack_msg["metadata"] = metadata
    
    if directive:
        # Include minimal directive info for traceability
        ack_msg["directive_ref"] = {
            "type": directive.get("type"),
            "nonce": directive.get("nonce"),
            "target_path": directive.get("target_path")
        }
    
    # Choose output location
    target_file = OUTBOX_FILE if USE_OUTBOX else BUS_FILE
    
    # Ensure parent directory exists
    target_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Append to file
    with target_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ack_msg, ensure_ascii=False) + "\n")
    
    print(f"ACK written: {correlation_id} -> {status} (file: {target_file})")

def load_directive(file_path: str) -> Dict[str, Any]:
    """Load directive from JSON file"""
    p = pathlib.Path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"Directive file not found: {file_path}")
    
    content = p.read_text(encoding="utf-8")
    return json.loads(content)

def main() -> int:
    parser = argparse.ArgumentParser(description="Write ACK messages for bridge directives")
    parser.add_argument(
        "--correlation-id",
        help="Correlation ID for the ACK (required unless --file is provided)"
    )
    parser.add_argument(
        "--status",
        required=True,
        choices=["success", "failure", "pending", "processing"],
        help="Processing status"
    )
    parser.add_argument(
        "--message",
        help="Optional human-readable message"
    )
    parser.add_argument(
        "--file",
        help="Path to directive file (extracts correlation_id and includes reference)"
    )
    parser.add_argument(
        "--metadata",
        help="Optional JSON metadata object"
    )
    parser.add_argument(
        "--outbox",
        action="store_true",
        help="Write to outbox instead of bus"
    )
    
    args = parser.parse_args()
    
    # Override USE_OUTBOX if --outbox flag is set
    global USE_OUTBOX
    if args.outbox:
        USE_OUTBOX = True
    
    # Get correlation_id and directive
    correlation_id = args.correlation_id
    directive = None
    
    if args.file:
        try:
            directive = load_directive(args.file)
            correlation_id = directive.get("correlation_id") or correlation_id
        except Exception as e:
            print(f"Error loading directive file: {e}", file=sys.stderr)
            return 1
    
    if not correlation_id:
        print("Error: --correlation-id is required (or provide --file with correlation_id)", file=sys.stderr)
        return 1
    
    # Parse metadata if provided
    metadata = None
    if args.metadata:
        try:
            metadata = json.loads(args.metadata)
        except Exception as e:
            print(f"Error parsing metadata JSON: {e}", file=sys.stderr)
            return 1
    
    # Write the ACK
    try:
        write_ack(
            correlation_id=correlation_id,
            status=args.status,
            message=args.message,
            metadata=metadata,
            directive=directive
        )
        return 0
    except Exception as e:
        print(f"Error writing ACK: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
