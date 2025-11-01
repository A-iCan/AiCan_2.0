#!/usr/bin/env python3
"""
Local agent loop (writes to outbox file)
- Periodically generates a directive and appends to the local outbox JSONL.
- The bridge_daemon will pick these up and bridge them to message_bus.jsonl.
- Configure file paths to match your repo host layout.
"""
import json
import os
import time
import uuid

OUTBOX = os.environ.get("OUTBOX_PATH", "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl")
SLEEP = int(os.environ.get("AGENT_LOOP_SLEEP", "60"))

AGENT_ID = os.environ.get("AGENT_ID", "AutonomousCodeImprover")


def post_directive():
    d = {
        "correlation_id": f"{AGENT_ID}-{uuid.uuid4().hex[:8]}",
        "from": AGENT_ID,
        "to": ["CU", "CC"],
        "type": "DIRECTIVE",
        "summary": "local-agent-auto",
        "meta": {"confidence": 0.9},
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    os.makedirs(os.path.dirname(OUTBOX), exist_ok=True)
    with open(OUTBOX, "a", encoding="utf-8") as f:
        f.write(json.dumps(d, separators=(",", ":")) + "\n")
    print("posted to outbox:", d["correlation_id"])


if __name__ == "__main__":
    while True:
        try:
            post_directive()
        except Exception as e:
            print("agent loop error:", e)
        time.sleep(SLEEP)
