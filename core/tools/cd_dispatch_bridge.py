#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timezone

# Directory paths
COORD = Path.home() / "DevAge/s23g/coordination"
COORD.mkdir(parents=True, exist_ok=True)

def send_action(action: str, args: dict):
    """Write a coordination JSON to CC side."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    fname = f"CD_TO_CC_{action}_{timestamp}.json"
    data = {
        "action": action,
        "args": args,
        "meta": {
            "sent_at": datetime.now(timezone.utc).isoformat() + 'Z',
            "cd_role": "coordinator",
            "schema_version": "v1",
            "protocol": "safe_dispatch"
        }
    }
    fpath = COORD / fname
    # Atomic write pattern
    tmp = fpath.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.rename(fpath)
    print(f"✅ Dispatched {action} → {fpath}")
    return str(fpath)

def validate_coordination_dir():
    """Check for non-JSON files and report."""
    non_json = list(COORD.glob("*"))
    non_json = [f for f in non_json if f.suffix != '.json']
    if non_json:
        print(f"⚠️  Found {len(non_json)} non-JSON files in coordination/")
        for f in non_json[:5]:
            print(f"  - {f.name}")
    return len(non_json)

if __name__ == "__main__":
    # Validate coordination directory first
    non_json_count = validate_coordination_dir()
    
    # Example: dispatch a TAA bootstrap command
    exp_id = f"TAA_V2_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    result = send_action("bootstrap_taa_v2", {
        "experiment_id": exp_id,
        "target": "H0M_COORDINATION_CLEANUP",
        "threshold": 80
    })
    print(f"\n📋 Coordination file created: {result}")
    print(f"Non-JSON files in coordination/: {non_json_count}")
