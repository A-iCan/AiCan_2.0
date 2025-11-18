"""
P0 Minimal CRM Tool for E1-E4 Lead Tracking (Ultra Audit Cash Sprint)

Usage:
    python3 DevAge/tools/ultra_audit_crm.py add <source> <name> <email>

This appends a JSON line to leads.jsonl in the repository root, which can be
consumed by your existing analytics / MAX agent pipeline.
"""

import json
import sys
import os
import datetime as _dt


LEADS_FILE = os.environ.get("ULTRA_AUDIT_LEADS_FILE", "leads.jsonl")


def add_lead(source: str, name: str, email: str) -> None:
    now = _dt.datetime.now().isoformat()
    record = {
        "ts": now,
        "source": source,
        "name": name,
        "email": email,
        "status": "NEW",
    }
    with open(LEADS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    print(f"[OK] Lead added from {source}: {name} <{email}> @ {now}")
    print(f"[INFO] Stored in: {LEADS_FILE}")


def main(argv: list[str]) -> None:
    if len(argv) >= 2 and argv[1] == "add":
        if len(argv) != 5:
            print("Usage: python3 ultra_audit_crm.py add <source> <name> <email>")
            raise SystemExit(1)
        _, _cmd, source, name, email = argv
        add_lead(source, name, email)
    else:
        print("Usage: python3 ultra_audit_crm.py add <source> <name> <email>")
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv)
