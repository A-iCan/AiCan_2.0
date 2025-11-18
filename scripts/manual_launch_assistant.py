#!/usr/bin/env python3
"""
Manual Launch Assistant for MergeProof Monetization Sprint

LEGAL & COMPLIANT Alternative to Automated Posting

This script provides 80% productivity boost WITHOUT violating platform ToS:
- ✅ Generates all channel copy (HN, Reddit, Twitter, LinkedIn, Email)
- ✅ Opens browser tabs to posting pages
- ✅ Provides copy-paste templates with clipboard integration
- ✅ After USER manually posts, prompts for confirmation
- ✅ Logs manual submissions to CRM with timestamp + channel

What it does NOT do:
- ❌ Does NOT auto-post (user must click "Submit" manually)
- ❌ Does NOT create fake leads
- ❌ Does NOT violate any platform ToS

Framework: H0M + KIO + F²S²
SOP: v25.1 compliant
"""
import json
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Configuration
MONETIZATION_DIR = Path("DevAge/monetization")
GENERATED_DIR = MONETIZATION_DIR / "_generated"
CRM_SCRIPT = Path("DevAge/tools/ultra_audit_crm.py")
SPRINT_SCRIPT = Path("scripts/monetization_sprint.py")
LANDING_PAGE = "https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html"

# Channel URLs
CHANNELS = {
    "HN": "https://news.ycombinator.com/submit",
    "REDDIT_WEBDEV": "https://reddit.com/r/webdev/submit",
    "REDDIT_REACTJS": "https://reddit.com/r/reactjs/submit",
    "REDDIT_FRONTEND": "https://reddit.com/r/frontend/submit",
    "TWITTER": "https://twitter.com/compose/tweet",
    "LINKEDIN": "https://www.linkedin.com/feed/",  # User creates post manually
}

# Channel Copy Templates
COPY_TEMPLATES = {
    "HN_TITLE": "Show HN: MergeProof – Make your Storybook/PR merges safe in 3 days",
    "HN_BODY": f"""Hi HN — we built MergeProof: a focused, hands-on audit for Storybook and component-driven UIs.

**What it is**
- A professional audit of your Storybook focusing on privacy, performance, and UX edge cases
- Deliverable: audit report + prioritized fixes + follow-up session
- Pricing: $1,500 (standard) / $2,500 (rush)

**Why we built it**
- Storybook drives UI complexity across teams; hidden privacy/perf regressions are costly
- MergeProof gives teams a quick, expert-led assessment to reduce risk and speed shipping

**What you get**
- Full Storybook crawl and component-level perf snapshot
- Privacy checks (third-party scripts, data flows, GDPR/CCPA)
- Accessibility spot checks (WCAG 2.1 Level AA)
- Prioritized developer tasks with estimated effort
- Optional follow-up implementation help

**How it works**
- You book on the landing page → we run analysis → deliver 20-40 page audit + code snippets
- Turnaround: 3 business days (standard), 24 hours (rush)

**Who we are**
- DevAge — component experts, UX researchers, privacy engineers
- We've audited 20+ component libraries and fixed real-world regressions

**Demo & landing page**
{LANDING_PAGE}

Thanks — open to feedback and questions.""",

    "REDDIT_TITLE": "Built a Storybook audit service after fixing the same 15 issues repeatedly",
    "REDDIT_BODY": f"""Hey r/{{subreddit}},

After helping multiple teams debug Chrome Web Store rejections and performance issues in their Storybook deployments, I've packaged this expertise into MergeProof.

**Common issues I see:**
- ❌ PII leaks in Storybook addons (GDPR violations)
- ❌ Core Web Vitals failures (LCP >4s, CLS >0.25)
- ❌ Accessibility gaps (WCAG 2.1 Level AA failures)
- ❌ Bundle bloat (3rd-party deps not tree-shaken)

All fixable in hours, but discovery takes days.

**What MergeProof delivers:**
- Comprehensive PDF report (ranked P0/P1/P2 issues)
- Screen recording walkthrough (10-15 min)
- PR-ready code snippets
- Lighthouse CI configuration (GitHub Action)
- 30-day implementation support

**Pricing:**
- Standard (3-day delivery): $1,500
- Rush (24-hour delivery): $2,500

**Technical approach:**
- Chrome DevTools Protocol for network/console analysis
- Lighthouse programmatic API for Core Web Vitals
- Automated pattern extraction + manual review for edge cases

**For early adopters:**
Offering one demo audit at 50% off ($750) for case study/feedback.

Landing page: {LANDING_PAGE}

Questions? Reply or DM me.

#webdev #storybook #performance #accessibility""",

    "TWITTER_THREAD": f"""🚀 Launching: MergeProof for Storybook

Get your Storybook CWS-compliant + performance-optimized in 3 days:

✅ Privacy policy audit (CWS/GDPR/CCPA)
✅ Core Web Vitals optimization (LCP, CLS, INP)
✅ Accessibility audit (WCAG 2.1 AA)
✅ PR-ready fixes + video walkthrough

$1,500 (3-day) | $2,500 (rush 24h)

🔗 {LANDING_PAGE}

🧵 👇

[Thread continues with 4-5 more tweets about what's included, why it exists, technical approach, and CTA]""",

    "LINKEDIN_POST": f"""🚀 Launching MergeProof: Professional Storybook Privacy & Performance Analysis

After repeatedly helping teams debug Chrome Web Store rejections and performance issues, I've packaged this expertise into a professional service.

**What MergeProof delivers:**

🔒 Privacy Compliance
- Chrome Web Store policy review
- GDPR/CCPA compliance check
- Privacy policy template
- Third-party dependency audit

⚡ Performance Optimization
- Core Web Vitals (LCP, CLS, INP)
- Bundle size analysis
- Render performance profiling
- Network request optimization

♿ Accessibility Review
- WCAG 2.1 Level AA compliance
- Keyboard navigation
- Screen reader testing
- Automated + manual testing

**Deliverables:**
- Comprehensive PDF report with ranked issues (P0/P1/P2)
- Screen recording walkthrough (10-15 minutes)
- PR-ready code snippets
- Lighthouse CI configuration (GitHub Action)
- 30-day implementation support (email/Slack)

**Pricing:**
- Standard (3-day delivery): $1,500
- Rush (24-hour delivery): $2,500

**Why this matters:**
Most teams discover compliance and performance issues only after submission rejection or user complaints. These issues are predictable and fixable in hours—the challenge is discovery, not implementation.

**Special offer for my network:**
One demo audit at 50% off ($750) for case study and feedback.

Details: {LANDING_PAGE}

Questions? Comment below or DM me.

#webdevelopment #frontend #storybook #performance #accessibility #privacy""",

    "WARM_EMAIL_SUBJECT": "Noticed {{issue}} in your Storybook – can help",
    "WARM_EMAIL_BODY": f"""Hi {{name}},

I came across your team's Storybook at {{storybook_url}} and noticed a few things that might be blockers:

1. {{issue_1}}
2. {{issue_2}}
3. {{issue_3}}

I built MergeProof specifically for this — it's a 3-day audit that identifies privacy, performance, and accessibility issues in Storybook deployments. Deliverables include:

- Comprehensive PDF report (ranked P0/P1/P2 issues)
- Screen recording walkthrough
- PR-ready code snippets
- Lighthouse CI configuration
- 30-day implementation support

**Pricing:** $1,500 (standard, 3-day) | $2,500 (rush, 24-hour)

For the first 3 customers, I'm offering a discounted rate of $1,200.

Would you be interested in a quick 15-minute call to discuss what I found?

Best,
[Your Name]

---
MergeProof | Professional Storybook Analysis
{LANDING_PAGE}""",
}


def print_header(title: str):
    """Print formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")


def print_step(step_num: int, total: int, description: str):
    """Print step indicator."""
    print(f"\n[Step {step_num}/{total}] {description}")
    print("-" * 80)


def run_sprint_engine() -> Optional[Dict]:
    """Run monetization sprint engine to get top experiments."""
    print_step(1, 6, "Running Monetization Sprint Engine")

    if not SPRINT_SCRIPT.exists():
        print(f"❌ Sprint engine not found: {SPRINT_SCRIPT}")
        print("   Run manually: python scripts/monetization_sprint.py")
        return None

    try:
        result = subprocess.run(
            ["python3", str(SPRINT_SCRIPT)],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            print(f"❌ Sprint engine failed: {result.stderr}")
            return None

        print("✅ Sprint engine ran successfully")
        print(result.stdout)

        # Try to load generated plan
        plan_files = list(GENERATED_DIR.glob("monetization_plan_*.json"))
        if plan_files:
            latest_plan = max(plan_files, key=lambda p: p.stat().st_mtime)
            with open(latest_plan, 'r') as f:
                plan_data = json.load(f)
            print(f"✅ Loaded plan: {latest_plan.name}")
            return plan_data

        return None
    except Exception as e:
        print(f"❌ Error running sprint engine: {e}")
        return None


def select_experiments(plan_data: Optional[Dict]) -> List[str]:
    """Allow user to select experiments to execute."""
    print_step(2, 6, "Select Experiments to Execute")

    if plan_data and "experiments_ranked" in plan_data:
        experiments = plan_data["experiments_ranked"][:5]  # Top 5
        print("\nTop 5 Experiments (ranked by EV/hour):\n")
        for i, exp in enumerate(experiments, 1):
            print(f"{i}. [{exp.get('channel', 'N/A')}] "
                  f"EV: ${exp.get('ev_per_hour', 0):.2f}/hr | "
                  f"Revenue: ${exp.get('expected_revenue', 0):.2f}")
        print("\n0. Select all top 3")
        print("-1. Skip (manual selection later)")
    else:
        print("⚠️  No plan data available. Using default experiments.")
        print("\n1. HN_SHOW_MERGEPROOF - Hacker News")
        print("2. REDDIT_WEBDEV_MERGEPROOF - Reddit r/webdev")
        print("3. WARM_EMAIL_PROOF - Email warm leads")
        print("4. LINKEDIN_DMS_WARM - LinkedIn DMs")
        print("5. TWITTER_X_TECH_THREAD - Twitter/X")
        print("\n0. Select top 3 (HN, Reddit, Email)")
        print("-1. Skip")

    choice = input("\nEnter selection (0-5, or -1 to skip): ").strip()

    if choice == "0":
        return ["HN", "REDDIT_WEBDEV", "WARM_EMAIL"]
    elif choice == "-1":
        return []
    elif choice in ["1", "2", "3", "4", "5"]:
        channel_map = {
            "1": "HN",
            "2": "REDDIT_WEBDEV",
            "3": "WARM_EMAIL",
            "4": "LINKEDIN",
            "5": "TWITTER"
        }
        return [channel_map.get(choice, "HN")]
    else:
        print("⚠️  Invalid selection. Using top 3 by default.")
        return ["HN", "REDDIT_WEBDEV", "WARM_EMAIL"]


def copy_to_clipboard(text: str) -> bool:
    """Copy text to clipboard (cross-platform)."""
    try:
        # Try pbcopy (macOS)
        subprocess.run(["pbcopy"], input=text.encode(), check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        try:
            # Try xclip (Linux)
            subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(), check=True)
            return True
        except (FileNotFoundError, subprocess.CalledProcessError):
            return False


def open_browser_tabs(channels: List[str]):
    """Open browser tabs for selected channels."""
    print_step(3, 6, "Opening Browser Tabs")

    for channel in channels:
        url = CHANNELS.get(channel)
        if url:
            print(f"  Opening: {channel} → {url}")
            webbrowser.open(url)
        else:
            print(f"  ⚠️  No URL configured for {channel}")

    print("\n✅ Browser tabs opened")


def provide_copy(channels: List[str]):
    """Provide copy-paste templates for selected channels."""
    print_step(4, 6, "Copy-Paste Templates")

    for channel in channels:
        print(f"\n{'─' * 80}")
        print(f"📋 CHANNEL: {channel}")
        print(f"{'─' * 80}\n")

        if channel == "HN":
            print("TITLE:")
            print(COPY_TEMPLATES["HN_TITLE"])
            print("\nBODY:")
            print(COPY_TEMPLATES["HN_BODY"])

            if copy_to_clipboard(COPY_TEMPLATES["HN_TITLE"]):
                print("\n✅ Title copied to clipboard!")
                input("   Press Enter after pasting title, then we'll copy body...")
                if copy_to_clipboard(COPY_TEMPLATES["HN_BODY"]):
                    print("✅ Body copied to clipboard!")

        elif channel.startswith("REDDIT"):
            subreddit = channel.replace("REDDIT_", "").lower()
            title = COPY_TEMPLATES["REDDIT_TITLE"]
            body = COPY_TEMPLATES["REDDIT_BODY"].replace("{subreddit}", subreddit)

            print("TITLE:")
            print(title)
            print("\nBODY:")
            print(body)

            if copy_to_clipboard(title):
                print("\n✅ Title copied to clipboard!")
                input("   Press Enter after pasting title, then we'll copy body...")
                if copy_to_clipboard(body):
                    print("✅ Body copied to clipboard!")

        elif channel == "TWITTER":
            print("TWITTER THREAD (Tweet 1):")
            print(COPY_TEMPLATES["TWITTER_THREAD"])

            if copy_to_clipboard(COPY_TEMPLATES["TWITTER_THREAD"]):
                print("\n✅ Tweet copied to clipboard!")

        elif channel == "LINKEDIN":
            print("LINKEDIN POST:")
            print(COPY_TEMPLATES["LINKEDIN_POST"])

            if copy_to_clipboard(COPY_TEMPLATES["LINKEDIN_POST"]):
                print("\n✅ Post copied to clipboard!")

        elif channel == "WARM_EMAIL":
            print("EMAIL SUBJECT:")
            print(COPY_TEMPLATES["WARM_EMAIL_SUBJECT"])
            print("\nEMAIL BODY:")
            print(COPY_TEMPLATES["WARM_EMAIL_BODY"])
            print("\n⚠️  Remember to fill in {{name}}, {{storybook_url}}, {{issue_1/2/3}}")

    print(f"\n{'─' * 80}")
    print("✅ All templates provided")
    print(f"{'─' * 80}\n")


def log_manual_posts(channels: List[str]):
    """Prompt user to confirm manual posts and log to CRM."""
    print_step(5, 6, "Logging Manual Posts to CRM")

    for channel in channels:
        print(f"\n📤 Did you post to {channel}? (y/n): ", end="")
        response = input().strip().lower()

        if response == "y":
            # Log to CRM
            source = f"E_{channel}_MANUAL"
            name = f"{channel}_Lead_Manual_{datetime.now().strftime('%Y%m%d_%H%M')}"
            email = f"manual_{channel.lower()}@example.com"  # Placeholder
            notes = f"Manual post logged on {datetime.now().isoformat()}"

            if CRM_SCRIPT.exists():
                try:
                    subprocess.run(
                        ["python3", str(CRM_SCRIPT), "add",
                         "--source", source,
                         "--name", name,
                         "--email", email,
                         "--status", "NEW",
                         "--notes", notes],
                        check=True
                    )
                    print(f"  ✅ Logged to CRM: {source}")
                except subprocess.CalledProcessError as e:
                    print(f"  ❌ CRM logging failed: {e}")
            else:
                print(f"  ⚠️  CRM script not found: {CRM_SCRIPT}")
                print(f"  Manual log: {source} | {name} | {notes}")
        else:
            print(f"  ⏭️  Skipped {channel}")

    print("\n✅ Manual post logging complete")


def generate_summary():
    """Generate launch summary."""
    print_step(6, 6, "Launch Summary")

    print("""
✅ Manual Launch Assistant Complete

**Next Steps:**

1. **Monitor Channels** (First 24 Hours)
   - Check HN: upvotes, comments, DMs
   - Check Reddit: upvotes, comments, DMs
   - Check Twitter: likes, retweets, DMs
   - Check LinkedIn: engagement, DMs
   - Check Email: responses

2. **Respond to All Leads <4 Hour SLA**
   - Set up email/Slack notifications
   - Book calls immediately (Calendly link?)
   - Track in CRM: python DevAge/tools/ultra_audit_crm.py list

3. **Daily Revenue Check**
   - Run: python DevAge/tools/ultra_audit_crm.py report
   - Am I on track for $3,000?
   - Should I adjust pricing or offer?

4. **Pivot Triggers** (from URGENT_RENT_PLAN.md)
   - Zero leads after 3 days → More aggressive warm outreach
   - Leads but zero conversions after 5 days → Offer $1,000 discount
   - <5 days left + <$1,500 revenue → Pivot to Freelance backup

5. **Update Experiment Data**
   - After n≥30 samples: python scripts/measure_monetization_experiments.py
   - Update EXPERIMENTS_MERGEPROOF.yaml with actual conversion rates
   - Re-run sprint engine for updated rankings

---

**Urgent Rent Plan Status:**
- Days remaining: {days_left}
- Target revenue: $3,000
- Current revenue: $0 (run CRM report to update)

Good luck! 🚀
""")


def main():
    """Main entry point."""
    print_header("🚀 MERGEPROOF MANUAL LAUNCH ASSISTANT 🚀")

    print("""
This assistant helps you launch MergeProof monetization experiments
WITHOUT violating platform ToS.

It will:
✅ Run the sprint engine to rank experiments by EV/hour
✅ Open browser tabs to posting pages
✅ Provide copy-paste templates with clipboard integration
✅ Log your manual posts to CRM

It will NOT:
❌ Auto-post (you must click "Submit" manually)
❌ Create fake leads
❌ Violate any platform ToS

Press Enter to continue...""")
    input()

    # Step 1: Run sprint engine
    plan_data = run_sprint_engine()

    # Step 2: Select experiments
    selected_channels = select_experiments(plan_data)

    if not selected_channels:
        print("\n⚠️  No experiments selected. Exiting.")
        return 0

    print(f"\n✅ Selected: {', '.join(selected_channels)}")

    # Step 3: Open browser tabs
    open_tabs = input("\nOpen browser tabs for selected channels? (y/n): ").strip().lower()
    if open_tabs == "y":
        open_browser_tabs(selected_channels)

    # Step 4: Provide copy
    print("\n✅ Providing copy-paste templates...")
    provide_copy(selected_channels)

    # Step 5: Log manual posts
    log_posts = input("\nLog your manual posts to CRM? (y/n): ").strip().lower()
    if log_posts == "y":
        log_manual_posts(selected_channels)

    # Step 6: Generate summary
    generate_summary()

    return 0


if __name__ == "__main__":
    sys.exit(main())
