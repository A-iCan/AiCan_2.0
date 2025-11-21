import json

from aican.monetization.bus_event_publisher import BusEventsPublisher
from aican.monetization import monetization_events


def test_emit_lead_created_appends_cap_event(tmp_path):
    events_path = tmp_path / "events.jsonl"
    publisher = BusEventsPublisher(
        events_path=events_path,
        actor_agent="pytest",
        actor_role="unit_test",
    )
    monetization_events.configure_default_publisher(publisher)

    try:
        payload = monetization_events.emit_lead_created(
            lead_id="lead_test",
            user_id="test@example.com",
            account_id="Example Corp",
            experiment_id="mergeproof_lead_capture",
            properties={"role": "CTO"},
        )
    finally:
        monetization_events.configure_default_publisher(None)

    assert events_path.exists(), "Bus events file should be created on emit"
    lines = events_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1

    record = json.loads(lines[0])
    assert record["event_type"] == "monetization_event"
    assert record["cap"] == payload["cap"]
    assert record["details"]["payload"]["lead_id"] == "lead_test"
    assert record["details"]["payload"]["user_id"] == "test@example.com"

