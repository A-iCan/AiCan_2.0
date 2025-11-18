#!/usr/bin/env python3
"""
draft_p0_outreach.py

AI-assisted content drafting for top-ranked MergeProof experiments.

This reduces the execution time-cost (denominator in EV/hour) by automating
the content creation bottleneck for high-EV experiments.
"""

import json
import os
import sys
from pathlib import Path

# Load the current monetization plan to get top experiments
PLAN_DIR = Path("DevAge/monetization/_generated")
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")


def load_top_experiments(limit: int = 3) -> list:
    """Load top-ranked experiments from the latest plan JSON."""
    plan_files = sorted(PLAN_DIR.glob("monetization_plan_*.json"), reverse=True)
    
    if not plan_files:
        # Fallback to config if no plan exists
        import yaml
        with CONFIG_PATH.open("r") as f:
            data = yaml.safe_load(f)
        experiments = data.get("mergeproof", {}).get("experiments", [])
        return experiments[:limit]
    
    # Load from latest plan
    with plan_files[0].open("r") as f:
        plan = json.load(f)
    
    return plan.get("experiments_ranked", [])[:limit]


def generate_linkedin_dm_drafts(description: str) -> list:
    """Generate LinkedIn DM drafts for MergeProof outreach."""
    drafts = [
        {
            "title": "Draft 1 - Consultative Approach",
            "content": """Hi [Name],

I noticed [Company] uses Storybook for component development. We specialize in catching component regressions *before* merge using MergeProof.

I'd love to send you a 1-slide summary of our 3-day audit process - no charge for the summary. Would that be helpful?

Best,
[Your Name]"""
        },
        {
            "title": "Draft 2 - Problem-Solution",
            "content": """Hi [Name],

Quick question: How do you currently catch component regressions before they hit production?

We built MergeProof to solve exactly this - it audits your Storybook and PRs to catch issues in 3 days. I've seen teams save weeks of debugging.

Interested in a quick 15-min chat? I can show you how it works.

Best,
[Your Name]"""
        },
        {
            "title": "Draft 3 - Direct Value Prop",
            "content": """Hi [Name],

MergeProof makes your Storybook/PR merges safe in 3 days. We catch:
- Privacy leaks
- Performance regressions
- Component breakages

Offering 3 exclusive audit slots this week at $1,200 (normally $1,500). Interested?

Best,
[Your Name]"""
        }
    ]
    return drafts


def generate_warm_email_drafts(description: str) -> list:
    """Generate warm email drafts for MergeProof outreach."""
    drafts = [
        {
            "title": "Draft 1 - Personalized Audit",
            "content": """Subject: [Company Name] MergeProof Status Check

Hi [Name],

I reviewed [Company]'s public Storybook and identified [X] common pitfalls:
- [Specific issue 1]
- [Specific issue 2]

MergeProof can catch these before they hit production. We're offering 3 exclusive slots for our $1,200 audit this week.

Interested in a quick 15-min chat to discuss?

Best,
[Your Name]

P.S. No obligation - just want to help prevent regressions."""
        },
        {
            "title": "Draft 2 - Case Study Approach",
            "content": """Subject: MergeProof Audit - 3-Day Turnaround

Hi [Name],

We've helped teams like [Similar Company] catch component regressions before merge, saving weeks of debugging.

I noticed [Company] uses Storybook - MergeProof can audit your setup in 3 days and identify:
- Privacy leaks
- Performance bottlenecks
- Component breakages

Offering 3 slots this week at $1,200 (discounted from $1,500).

Would you be open to a 15-min call?

Best,
[Your Name]"""
        },
        {
            "title": "Draft 3 - Urgency + Value",
            "content": """Subject: MergeProof Audit - Limited Slots This Week

Hi [Name],

Quick question: How confident are you that your last PR didn't introduce a component regression?

MergeProof audits your Storybook and PRs in 3 days, catching issues before they hit production. We're offering 3 exclusive slots this week at $1,200.

I reviewed [Company]'s public Storybook and saw potential for improvement. Would you be interested in a quick audit?

Best,
[Your Name]"""
        }
    ]
    return drafts


def generate_hn_post_draft(description: str) -> str:
    """Generate HN Show HN post draft."""
    return """# Show HN: MergeProof – Make Your Storybook/PR Merges Safe in 3 Days

**Link:** [MergeProof Audit](https://theanhbach.gumroad.com/l/gfioii)

I've been building **MergeProof** – a service that audits your Storybook and PRs to catch component regressions before they hit production.

## What it does

- **Privacy leak detection** – Finds data exposure in components
- **Performance regression** – Identifies slowdowns before merge
- **Component breakage** – Catches visual/functional regressions
- **3-day turnaround** – Fast enough to block bad PRs

## Why I built it

After years of debugging production issues that could have been caught earlier, I realized teams need a way to validate Storybook changes before merge.

MergeProof solves this with automated audits that catch issues in 3 days.

## Current status

**Closed paid beta** – Currently offering 3 exclusive slots this week at $1,200 (normally $1,500).

I'd love feedback from the HN community:
- What regressions have you seen in production?
- What would make Storybook audits more valuable?
- Pricing feedback?

**Try it:** [MergeProof Audit - $1,200](https://theanhbach.gumroad.com/l/gfioii)

---

*Built for teams that ship fast but can't afford regressions.*"""


def generate_drafts(experiment_id: str, description: str, channel: str):
    """Generate drafts for a specific experiment."""
    print(f"\n{'='*80}")
    print(f"[AI-DRAFT] Generating drafts for {experiment_id}")
    print(f"Channel: {channel}")
    print(f"Description: {description}")
    print(f"{'='*80}\n")
    
    if experiment_id == "LINKEDIN_DMS":
        drafts = generate_linkedin_dm_drafts(description)
        for i, draft in enumerate(drafts, 1):
            print(f"--- {draft['title']} ---")
            print(draft['content'])
            print()
    
    elif experiment_id == "WARM_EMAIL":
        drafts = generate_warm_email_drafts(description)
        for i, draft in enumerate(drafts, 1):
            print(f"--- {draft['title']} ---")
            print(draft['content'])
            print()
    
    elif experiment_id == "HN_SHOW_MERGEPROOF":
        print("--- HN Show HN Post Draft ---")
        print(generate_hn_post_draft(description))
        print()
    
    else:
        print(f"[INFO] No specific templates for {experiment_id}")
        print(f"Generic draft: Personalized outreach about MergeProof audit service.")
        print()


def main() -> int:
    """Main execution function."""
    print("="*80)
    print("P0 CONTENT DRAFTING HELPER - MERGEPROOF OUTREACH")
    print("="*80)
    print("\nGenerating drafts for top-ranked experiments...\n")
    
    # Load top experiments
    top_experiments = load_top_experiments(limit=3)
    
    if not top_experiments:
        print("[ERROR] No experiments found. Check EXPERIMENTS_MERGEPROOF.yaml")
        return 1
    
    # Generate drafts for each
    for exp in top_experiments:
        exp_id = exp.get("id", "")
        channel = exp.get("channel", "")
        
        # Get description from config
        import yaml
        with CONFIG_PATH.open("r") as f:
            config_data = yaml.safe_load(f)
        experiments_data = config_data.get("mergeproof", {}).get("experiments", [])
        exp_config = next((e for e in experiments_data if e.get("id") == exp_id), {})
        description = exp_config.get("description", "")
        
        generate_drafts(exp_id, description, channel)
    
    print("="*80)
    print("✅ [STATUS] Content drafting support complete.")
    print("="*80)
    print("\nNext steps:")
    print("1. Review and customize drafts above")
    print("2. Execute outreach (LinkedIn DMs, Emails, HN post)")
    print("3. Log outcomes in: DevAge/monetization/_generated/monetization_log_20251117.csv")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

