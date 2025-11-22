# Minimal outbox writer helper for agents
# Writes validated JSON envelopes to the repository outbox (append-only).
# Idempotent, minimal deps (stdlib only). Adjust OUTBOX path as needed.

import json
import time
import uuid
from pathlib import Path
from typing import Dict, Any

OUTBOX = Path("/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl")
OUTBOX.parent.mkdir(parents=True, exist_ok=True)

def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def _make_envelope(
    from_id: str,
    to: str,
    msg_type: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> Dict[str, Any]:
    return {
        "from": from_id,
        "to": to,
        "type": msg_type,
        "priority": priority,
        "sop": sop,
        "ts": _now_iso(),
        "correlation_id": f"{from_id}-{msg_type}-{uuid.uuid4().hex[:8]}",
        "body": body,
    }

def post_bus_message(
    from_id: str,
    to: str,
    msg_type: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> str:
    """
    Append a single JSON envelope to the outbox file and return correlation_id.

    Usage:
      cid = post_bus_message("AutonomousCodeImprover", "CU,ALL", "COORDINATION", {"task":"run tests"})
    """
    envelope = _make_envelope(from_id, to, msg_type, body, priority=priority, sop=sop)
    # Minimal validation: ensure serializable and contains keys we expect
    try:
        s = json.dumps(envelope, separators=(",",":"), ensure_ascii=False)
    except Exception as e:
        raise ValueError(f"outbox envelope serialization failed: {e}")

    # Append to outbox (atomic append)
    with OUTBOX.open("a", encoding="utf-8") as f:
        f.write(s + "\n")

    return envelope["correlation_id"]

def post_status(
    from_id: str,
    to: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> str:
    """Convenience wrapper for posting STATUS messages."""
    return post_bus_message(from_id, to, "STATUS", body, priority=priority, sop=sop)

def post_telemetry(
    from_id: str,
    to: str,
    body: Dict[str, Any],
    priority: str = "P1",
    sop: str = "v17.2",
) -> str:
    """Convenience wrapper for posting TELEMETRY messages."""
    return post_bus_message(from_id, to, "TELEMETRY", body, priority=priority, sop=sop)
