#!/usr/bin/env python3
"""
C³ Bus Adapter - Clear, Coordinate, Confirm Protocol

Provides integration with the C³ operational bus:
- Read from: message_bus.jsonl
- Write to: bus/outbox/bus_outbox.jsonl (via oboe when available)

Part of AVE v24 C³ Bus integration.
"""

import os
import json
import time
from typing import Iterable, Dict
from adapters.oboe_writer import append_jsonl, read_jsonl

# C³ Bus paths (configurable via environment)
# Fallback to /tmp if /Users is not accessible
def get_bus_path(env_var: str, default_path: str, fallback_path: str):
    """Get bus path with fallback for non-accessible directories"""
    path = os.environ.get(env_var, default_path)
    if not os.path.exists(os.path.dirname(path)) and not os.access("/Users", os.W_OK):
        path = fallback_path
    return path

BUS_IN = get_bus_path("C3_BUS_IN", "/Users/nguythe/DevAge/bus/message_bus.jsonl", "/tmp/aican/bus/message_bus.jsonl")
BUS_OUT = get_bus_path("C3_BUS_OUT", "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl", "/tmp/aican/bus/outbox/bus_outbox.jsonl")


def emit(event_type: str, payload: Dict):
    """
    Emit an event to the C³ Bus outbox.
    
    Uses oboe.edit_file when available for audit trail.
    
    Args:
        event_type: Type of event (e.g., "router.decide", "tool.exec")
        payload: Event payload dictionary
    """
    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event_type": event_type,
        "payload": payload,
        "source": "c3_bus_adapter"
    }
    
    # Ensure outbox directory exists
    os.makedirs(os.path.dirname(BUS_OUT), exist_ok=True)
    
    # Write via oboe adapter
    append_jsonl(BUS_OUT, record)


def read_messages(limit: int = 1000) -> Iterable[Dict]:
    """
    Read messages from the C³ Bus input.
    
    Args:
        limit: Maximum number of messages to read
    
    Returns:
        List of message dictionaries
    """
    return read_jsonl(BUS_IN, limit=limit)


# Example usage
if __name__ == "__main__":
    # Test emit
    emit("test.event", {"message": "C³ Bus test", "status": "ok"})
    print(f"✅ Test event emitted to {BUS_OUT}")
    
    # Test read
    messages = read_messages(limit=5)
    print(f"✅ Read {len(messages)} messages from {BUS_IN}")

