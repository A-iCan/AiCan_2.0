"""
MergeProof bus event writer.

Responsibilities:
- Provide a default publisher bound to AICAN_BUS_EVENTS_PATH (or a default path).
- Emit LEAD_CREATED events for MergeProof monetization.
- Keep failures non-fatal to the API surface.
"""

import json
import os
import sys
from datetime import datetime
from typing import Any, Callable, Dict

DEFAULT_EVENTS_PATH = os.environ.get("AICAN_BUS_EVENTS_PATH", "bus/events.jsonl")

PublisherFn = Callable[[Dict[str, Any]], None]


def _now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def _open_events_file(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return open(path, "a", encoding="utf-8")


def default_publisher(payload: Dict[str, Any], *, path: str = DEFAULT_EVENTS_PATH) -> None:
    """Write one JSONL line to the events bus."""
    envelope = {
        "cap": "CAP:MERGEPROOF_MONETIZATION",
        "event_type": payload.get("event_type", "LEAD_CREATED"),
        "ts": _now_iso(),
        "source": "mergeproof",
        "payload": payload,
    }
    try:
        with _open_events_file(path) as f:
            f.write(json.dumps(envelope, separators=(",", ":")) + "\n")
            f.flush()
    except Exception as exc:  # noqa: BLE001
        # Non-fatal: log to stderr; API must not go down because of telemetry.
        print(f"[WARN] MergeProof bus write failed: {exc}", file=sys.stderr)


_DEFAULT_PUBLISHER: PublisherFn = lambda payload: default_publisher(payload)


def configure_default_publisher(publisher: PublisherFn) -> None:
    """Override the default publisher (used by tests or alternate sinks)."""
    global _DEFAULT_PUBLISHER  # noqa: PLW0603
    _DEFAULT_PUBLISHER = publisher


def emit_lead_created(*, email: str, repo: str, metadata: Dict[str, Any] | None = None) -> None:
    """Emit a LEAD_CREATED event for a MergeProof lead."""
    meta = metadata or {}
    payload = {
        "event_type": "LEAD_CREATED",
        "email": email,
        "repo": repo,
        "metadata": meta,
    }
    _DEFAULT_PUBLISHER(payload)

