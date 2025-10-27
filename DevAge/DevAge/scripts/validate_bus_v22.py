#!/usr/bin/env python3
import json, sys, os, pathlib
from jsonschema import validate, ValidationError

BUS = pathlib.Path("DevAge/bus/message_bus.jsonl")
SCHEMA = pathlib.Path("DevAge/bus/schema/coordination_message.schema.json")
MAX_LINES = int(os.getenv("BUS_VALIDATE_MAX_LINES", "200"))

def iter_tail_lines(p: pathlib.Path, n: int):
    buf = []
    if not p.exists():
        return buf
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            buf.append(line)
            if len(buf) > n:
                buf.pop(0)
    return buf

if not BUS.exists():
    print("No bus file found; passing with notice.")
    sys.exit(0)
if not SCHEMA.exists():
    print("No schema found; passing with notice.")
    sys.exit(0)

schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
lines = iter_tail_lines(BUS, MAX_LINES)
checked = 0
errors = []

for i, raw in enumerate(lines[-MAX_LINES:], 1):
    raw = raw.strip()
    if not raw:
        continue
    try:
        obj = json.loads(raw)
    except Exception:
        # Skip non-JSON / legacy noise
        continue
    sop = str(obj.get("sop", ""))
    if not sop or sop < "v22.0":
        continue
    if obj.get("type") not in {"STATUS", "COORDINATION", "ASSESSMENT"}:
        continue
    try:
        validate(instance=obj, schema=schema)
        checked += 1
    except ValidationError as ve:
        errors.append(f"Line {i}: {ve.message}")

if errors:
    print("Schema validation errors (scoped to v22):")
    print("\n".join(errors))
    sys.exit(1)

print(f"Validated {checked} v22 message(s) successfully.")
sys.exit(0)

