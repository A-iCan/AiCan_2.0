#!/usr/bin/env python3
import json
import sys
from pathlib import Path

PROJ_ROOT = Path("/Users/nguythe/DevAge")
P1_RECEIPT = PROJ_ROOT / "SESSION_P1.json"
P2_RECEIPT = PROJ_ROOT / "SESSION_P2.json"

def load_receipt(path):
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)

def main():
    p1 = load_receipt(P1_RECEIPT)
    p2 = load_receipt(P2_RECEIPT)

    if not p1 or not p2:
        result = {"status": "FAIL", "reason": "Missing receipts"}
    elif p1.get("proj_root") != p2.get("proj_root"):
        result = {"status": "FAIL", "reason": "PROJ_ROOT mismatch"}
    elif p1.get("pythonpath") != p2.get("pythonpath"):
        result = {"status": "FAIL", "reason": "PYTHONPATH mismatch"}
    elif p1.get("cwd") != p2.get("cwd"):
        result = {"status": "FAIL", "reason": "CWD mismatch"}
    else:
        result = {"status": "PASS", "p1": p1, "p2": p2}

    out_path = PROJ_ROOT / "DIR_SYNC_STATUS.json"
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"DIR_SYNC_STATUS: {result['status']}")
    if result["status"] == "FAIL":
        print(f"Reason: {result['reason']}")
        sys.exit(1)

if __name__ == "__main__":
    main()
