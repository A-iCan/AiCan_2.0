"""
CloudEvents Mapping for BUS v3 Messages

Role (CU1): Provide a formal mapping from AiCan BUS v3 records to CloudEvents v1
so that Eventarc/EventBridge integration can be implemented without changing the
underlying bus protocol.

CloudEvents v1 core attributes:
    - id:          Unique event identifier
    - source:      URI-reference identifying the event producer
    - type:        Type of occurrence (e.g. "aican.bus.status")
    - specversion: "1.0"
    - subject:     (optional) subject within the source context
    - time:        RFC3339 timestamp
    - datacontenttype: e.g. "application/json"
    - data:        Event payload

BUS v3 relevant fields (as seen in GG/CG directives):
    - schema:        usually "v3"
    - kind:          e.g. "STATUS", "DIRECTIVE"
    - from:          logical producer identifier ("CU1", "GG", "CG", etc.)
    - to:            target(s)
    - priority:      P0/P1/P2...
    - correlation_id: used for end-to-end tracing
    - ts:            ISO timestamp (UTC)
    - stream:        logical stream (e.g., "issue_525", "pipeline")
    - event_id:      optional event id
    - idempotency_key: optional unique key for retries
    - payload/body:  main content
"""
from __future__ import annotations

from typing import Any, Dict


def _ensure_str(value: Any) -> str:
    return "" if value is None else str(value)


def bus_v3_to_cloudevent(bus_msg: Dict[str, Any]) -> Dict[str, Any]:
    """
    Map a BUS v3 message into a CloudEvents v1-style dict.

    This function is deliberately conservative: it does not attempt to guess URLs
    beyond simple source naming, and it keeps the original BUS message in
    `data["bus_v3"]` for round-trip debugging.

    Mapping (current CU1 convention):
        - specversion: "1.0"
        - id:          event_id or idempotency_key or correlation_id
        - source:      "urn:aican:bus:{from}"
        - type:        "aican.bus.{kind.lower()}"  (e.g., aican.bus.status)
        - subject:     correlation_id
        - time:        ts
        - datacontenttype: "application/json"
        - data:        {
                           "schema":  schema,
                           "priority": priority,
                           "to":       to,
                           "stream":   stream,
                           "payload":  payload/body,
                           "raw":      original_message
                       }
    """
    schema = bus_msg.get("schema", "v3")
    kind = _ensure_str(bus_msg.get("kind") or bus_msg.get("type") or "UNKNOWN")
    frm = _ensure_str(bus_msg.get("from") or "unknown")
    correlation_id = _ensure_str(bus_msg.get("correlation_id") or "")
    ts = _ensure_str(bus_msg.get("ts") or "")
    event_id = _ensure_str(
        bus_msg.get("event_id")
        or bus_msg.get("idempotency_key")
        or bus_msg.get("correlation_id")
        or ""
    )

    # CloudEvents core fields
    evt: Dict[str, Any] = {
        "specversion": "1.0",
        "id": event_id,
        "source": f"urn:aican:bus:{frm}",
        "type": f"aican.bus.{kind.lower()}",
        "subject": correlation_id,
        "time": ts,
        "datacontenttype": "application/json",
        "data": {
            "schema": schema,
            "priority": bus_msg.get("priority"),
            "to": bus_msg.get("to"),
            "stream": bus_msg.get("stream"),
            "payload": bus_msg.get("payload") or bus_msg.get("body"),
            "raw": bus_msg,
        },
    }

    return evt


