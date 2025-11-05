#!/usr/bin/env python3
# file: scripts/validate_bus_messages.py
import json, sys, re

REQUIRED_FIELDS = [
    "from", "to", "priority", "sop", "type", "correlation_id", "verification"
]
PRIORITIES = {"P0", "P1", "P2"}  # semantic priority is acceptable here
SOP_PATTERN = re.compile(r"^v\d+\.\d+$")

def check(msg, i):
    errors = []
    if not isinstance(msg, dict):
        return ["message must be a JSON object, not array or primitive"]
    for f in REQUIRED_FIELDS:
        if f not in msg:
            errors.append(f"missing field: {f}")
    if "priority" in msg and msg["priority"] not in PRIORITIES:
        errors.append("priority must be one of P0, P1, P2")
    if "sop" in msg and not SOP_PATTERN.match(str(msg["sop"])):
        errors.append("sop must look like v24.1")
    v = msg.get("verification", {})
    for vf in ["mvg_timestamp", "freshness_seconds"]:
        if vf not in v:
            errors.append(f"verification missing: {vf}")
    return errors

def main(path):
    bad = 0
    with open(path, "r") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"[{i}] invalid json: {e}", file=sys.stderr); bad += 1; continue
            errs = check(msg, i)
            if errs:
                bad += 1
                print(f"[{i}] {'; '.join(errs)}", file=sys.stderr)
    if bad:
        print(f"FAILED: {bad} invalid envelope(s).", file=sys.stderr); sys.exit(1)
    print("OK: all envelopes valid.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: validate_bus_messages.py /path/to/message_bus.jsonl"); sys.exit(2)
    main(sys.argv[1])
