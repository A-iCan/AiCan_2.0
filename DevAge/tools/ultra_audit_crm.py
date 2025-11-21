#!/usr/bin/env python3
"""
Ultra Audit CRM Tool
Minimal leads/deals pipeline for tracking E1-E4 experiment outcomes.

Usage:
    # Add a new lead
    python tools/ultra_audit_crm.py add --source "HN" --name "John Doe" --email "john@example.com" --status "NEW"
    
    # List all leads
    python tools/ultra_audit_crm.py list
    
    # Update lead status
    python tools/ultra_audit_crm.py update --id <lead_id> --status "QUALIFIED"
    
    # Generate follow-up email for qualified leads
    python tools/ultra_audit_crm.py followup --id <lead_id>
    
    # Generate summary report
    python tools/ultra_audit_crm.py report
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Configuration
DEVAGE_ROOT = Path(os.environ.get("DEVAGE_ROOT", Path(__file__).resolve().parents[1]))
CRM_FILE = DEVAGE_ROOT / "monetization" / "_generated" / "ultra_audit_leads.jsonl"

# Lead statuses
VALID_STATUSES = ["NEW", "CONTACTED", "QUALIFIED", "PROPOSAL_SENT", "NEGOTIATING", "WON", "LOST", "NURTURE"]

def load_leads() -> List[Dict]:
    """Load all leads from JSONL file."""
    if not CRM_FILE.exists():
        return []
    
    leads = []
    with open(CRM_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    leads.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return leads

def save_leads(leads: List[Dict]) -> None:
    """Save leads to JSONL file."""
    CRM_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CRM_FILE, 'w', encoding='utf-8') as f:
        for lead in leads:
            f.write(json.dumps(lead) + '\n')

def generate_lead_id() -> str:
    """Generate a unique lead ID."""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"lead_{timestamp}"

def add_lead(source: str, name: str, email: str, status: str = "NEW", notes: str = "") -> Dict:
    """Add a new lead."""
    if status not in VALID_STATUSES:
        print(f"❌ Error: Invalid status '{status}'. Valid statuses: {', '.join(VALID_STATUSES)}")
        sys.exit(1)
    
    leads = load_leads()
    
    # Check for duplicate email
    for lead in leads:
        if lead.get("email") == email:
            print(f"⚠️  Warning: Lead with email '{email}' already exists (ID: {lead.get('id')})")
            return lead
    
    lead = {
        "id": generate_lead_id(),
        "source": source,  # E1, E2, E3, E4, DIRECT, etc.
        "name": name,
        "email": email,
        "status": status,
        "notes": notes,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "contacted_at": None,
        "qualified_at": None,
        "proposal_sent_at": None,
        "won_at": None,
        "lost_at": None,
        "revenue": None,
    }
    
    leads.append(lead)
    save_leads(leads)
    
    print(f"✅ Lead added: {lead['id']}")
    print(f"   Name: {name}")
    print(f"   Email: {email}")
    print(f"   Source: {source}")
    print(f"   Status: {status}")
    
    return lead

def list_leads(status_filter: Optional[str] = None) -> None:
    """List all leads, optionally filtered by status."""
    leads = load_leads()
    
    if status_filter:
        leads = [l for l in leads if l.get("status") == status_filter]
    
    if not leads:
        print("No leads found." + (f" (Filter: {status_filter})" if status_filter else ""))
        return
    
    print(f"\n{'ID':<20} {'Name':<30} {'Email':<35} {'Source':<10} {'Status':<15} {'Created':<20}")
    print("-" * 130)
    
    for lead in sorted(leads, key=lambda x: x.get("created_at", ""), reverse=True):
        created = lead.get("created_at", "")[:10] if lead.get("created_at") else "N/A"
        print(f"{lead.get('id', 'N/A'):<20} {lead.get('name', 'N/A'):<30} {lead.get('email', 'N/A'):<35} {lead.get('source', 'N/A'):<10} {lead.get('status', 'N/A'):<15} {created:<20}")

def update_lead(lead_id: str, status: Optional[str] = None, notes: Optional[str] = None) -> None:
    """Update a lead's status or notes."""
    leads = load_leads()
    
    lead = None
    for l in leads:
        if l.get("id") == lead_id:
            lead = l
            break
    
    if not lead:
        print(f"❌ Error: Lead '{lead_id}' not found.")
        sys.exit(1)
    
    if status:
        if status not in VALID_STATUSES:
            print(f"❌ Error: Invalid status '{status}'. Valid statuses: {', '.join(VALID_STATUSES)}")
            sys.exit(1)
        
        old_status = lead.get("status")
        lead["status"] = status
        lead["updated_at"] = datetime.now().isoformat()
        
        # Update timestamp fields based on status
        if status == "CONTACTED" and not lead.get("contacted_at"):
            lead["contacted_at"] = datetime.now().isoformat()
        elif status == "QUALIFIED" and not lead.get("qualified_at"):
            lead["qualified_at"] = datetime.now().isoformat()
        elif status == "PROPOSAL_SENT" and not lead.get("proposal_sent_at"):
            lead["proposal_sent_at"] = datetime.now().isoformat()
        elif status == "WON" and not lead.get("won_at"):
            lead["won_at"] = datetime.now().isoformat()
        elif status == "LOST" and not lead.get("lost_at"):
            lead["lost_at"] = datetime.now().isoformat()
        
        print(f"✅ Status updated: {old_status} → {status}")
    
    if notes:
        existing_notes = lead.get("notes", "")
        if existing_notes:
            lead["notes"] = f"{existing_notes}\n{datetime.now().isoformat()}: {notes}"
        else:
            lead["notes"] = f"{datetime.now().isoformat()}: {notes}"
        lead["updated_at"] = datetime.now().isoformat()
        print(f"✅ Notes updated")
    
    save_leads(leads)
    print(f"✅ Lead '{lead_id}' updated")

def generate_followup_email(lead_id: str) -> None:
    """Generate a follow-up email draft for a qualified lead."""
    leads = load_leads()
    
    lead = None
    for l in leads:
        if l.get("id") == lead_id:
            lead = l
            break
    
    if not lead:
        print(f"❌ Error: Lead '{lead_id}' not found.")
        sys.exit(1)
    
    if lead.get("status") != "QUALIFIED":
        print(f"⚠️  Warning: Lead status is '{lead.get('status')}', not 'QUALIFIED'. Generating email anyway.")
    
    name = lead.get("name", "there")
    email = lead.get("email", "")
    source = lead.get("source", "direct")
    
    email_draft = f"""Subject: Follow-up: Ultra Audit for Your Storybook

Hi {name},

Thanks for your interest in Ultra Audit! I noticed you reached out via {source}.

I'd love to help you identify and fix critical issues in your Storybook deployment, including:

• Privacy compliance (PII leaks, GDPR/CCPA)
• Performance optimization (LCP, CLS, Core Web Vitals)
• Chrome Web Store compliance (permission justifications)

What you'll receive:
✅ Comprehensive PDF report (ranked P0/P1/P2 issues)
✅ 15-minute screen recording walkthrough
✅ PR-ready code snippets
✅ Lighthouse CI configuration
✅ Privacy policy template
✅ 30-day support

Pricing:
• Standard: $1,500 (3-day delivery)
• Rush: $2,500 (24-hour delivery)

Sample Audit: https://devage.ai/docs/monetization/UltraAudit_Sample_Outline.md

Would you be open to a 15-minute call this week to discuss your Storybook? I can share specific findings I see publicly.

Best regards,
[Your Name]

---
Ultra Audit | Professional Storybook Analysis
Book: https://devage.gumroad.com/l/ultra-audit
"""
    
    print("\n" + "="*80)
    print("FOLLOW-UP EMAIL DRAFT")
    print("="*80)
    print(email_draft)
    print("="*80)
    print(f"\nTo: {email}")
    print(f"Lead ID: {lead_id}")

def generate_report() -> None:
    """Generate a summary report of all leads."""
    leads = load_leads()
    
    if not leads:
        print("No leads found.")
        return
    
    # Calculate statistics
    total_leads = len(leads)
    by_status = {}
    by_source = {}
    total_revenue = 0
    won_count = 0
    
    for lead in leads:
        status = lead.get("status", "UNKNOWN")
        source = lead.get("source", "UNKNOWN")
        revenue = lead.get("revenue") or 0
        
        by_status[status] = by_status.get(status, 0) + 1
        by_source[source] = by_source.get(source, 0) + 1
        
        if revenue:
            total_revenue += float(revenue)
        
        if status == "WON":
            won_count += 1
    
    print("\n" + "="*80)
    print("ULTRA AUDIT CRM REPORT")
    print("="*80)
    print(f"\nTotal Leads: {total_leads}")
    print(f"Won Deals: {won_count}")
    print(f"Total Revenue: ${total_revenue:,.2f}")
    print(f"Average Deal Size: ${total_revenue/won_count:,.2f}" if won_count > 0 else "Average Deal Size: N/A")
    
    print(f"\n📊 By Status:")
    for status, count in sorted(by_status.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / total_leads * 100) if total_leads > 0 else 0
        print(f"  {status:<20} {count:>3} ({percentage:>5.1f}%)")
    
    print(f"\n📊 By Source:")
    for source, count in sorted(by_source.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / total_leads * 100) if total_leads > 0 else 0
        print(f"  {source:<20} {count:>3} ({percentage:>5.1f}%)")
    
    print("\n" + "="*80)

def main():
    parser = argparse.ArgumentParser(description="Ultra Audit CRM Tool")
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new lead')
    add_parser.add_argument('--source', required=True, help='Lead source (E1, E2, E3, E4, DIRECT, etc.)')
    add_parser.add_argument('--name', required=True, help='Lead name')
    add_parser.add_argument('--email', required=True, help='Lead email')
    add_parser.add_argument('--status', default='NEW', help=f'Initial status (default: NEW). Valid: {", ".join(VALID_STATUSES)}')
    add_parser.add_argument('--notes', default='', help='Initial notes')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List all leads')
    list_parser.add_argument('--status', help='Filter by status')
    
    # Update command
    update_parser = subparsers.add_parser('update', help='Update a lead')
    update_parser.add_argument('--id', required=True, help='Lead ID')
    update_parser.add_argument('--status', help='New status')
    update_parser.add_argument('--notes', help='Additional notes')
    
    # Follow-up command
    followup_parser = subparsers.add_parser('followup', help='Generate follow-up email')
    followup_parser.add_argument('--id', required=True, help='Lead ID')
    
    # Report command
    subparsers.add_parser('report', help='Generate summary report')
    
    args = parser.parse_args()
    
    if args.command == 'add':
        add_lead(args.source, args.name, args.email, args.status, args.notes)
    elif args.command == 'list':
        list_leads(args.status)
    elif args.command == 'update':
        update_lead(args.id, args.status, args.notes)
    elif args.command == 'followup':
        generate_followup_email(args.id)
    elif args.command == 'report':
        generate_report()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

