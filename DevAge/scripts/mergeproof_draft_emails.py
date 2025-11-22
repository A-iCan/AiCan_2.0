#!/usr/bin/env python3
"""
MergeProof Email Draft Generator

Generates personalized outreach emails for MergeProof sales experiment H0M-001.
Uses three templates: Broken Window, Peer Review, Short & Brusque.

CRITICAL: Logs all outreach to Agent Journal for scientific tracking.
"""
import csv
import sys
from pathlib import Path
from datetime import datetime, timezone

# Agent Journaling integration
try:
    from aican.utils.db_connector import log_agent_action, ensure_db_initialized
    JOURNALING_AVAILABLE = True
except ImportError:
    JOURNALING_AVAILABLE = False
    print("⚠️  Warning: Agent journaling not available. Install SQLAlchemy: pip install sqlalchemy", file=sys.stderr)

TEMPLATES = {
    "T1_BROKEN_WINDOW": """Subject: {company} checkout flow (quick fix?)

{first_name},

I was reviewing {company}'s site for a performance audit and found a critical issue: {observation}. This is likely hurting your mobile conversion rate.

I don't sell PDF reports. I run MergeProof: I diagnose the issue, write the code to fix it, optimize your Core Web Vitals, and patch your Privacy hygiene.

You get a Merge-Ready Pull Request in 72 hours.

Are you open to seeing the data?

GG
Lead Researcher, MergeProof""",

    "T2_PEER_REVIEW": """Subject: PR for {company} Design System (Accessibility/Perf)

{first_name},

Your engineering team is shipping fast, but technical debt is accumulating in the frontend layer. I noticed {observation} in production.

Instead of adding a ticket to your backlog, I want to clear it.

I offer MergeProof: A specialized audit delivered as a **Ready-to-Merge PR**. I handle the grunt work—Lighthouse CI config, a11y, and CWV/privacy manifests—so your team stays focused on features.

Can I send you the diff?

GG
ScientificDevOps""",

    "T3_SHORT_BRUSQUE": """Subject: {company} merge request?

{first_name},

I've prepared a prioritized list of fixes for {company}'s frontend (specifically regarding {observation}).

I use algorithmic prioritization to rank these by revenue impact. I can deliver the actual code fixes (Pull Request) within 3 days for a flat fee.

Worth a 5-minute chat?

GG"""
}

SENDER_NAME = "GG"
EXPERIMENT_ID = "H0M-001"


def generate_draft(prospect: dict, template_id: str) -> str:
    """Generate email draft for a prospect."""
    template = TEMPLATES.get(template_id, TEMPLATES["T1_BROKEN_WINDOW"])
    
    return template.format(
        company=prospect.get("company", "").strip(),
        first_name=prospect.get("first_name", "").strip(),
        observation=prospect.get("observation", "").strip(),
        sender_name=SENDER_NAME,
    )


def main():
    prospects_file = Path("monetization/mergeproof_prospects.csv")
    
    if not prospects_file.exists():
        print(f"❌ Error: {prospects_file} not found.", file=sys.stderr)
        print(f"   Create it with: company,first_name,contact_email,template_id,observation", file=sys.stderr)
        sys.exit(1)
    
    # Initialize journaling
    if JOURNALING_AVAILABLE:
        try:
            ensure_db_initialized()
        except Exception as e:
            print(f"⚠️  Warning: Failed to initialize journaling: {e}", file=sys.stderr)
    
    prospects = []
    drafts_generated = 0
    
    try:
        with open(prospects_file, 'r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                prospects.append(row)
    except Exception as e:
        print(f"❌ Error reading prospects file: {e}", file=sys.stderr)
        sys.exit(1)
    
    if not prospects:
        print("⚠️  No prospects found in CSV file.", file=sys.stderr)
        sys.exit(1)
    
    print(f"📧 Generating {len(prospects)} email drafts for {EXPERIMENT_ID}...")
    print()
    
    # Generate drafts
    for prospect in prospects:
        template_id = prospect.get("template_id", "T1_BROKEN_WINDOW")
        company = prospect.get("company", "Unknown")
        first_name = prospect.get("first_name", "Unknown")
        email = prospect.get("contact_email", "")
        
        draft = generate_draft(prospect, template_id)
        
        print("=" * 72)
        print(f"# DRAFT for {first_name} at {company}")
        print(f"# Template: {template_id}")
        print(f"# Email: {email}")
        print(f"# Experiment: {EXPERIMENT_ID}")
        print("=" * 72)
        print()
        print(draft)
        print()
        print()
        
        drafts_generated += 1
        
        # Log to Agent Journal
        if JOURNALING_AVAILABLE:
            try:
                log_agent_action(
                    agent_id="MERGEPROOF_OUTBOUND",
                    action_type="EMAIL_DRAFT_GENERATED",
                    status="SUCCESS",
                    experiment_id=EXPERIMENT_ID,
                    action_detail={
                        "company": company,
                        "contact": first_name,
                        "email": email,
                        "template_id": template_id,
                        "observation": prospect.get("observation", ""),
                    },
                    correlation_id=f"{EXPERIMENT_ID}-{company}",
                    notes=f"Generated draft for {first_name} at {company} using {template_id}",
                )
            except Exception as e:
                print(f"⚠️  Warning: Failed to log to journal: {e}", file=sys.stderr)
    
    # Log summary
    if JOURNALING_AVAILABLE:
        try:
            log_agent_action(
                agent_id="MERGEPROOF_OUTBOUND",
                action_type="BATCH_DRAFTS_GENERATED",
                status="SUCCESS",
                experiment_id=EXPERIMENT_ID,
                action_detail={
                    "n_drafts": drafts_generated,
                    "prospects_file": str(prospects_file),
                },
                monetization_impact=0.0,  # Will be updated after sends/replies
                notes=f"Generated {drafts_generated} drafts for {EXPERIMENT_ID}",
            )
        except Exception as e:
            print(f"⚠️  Warning: Failed to log summary: {e}", file=sys.stderr)
    
    # Write to log file
    log_file = Path("monetization/outbound_log.txt")
    with open(log_file, "a") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat()} - Generated {drafts_generated} drafts for {EXPERIMENT_ID}.\n")
    
    print("=" * 72)
    print(f"✅ Generated {drafts_generated} email drafts")
    print(f"📝 Logged to: {log_file}")
    print()
    print("NEXT STEPS:")
    print("1. Review and customize each draft")
    print("2. Send via LinkedIn DMs or email")
    print("3. Log sends/replies using: python3 scripts/log_outbound_result.py")
    print()


if __name__ == "__main__":
    main()
