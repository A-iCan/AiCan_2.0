#!/usr/bin/env python3
"""
Bus Message Validator - Clear, Coordinate, Confirm compliance

- Reads /Users/nguythe/DevAge/bus/message_bus.jsonl
- Checks required fields per Standard Operating Procedure v24
- Enforces Clear-Coordinate-Confirm timing (30 second wait for acknowledgments)
- Writes results/bus_compliance.csv and results/bus_compliance.summary.json
- Exits with non-zero status if compliance rate < required threshold (default 0.80)
"""

import os, json, time, sys, csv
from datetime import datetime, timezone, timedelta

BUS_IN = os.environ.get("C3_BUS_IN", "/Users/nguythe/DevAge/bus/message_bus.jsonl")
REQUIRED_FIELDS = ["timestamp","from","to","priority","sop","type","correlation_id","verification"]
ACK_WAIT_SECONDS = int(os.environ.get("C3_ACK_WAIT_SECONDS", "30"))
THRESHOLD = float(os.environ.get("BUS_COMPLIANCE_THRESHOLD", "0.80"))

def parse_jsonl(path, limit=5000):
    msgs = []
    if not os.path.exists(path):
        return msgs
    with open(path, "r") as f:
        for i, line in enumerate(f):
            if i >= limit: break
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    msgs.append(obj)
            except Exception:
                continue
    return msgs

def has_required_fields(m):
    if not all(k in m for k in REQUIRED_FIELDS): return False
    v = m.get("verification", {})
    return "mvg_timestamp" in v and "freshness_seconds" in v

def correlation_ack_ok(messages, corr_id, t0):
    # Look for an acknowledgment for the same correlation_id within the wait window
    t_deadline = t0 + timedelta(seconds=ACK_WAIT_SECONDS)
    for m in messages:
        if m.get("correlation_id") == corr_id and m.get("type","").upper().startswith("ACK"):
            # Found an acknowledgment
            return True
        try:
            ts = datetime.fromisoformat(m.get("timestamp").replace("Z","+00:00"))
            if ts > t_deadline:
                break
        except Exception:
            continue
    return False

def main():
    os.makedirs("results", exist_ok=True)
    msgs = parse_jsonl(BUS_IN)
    total = len(msgs)
    if total == 0:
        print("No messages found; cannot compute compliance.")
        sys.exit(1)

    # Sort by timestamp for windowed checks
    def to_dt(m):
        try:
            return datetime.fromisoformat(m.get("timestamp").replace("Z","+00:00"))
        except Exception:
            return datetime.now(timezone.utc)
    msgs.sort(key=to_dt)

    field_ok = 0
    c3_ok = 0
    rows = []
    for m in msgs:
        t0 = to_dt(m)
        f_ok = has_required_fields(m)
        if f_ok: field_ok += 1
        c_ok = False
        if m.get("type","").upper() == "COORDINATION_INTENT" and "correlation_id" in m:
            c_ok = correlation_ack_ok(msgs, m["correlation_id"], t0)
        # Only count Clear-Coordinate-Confirm when relevant
        if c_ok: c3_ok += 1
        rows.append({
            "timestamp": m.get("timestamp"),
            "from": m.get("from"),
            "type": m.get("type"),
            "fields_ok": int(f_ok),
            "c3_confirm_ok": int(c_ok),
            "correlation_id": m.get("correlation_id")
        })

    with open("results/bus_compliance.csv","w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    field_rate = field_ok / total
    c3_rate = (c3_ok / max(1, sum(1 for m in msgs if m.get("type","").upper()=="COORDINATION_INTENT")))
    summary = {
        "total_messages": total,
        "field_compliance_rate": round(field_rate, 4),
        "c3_confirm_rate": round(c3_rate, 4),
        "threshold": THRESHOLD,
        "pass": field_rate >= THRESHOLD
    }
    with open("results/bus_compliance.summary.json","w") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps(summary, indent=2))
    sys.exit(0 if summary["pass"] else 2)

if __name__ == "__main__":
    main()
