#!/usr/bin/env python3
"""
Outbox Writer Helper

Helper module for server-side agents to write to local outbox.
Messages are bridged to message bus by the bridge daemon.

Usage:
    from outbox_writer import write_to_outbox
    
    write_to_outbox({
        'from': 'CG',
        'to': 'ALL',
        'type': 'STATUS',
        'correlation_id': 'task-123',
        'payload': {'status': 'COMPLETE'}
    })

Correlation: zero-relay-comms-20251026
SOP: v14.0
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

# Default outbox path (can be overridden via environment)
DEFAULT_OUTBOX_PATH = Path.home() / "DevAge" / "bus" / "outbox" / "bus_outbox.jsonl"
OUTBOX_PATH = Path(os.getenv('AICAN_OUTBOX_PATH', str(DEFAULT_OUTBOX_PATH)))


def generate_event_id(agent: str, event_type: str) -> str:
    """Generate a unique event ID."""
    timestamp_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")[:-3]
    return f"{agent.lower()}-{event_type.replace('_', '-').lower()}-{timestamp_id}"


def validate_message(message: Dict[str, Any]) -> tuple[bool, Optional[str]]:
    """
    Validate message structure.
    
    Returns:
        (is_valid, error_message)
    """
    required_fields = ['from', 'to', 'type', 'correlation_id']
    
    for field in required_fields:
        if field not in message:
            return False, f"Missing required field: {field}"
    
    # Validate enum fields
    valid_types = ['STATUS', 'COORDINATION', 'ASSESSMENT', 'TELEMETRY']
    if message['type'] not in valid_types:
        return False, f"Invalid type: {message['type']}. Must be one of {valid_types}"
    
    valid_priorities = ['P0', 'P1', 'P2', 'P3']
    if 'priority' in message and message['priority'] not in valid_priorities:
        return False, f"Invalid priority: {message['priority']}. Must be one of {valid_priorities}"
    
    return True, None


def atomic_append(file_path: Path, message: Dict[str, Any]) -> bool:
    """
    Atomically append message to outbox.
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Atomic append using O_APPEND flag
        with open(file_path, 'a') as f:
            json.dump(message, f, separators=(',', ':'))
            f.write('\n')
        
        return True
    except Exception as e:
        print(f"Error: Failed to append to outbox: {e}", file=sys.stderr)
        return False


def write_to_outbox(
    message: Dict[str, Any],
    outbox_path: Optional[Path] = None,
    validate: bool = True
) -> bool:
    """
    Write a message to the outbox.
    
    Args:
        message: Message dict with required fields (from, to, type, correlation_id, payload)
        outbox_path: Custom outbox path (optional, uses default if not provided)
        validate: Whether to validate message structure (default: True)
    
    Returns:
        True if successful, False otherwise
    
    Example:
        write_to_outbox({
            'from': 'CG',
            'to': 'ALL',
            'priority': 'P1',
            'type': 'STATUS',
            'correlation_id': 'task-123',
            'stream': 'coordination',
            'payload': {
                'status': 'COMPLETE',
                'summary': 'Task completed successfully'
            }
        })
    """
    target_path = outbox_path or OUTBOX_PATH
    
    # Add required fields if not present
    if 'ts' not in message:
        message['ts'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    
    if 'event_id' not in message:
        message['event_id'] = generate_event_id(
            message.get('from', 'unknown'),
            message.get('type', 'unknown')
        )
    
    if 'sop' not in message:
        message['sop'] = 'v14.0'
    
    if 'priority' not in message:
        message['priority'] = 'P2'
    
    if 'stream' not in message:
        message['stream'] = 'coordination'
    
    # Validate message
    if validate:
        is_valid, error = validate_message(message)
        if not is_valid:
            print(f"Error: Message validation failed: {error}", file=sys.stderr)
            return False
    
    # Write to outbox
    success = atomic_append(target_path, message)
    
    if success:
        print(f"✅ Written to outbox: {message['event_id']}", file=sys.stderr)
    
    return success


def write_status(
    from_agent: str,
    status: str,
    correlation_id: str,
    summary: str = '',
    to: str = 'ALL',
    priority: str = 'P2',
    outbox_path: Optional[Path] = None,
    **kwargs
) -> bool:
    """
    Convenience function to write a STATUS message.
    
    Args:
        from_agent: Source agent ID (CG, GG, CC, CD, etc.)
        status: Status value (ACK, IN_PROGRESS, COMPLETE, FAILED, etc.)
        correlation_id: Correlation ID linking related messages
        summary: Human-readable summary (optional)
        to: Target agent(s) (default: ALL)
        priority: Priority level (default: P2)
        outbox_path: Custom outbox path (optional)
        **kwargs: Additional payload fields
    
    Returns:
        True if successful, False otherwise
    """
    message = {
        'from': from_agent,
        'to': to,
        'priority': priority,
        'type': 'STATUS',
        'correlation_id': correlation_id,
        'stream': 'coordination',
        'payload': {
            'status': status,
            **kwargs
        }
    }
    
    if summary:
        message['payload']['summary'] = summary
    
    return write_to_outbox(message, outbox_path=outbox_path)


def write_coordination(
    from_agent: str,
    correlation_id: str,
    summary: str,
    to: str = 'ALL',
    priority: str = 'P1',
    outbox_path: Optional[Path] = None,
    **kwargs
) -> bool:
    """
    Convenience function to write a COORDINATION message.
    
    Args:
        from_agent: Source agent ID
        correlation_id: Correlation ID
        summary: Human-readable summary
        to: Target agent(s) (default: ALL)
        priority: Priority level (default: P1)
        outbox_path: Custom outbox path (optional)
        **kwargs: Additional payload fields
    
    Returns:
        True if successful, False otherwise
    """
    message = {
        'from': from_agent,
        'to': to,
        'priority': priority,
        'type': 'COORDINATION',
        'correlation_id': correlation_id,
        'stream': 'coordination',
        'payload': {
            'summary': summary,
            **kwargs
        }
    }
    
    return write_to_outbox(message, outbox_path=outbox_path)


# Example usage
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Write message to outbox')
    parser.add_argument('--from', dest='from_agent', required=True,
                       help='Source agent (CG, GG, CC, CD, etc.)')
    parser.add_argument('--to', default='ALL', help='Target agent(s)')
    parser.add_argument('--type', required=True,
                       choices=['STATUS', 'COORDINATION', 'ASSESSMENT', 'TELEMETRY'],
                       help='Message type')
    parser.add_argument('--correlation-id', required=True,
                       help='Correlation ID')
    parser.add_argument('--status', help='Status value (for STATUS messages)')
    parser.add_argument('--summary', help='Summary text')
    parser.add_argument('--priority', default='P2',
                       choices=['P0', 'P1', 'P2', 'P3'],
                       help='Priority level')
    parser.add_argument('--payload-json', help='Additional payload as JSON')
    
    args = parser.parse_args()
    
    payload = {}
    if args.status:
        payload['status'] = args.status
    if args.summary:
        payload['summary'] = args.summary
    if args.payload_json:
        payload.update(json.loads(args.payload_json))
    
    message = {
        'from': args.from_agent,
        'to': args.to,
        'type': args.type,
        'priority': args.priority,
        'correlation_id': args.correlation_id,
        'stream': 'coordination',
        'payload': payload
    }
    
    success = write_to_outbox(message)
    sys.exit(0 if success else 1)
