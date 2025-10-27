#!/usr/bin/env python3
"""Create immutable outcome lock from experiment results."""
import json
import os
import sys
import time
import pathlib
from jsonschema import validate, ValidationError

def main():
    ol_dir = pathlib.Path("DevAge/outcome_locks")
    ol_dir.mkdir(parents=True, exist_ok=True)
    
    schema_path = pathlib.Path("DevAge/schemas/outcome_lock.schema.json")
    if not schema_path.exists():
        print(f"Error: Schema not found: {schema_path}")
        sys.exit(1)
    
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    
    payload = {
        "id": os.getenv("EXP_ID", "unknown"),
        "correlation_id": os.getenv("CORRELATION_ID", "missing"),
        "sop": os.getenv("SOP", "v22.0"),
        "started_at": os.getenv("STARTED_AT", now),
        "finished_at": now,
        "hypothesis": os.getenv("HYPOTHESIS", ""),
        "decision": os.getenv("DECISION", "OMIT"),
        "result": os.getenv("RESULT", "INCOMPLETE"),
        "metrics": json.loads(os.getenv("METRICS", "{}")),
        "evidence": json.loads(os.getenv("EVIDENCE", "[]")),
        "notes": os.getenv("NOTES", "")
    }
    
    try:
        validate(payload, schema)
    except ValidationError as e:
        print(f"❌ Invalid outcome lock: {e.message}")
        sys.exit(1)
    
    filename = f"EXP_{payload['id']}_{payload['correlation_id']}_{now}.json"
    out_path = ol_dir / filename
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    
    print(f"✅ Outcome lock created: {out_path}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
