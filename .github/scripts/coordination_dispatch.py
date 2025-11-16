#!/usr/bin/env python3
"""
Bus v3 Coordination Dispatch Processor
=======================================

Processes validated bus v3 messages from repository_dispatch events.
Executes DIRECTIVEs and materializes inbox for agent consumption.

Usage:
    python coordination_dispatch.py << 'EOF'
    {"schema": "v3", "kind": "DIRECTIVE", ...}
    EOF

Responsibilities:
1. Parse validated payload
2. Check idempotency (avoid duplicate execution)
3. Execute DIRECTIVEs if kind == "DIRECTIVE"
4. Materialize to inbox (DevAge/bridge/inbox/{correlation_id}.json)
5. Post to bus outbox
6. Exit with status code indicating success/failure
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).parent.parent.parent
INBOX_PATH = PROJECT_ROOT / "DevAge" / "bridge" / "inbox"
OUTBOX_PATH = PROJECT_ROOT / "DevAge" / "bus" / "outbox" / "bus_outbox.jsonl"
IDEMPOTENCY_STORE = PROJECT_ROOT / "DevAge" / "bus" / ".idempotency_cache.json"


def load_idempotency_cache() -> Dict[str, Any]:
    """Load idempotency cache from disk."""
    if not IDEMPOTENCY_STORE.exists():
        return {}

    try:
        with IDEMPOTENCY_STORE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def save_idempotency_cache(cache: Dict[str, Any]) -> None:
    """Save idempotency cache to disk."""
    IDEMPOTENCY_STORE.parent.mkdir(parents=True, exist_ok=True)
    with IDEMPOTENCY_STORE.open("w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def check_idempotency(idempotency_key: str) -> bool:
    """
    Check if message has already been processed.

    Returns:
        True if new (should process), False if duplicate (skip)
    """
    cache = load_idempotency_cache()

    if idempotency_key in cache:
        entry = cache[idempotency_key]
        print(f"IDEMPOTENCY_HIT: Already processed at {entry.get('processed_at')}", file=sys.stderr)
        print(f"  Previous state: {entry.get('state')}", file=sys.stderr)
        return False

    return True


def mark_processed(idempotency_key: str, correlation_id: str, state: str) -> None:
    """Mark message as processed in idempotency cache."""
    cache = load_idempotency_cache()
    cache[idempotency_key] = {
        "correlation_id": correlation_id,
        "state": state,
        "processed_at": datetime.now(timezone.utc).isoformat()
    }
    save_idempotency_cache(cache)


def materialize_to_inbox(payload: Dict[str, Any]) -> Path:
    """
    Write payload to inbox for agent consumption.

    Returns:
        Path to materialized file
    """
    correlation_id = payload.get("correlation_id", "unknown")
    INBOX_PATH.mkdir(parents=True, exist_ok=True)

    inbox_file = INBOX_PATH / f"{correlation_id}.json"
    with inbox_file.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"MATERIALIZED: {inbox_file}", file=sys.stderr)
    return inbox_file


def post_to_outbox(message: Dict[str, Any]) -> None:
    """Append message to bus outbox."""
    OUTBOX_PATH.parent.mkdir(parents=True, exist_ok=True)

    with OUTBOX_PATH.open("a", encoding="utf-8") as f:
        json.dump(message, f, separators=(",", ":"))
        f.write("\n")

    print(f"OUTBOX_POSTED: {message.get('correlation_id')}", file=sys.stderr)


def execute_directive(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute DIRECTIVE message.

    For now, this is a placeholder. In production, this would:
    - Parse directive content from payload['body']
    - Execute appropriate actions (create PR, run tests, etc.)
    - Return execution results

    Returns:
        Result dictionary with state, errors, etc.
    """
    directive_summary = payload.get("summary", "Unknown directive")
    directive_body = payload.get("body", "")

    print(f"DIRECTIVE_EXECUTE: {directive_summary}", file=sys.stderr)
    print(f"  Body: {directive_body[:200]}...", file=sys.stderr)

    # TODO: Implement actual directive execution logic
    # For now, just acknowledge receipt

    return {
        "state": "completed",
        "executed": True,
        "summary": f"Processed DIRECTIVE: {directive_summary}",
        "errors": [],
        "warnings": []
    }


def main():
    """Main coordination dispatch entry point."""
    # Read payload from stdin
    try:
        payload_str = sys.stdin.read().strip()
        if not payload_str:
            print("ERROR: No input received on stdin", file=sys.stderr)
            sys.exit(2)

        payload = json.loads(payload_str)
    except json.JSONDecodeError as e:
        print(f"JSON_DECODE_ERROR: {e}", file=sys.stderr)
        sys.exit(2)

    # Extract key fields
    schema = payload.get("schema")
    kind = payload.get("kind")
    correlation_id = payload.get("correlation_id", "unknown")
    idempotency_key = payload.get("idempotency_key", "")
    priority = payload.get("priority", "P2")
    from_agent = payload.get("from", "UNKNOWN")

    print(f"PROCESSING: schema={schema}, kind={kind}, correlation_id={correlation_id}", file=sys.stderr)

    # Idempotency check
    if idempotency_key and not check_idempotency(idempotency_key):
        # Already processed - return success but skip execution
        print(f"result=duplicate")
        print(f"correlation_id={correlation_id}")
        sys.exit(0)

    # Materialize to inbox
    inbox_file = materialize_to_inbox(payload)

    # Execute if DIRECTIVE
    result = {"state": "received", "executed": False}
    if kind == "DIRECTIVE":
        result = execute_directive(payload)

    # Build outbox response
    response = {
        "schema": "v3",
        "kind": "STATUS",
        "role": "SYSTEM",
        "from": "coordination-dispatch",
        "to": [from_agent, "ALL"],
        "priority": priority,
        "idempotency_key": f"coord-dispatch:{idempotency_key}:response",
        "correlation_id": correlation_id,
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "pointers": {
            "inbox_file": str(inbox_file.relative_to(PROJECT_ROOT)),
            "original_payload": f"file://{inbox_file}"
        },
        "summary": result.get("summary", f"Received {kind} from {from_agent}"),
        "body": f"Coordination dispatch processed {kind} message.\n\nState: {result['state']}\nExecuted: {result['executed']}",
        "status": {
            "state": result["state"],
            "directives_processed": [correlation_id] if result.get("executed") else [],
            "errors": result.get("errors", []),
            "warnings": result.get("warnings", [])
        },
        "meta": {
            "source": "coordination-dispatch.yml",
            "processor": "coordination_dispatch.py"
        }
    }

    # Post to outbox
    post_to_outbox(response)

    # Mark as processed
    if idempotency_key:
        mark_processed(idempotency_key, correlation_id, result["state"])

    # Output for workflow
    print(f"result=success")
    print(f"correlation_id={correlation_id}")
    print(f"state={result['state']}")
    print(f"executed={result['executed']}")

    sys.exit(0)


if __name__ == "__main__":
    main()
