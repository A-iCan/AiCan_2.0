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
"""Ultra Audit CRM Helper

Minimal CLI tool for tracking E1-E4 monetization experiments.
Stores leads/opportunities in a JSON file for offline review.

Usage examples:
    python ultra_audit_crm.py add --name "Acme Co" --contact "ops@acme.com" \
        --tier "Pro" --notes "Staging audit complete"

    python ultra_audit_crm.py list --status open

    python ultra_audit_crm.py export --path reports/ultra_audit_leads.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

DATA_PATH = Path(__file__).resolve().parent / "ultra_audit_crm.json"


@dataclass
class LeadRecord:
    name: str
    contact: str
    tier: str
    status: str = "open"
    notes: str = ""
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def update(self, **kwargs) -> None:
        for key, value in kwargs.items():
            if value is None:
                continue
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.utcnow().isoformat()


def load_leads() -> List[LeadRecord]:
    if not DATA_PATH.exists():
        return []
    with DATA_PATH.open() as fh:
        raw = json.load(fh)
    return [LeadRecord(**item) for item in raw]


def save_leads(leads: List[LeadRecord]) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DATA_PATH.open("w") as fh:
        json.dump([asdict(lead) for lead in leads], fh, indent=2)


def add_lead(args: argparse.Namespace) -> None:
    leads = load_leads()
    lead = LeadRecord(
        name=args.name,
        contact=args.contact,
        tier=args.tier,
        status=args.status,
        notes=args.notes or "",
    )
    leads.append(lead)
    save_leads(leads)
    print(f"✅ Added lead for {lead.name} ({lead.tier})")


def list_leads(args: argparse.Namespace) -> None:
    leads = load_leads()
    if args.status:
        leads = [lead for lead in leads if lead.status == args.status]
    if not leads:
        print("No leads found.")
        return
    for lead in leads:
        print(f"- {lead.name} | tier={lead.tier} | status={lead.status} | contact={lead.contact}")


def update_lead(args: argparse.Namespace) -> None:
    leads = load_leads()
    for lead in leads:
        if lead.name.lower() == args.name.lower():
            lead.update(status=args.status, notes=args.notes, tier=args.tier)
            save_leads(leads)
            print(f"✅ Updated {lead.name}")
            break
    else:
        print(f"Lead '{args.name}' not found.")


def export_leads(args: argparse.Namespace) -> None:
    leads = load_leads()
    if not leads:
        print("No leads to export.")
        return
    path = Path(args.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(asdict(leads[0]).keys()))
        writer.writeheader()
        for lead in leads:
            writer.writerow(asdict(lead))
    print(f"✅ Exported {len(leads)} leads to {path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ultra Audit CRM helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new lead")
    add_parser.add_argument("--name", required=True)
    add_parser.add_argument("--contact", required=True)
    add_parser.add_argument("--tier", required=True)
    add_parser.add_argument("--status", default="open")
    add_parser.add_argument("--notes", default="")
    add_parser.set_defaults(func=add_lead)

    list_parser = subparsers.add_parser("list", help="List leads")
    list_parser.add_argument("--status", help="Filter by status")
    list_parser.set_defaults(func=list_leads)

    update_parser = subparsers.add_parser("update", help="Update an existing lead")
    update_parser.add_argument("--name", required=True)
    update_parser.add_argument("--status")
    update_parser.add_argument("--tier")
    update_parser.add_argument("--notes")
    update_parser.set_defaults(func=update_lead)

    export_parser = subparsers.add_parser("export", help="Export leads to CSV")
    export_parser.add_argument("--path", required=True)
    export_parser.set_defaults(func=export_leads)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
