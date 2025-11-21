import json
import os
import tempfile
from pathlib import Path

import importlib


def test_lead_created_writes_cap_event(tmp_path: Path, monkeypatch):
    # Override bus path to a temp file so we don't touch real logs.
    events_path = tmp_path / "events.jsonl"
    monkeypatch.setenv("AICAN_BUS_EVENTS_PATH", str(events_path))

    # Import writer and configure default publisher.
    writer = importlib.import_module("bus.events_mergeproof_writer")
    writer.configure_default_publisher(
        lambda payload: writer.default_publisher(payload, path=str(events_path))
    )

    # Emit a synthetic lead.
    writer.emit_lead_created(
        email="test@example.com",
        repo="A-iCan/AiCan_2.0",
        metadata={"test_case": "test_lead_created_writes_cap_event"},
    )

    assert events_path.exists(), "events.jsonl was not created"

    lines = events_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1, f"expected 1 event, found {len(lines)}"

    envelope = json.loads(lines[0])
    assert envelope["cap"] == "CAP:MERGEPROOF_MONETIZATION"
    assert envelope["event_type"] == "LEAD_CREATED"
    assert envelope["payload"]["email"] == "test@example.com"
    assert envelope["payload"]["repo"] == "A-iCan/AiCan_2.0"

