"""
Bus-backed Monetization publisher.

Writes CAP-prefixed monetization events into `bus/events.jsonl` so the
Agent Bus log stays the system of record for MergeProof telemetry.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .monetization_events import MonetizationBusPublisher

DEFAULT_EVENTS_PATH = Path(
    os.getenv("AICAN_BUS_EVENTS_PATH", "bus/events.jsonl")
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass
class BusEventsPublisher(MonetizationBusPublisher):
    """
    Minimal publisher that appends monetization events to `bus/events.jsonl`.
    """

    events_path: Path = DEFAULT_EVENTS_PATH
    capability: str = "mergeproof"
    actor_agent: str = "MergeProofAPI"
    actor_role: str = "monetization_api"
    task_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.events_path = Path(self.events_path)
        self.events_path.parent.mkdir(parents=True, exist_ok=True)

    def publish(self, cap: str, message: Dict[str, Any]) -> None:
        task_identifier = (
            message.get("experiment_id")
            or message.get("lead_id")
            or self.task_id
            or "MERGEPROOF_MONETIZATION"
        )

        record = {
            "event_id": f"mon-{uuid.uuid4().hex}",
            "timestamp_iso": _now_iso(),
            "task_id": task_identifier,
            "capability": self.capability,
            "actor_agent": self.actor_agent,
            "actor_role": self.actor_role,
            "event_type": "monetization_event",
            "cap": cap,
            "details": {
                "payload": message,
            },
        }

        serialized = json.dumps(record, ensure_ascii=False)
        with self.events_path.open("a", encoding="utf-8") as events_file:
            events_file.write(serialized + "\n")

