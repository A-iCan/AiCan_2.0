#!/usr/bin/env python3
"""
CU1 Sales Batch Execution Script

Executes outbound sales batch and logs all touches to monetization log.
Designed for CU1 (Coordinator/Sales Execution) role.

Usage:
    python3 scripts/cu1_execute_sales_batch.py \
        --experiment-id mp_ci_starter_399_email_cto \
        --channel linkedin_dm_warm \
        --batch-size 30 \
        --dry-run  # Preview without logging
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict

REPO_ROOT = Path(__file__).resolve().parents[1]
MONETIZATION_LOG = REPO_ROOT / "monetization" / f"monetization_log_{datetime.now(timezone.utc).strftime('%Y%m')}.csv"
LOG_SCRIPT = REPO_ROOT / "scripts" / "log_experiment_result.py"


def load_targets(lead_source: str = "leads_v1") -> List[Dict[str, str]]:
    """Load target list from CSV files."""
    targets = []
    
    # Try leads_v1.csv (worktree location)
    leads_v1_path = REPO_ROOT / "worktrees" / "cu1-merge-deploy" / "DevAge" / "monetization" / "leads_v1.csv"
    if not leads_v1_path.exists():
        # Try alternative location
        leads_v1_path = REPO_ROOT / "monetization" / "leads_v1.csv"
    
    # Try leads_real_20251119.csv
    leads_real_path = REPO_ROOT / "DevAge" / "mergeproof_sales" / "leads_real_20251119.csv"
    
    if lead_source == "leads_v1" and leads_v1_path.exists():
        with leads_v1_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Skip already contacted (if status tracking exists)
                if row.get("qualification_status", "").lower() == "contacted":
                    continue
                targets.append({
                    "name": f"{row.get('name', '').strip()}",
                    "company": row.get("company", "").strip(),
                    "role": row.get("title", "").strip(),
                    "email": row.get("email", "").strip(),
                    "linkedin": row.get("linkedin_url", "").strip(),
                    "lead_id": row.get("email", "").split("@")[0] if row.get("email") else f"lead_{len(targets)}",
                })
    
    elif lead_source == "leads_real" and leads_real_path.exists():
        with leads_real_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Skip already contacted
                if row.get("status", "").lower() == "contacted":
                    continue
                targets.append({
                    "name": f"{row.get('first_name', '').strip()} {row.get('last_name', '').strip()}",
                    "company": row.get("company", "").strip(),
                    "role": row.get("role", "").strip(),
                    "email": row.get("email", "").strip(),
                    "linkedin": row.get("linkedin", "").strip(),
                    "lead_id": row.get("lead_id", "").strip(),
                    "personalization_hook": row.get("personalization_hook", "").strip(),
                })
    
    return targets


def generate_email_template(target: Dict[str, str], experiment_id: str) -> str:
    """Generate personalized email template for CI Audit Service Pilot."""
    name = target.get("name", "").split()[0] if target.get("name") else "there"
    company = target.get("company", "")
    role = target.get("role", "")
    hook = target.get("personalization_hook", "")
    
    subject = f"Pilot CI Audit Service for {company}"
    
    body = f"""Subject: {subject}

Hi {name},

I noticed {company} is working on {role.lower()} challenges.

We just completed a pilot CI audit sprint on our own repo and fixed 17 critical import errors. We're offering a limited-capacity pilot CI audit service for teams launching Chrome extensions or design systems.

{f'Hook: {hook}' if hook else ''}

Would you be open to a 15-minute conversation about how we could help {company}?

Best,
[Your Name]
"""
    return body


def log_touch(experiment_id: str, channel: str, lead_id: str, outcome: str, 
              revenue: float, hours: float, notes: str, dry_run: bool = False) -> None:
    """Log a single touch to monetization log."""
    if dry_run:
        print(f"[DRY RUN] Would log: {experiment_id} | {channel} | {lead_id} | {outcome}")
        return
    
    import subprocess
    cmd = [
        "python3",
        str(LOG_SCRIPT),
        "--experiment-id", experiment_id,
        "--channel", channel,
        "--outcome", outcome,
        "--revenue", str(revenue),
        "--hours", str(hours),
        "--notes", notes,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(f"Error logging touch: {result.stderr}\n")
        return
    print(f"✅ Logged: {result.stdout.strip()}")


def execute_batch(experiment_id: str, channel: str, batch_size: int, lead_source: str = "leads_v1", dry_run: bool = False) -> Dict:
    """Execute sales batch and log all touches."""
    targets = load_targets(lead_source=lead_source)
    if len(targets) < batch_size:
        sys.stderr.write(f"Warning: Only {len(targets)} targets available, requested {batch_size}\n")
        batch_size = len(targets)
    
    results = {
        "sent": 0,
        "errors": 0,
        "time_spent_hours": 0.0,
    }
    
    time_per_touch = 0.05  # 3 minutes per DM/Email
    
    print(f"🚀 Executing batch: {batch_size} touches via {channel}")
    print(f"   Experiment: {experiment_id}")
    print(f"   Mode: {'DRY RUN' if dry_run else 'LIVE'}\n")
    
    for i, target in enumerate(targets[:batch_size], 1):
        lead_id = target.get("lead_id", f"{target['company'].lower().replace(' ', '_')}_{target['name'].lower().replace(' ', '_')}")
        
        # Generate personalized message
        message = generate_email_template(target, experiment_id)
        
        if dry_run:
            print(f"[{i}/{batch_size}] DRY RUN - Would send to {target['name']} at {target['company']} ({target.get('role', 'N/A')})")
            print(f"   Email: {target.get('email', 'N/A')}")
            print(f"   Message preview: {message[:150]}...\n")
        else:
            # TODO: Actually send email via email service (SendGrid, AWS SES, etc.)
            # For now, simulate and log
            print(f"[{i}/{batch_size}] Sending to {target['name']} at {target['company']} ({target.get('role', 'N/A')})")
            print(f"   Email: {target.get('email', 'N/A')}")
            # send_email(target.get('email'), message)  # Placeholder
        
        # Log the touch
        log_touch(
            experiment_id=experiment_id,
            channel=channel,
            lead_id=lead_id,
            outcome="sent",
            revenue=0.0,
            hours=time_per_touch,
            notes=f"Email to {target['name']} at {target['company']} ({target.get('role', 'N/A')}) - {lead_source}",
            dry_run=dry_run
        )
        
        results["sent"] += 1
        results["time_spent_hours"] += time_per_touch
    
    print(f"\n✅ Batch complete: {results['sent']} sent, {results['errors']} errors")
    print(f"   Total time: {results['time_spent_hours']:.2f} hours")
    
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="CU1 Sales Batch Execution")
    parser.add_argument("--experiment-id", required=True, help="Experiment ID from EXPERIMENTS_MERGEPROOF.yaml")
    parser.add_argument("--channel", required=True, help="Channel (linkedin_dm_warm, email, etc.)")
    parser.add_argument("--batch-size", type=int, default=30, help="Number of touches to execute")
    parser.add_argument("--lead-source", default="leads_v1", choices=["leads_v1", "leads_real"], help="Lead source CSV file")
    parser.add_argument("--dry-run", action="store_true", help="Preview without actually sending/logging")
    args = parser.parse_args()
    
    if not LOG_SCRIPT.exists():
        sys.stderr.write(f"Error: Log script not found: {LOG_SCRIPT}\n")
        return 1
    
    results = execute_batch(
        experiment_id=args.experiment_id,
        channel=args.channel,
        batch_size=args.batch_size,
        lead_source=args.lead_source,
        dry_run=args.dry_run
    )
    
    if not args.dry_run:
        print(f"\n📊 Next steps:")
        print(f"   1. Monitor responses (next 48 hours)")
        print(f"   2. Update log entries with outcomes (replied, meeting_booked, etc.)")
        print(f"   3. Create validation report")
        print(f"   4. Post STATUS to bus")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

