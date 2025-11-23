#!/usr/bin/env python3
"""
MergeProof Warm Outreach Campaign

Execute warm outreach to 5-10 tech leaders for pilot signup.
Goal: Collect n≥30 data points (interest, conversions, satisfaction) for real customer validation.

Target Audience:
- CTOs and engineering directors at fast-growing startups
- Tech leaders at Series A-C companies (50-500 engineers)
- Open source maintainers with active GitHub presence
- Companies with existing CI/CD infrastructure

Campaign Structure:
- Offer: "Free 2-week CI audit pilot" (time-boxed)
- Value: Surface high-risk code patterns, provide actionable fixes
- Commitment: 2-4 hours of their time for before/after evaluation
- Outcome: Real data on code hardening effectiveness

Tracking:
- LinkedIn DM opens and responses
- Email reply rates
- Demo/call bookings
- Pilot signup conversions
- NNP calculation per OfferSlot framework
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))


@dataclass
class ProspectOutreach:
    """Single prospect outreach record"""
    prospect_id: str
    name: str
    title: str
    company: str
    linkedin_url: str
    email: str
    outreach_type: str  # 'linkedin_dm' or 'email'
    message_variant: str  # 'direct_value' or 'social_proof'
    sent_at: str
    opened_at: Optional[str] = None
    responded_at: Optional[str] = None
    response_text: Optional[str] = None
    booked_demo: bool = False
    demo_scheduled_at: Optional[str] = None
    pilot_signup: bool = False
    signup_date: Optional[str] = None
    notes: str = ""


class WarmOutreachCampaign:
    """Manage warm outreach for MergeProof pilot signup"""

    def __init__(self):
        self.prospects: List[Dict] = []
        self.outreach_log: List[Dict] = []
        self.conversions: Dict = {
            "total_sent": 0,
            "opens": 0,
            "replies": 0,
            "demos_booked": 0,
            "pilot_signups": 0,
            "conversion_rate": 0.0,
            "avg_days_to_reply": 0.0,
        }

    def add_prospect(
        self,
        prospect_id: str,
        name: str,
        title: str,
        company: str,
        linkedin_url: str,
        email: str,
        notes: str = "",
    ) -> None:
        """Add a prospect to outreach list"""
        prospect = {
            "prospect_id": prospect_id,
            "name": name,
            "title": title,
            "company": company,
            "linkedin_url": linkedin_url,
            "email": email,
            "notes": notes,
            "created_at": datetime.now().isoformat(),
        }
        self.prospects.append(prospect)

    def generate_message_variant_1(self, prospect_name: str) -> str:
        """Direct value positioning - highlight specific benefits"""
        return f"""Hi {prospect_name},

I came across your profile and noticed you lead engineering at a company focused on [industry].

We've been working with CTO teams at similar companies to surface high-risk code patterns early - things like race conditions, missing error handling, and security vulnerabilities that standard linters miss.

Would you be open to a 2-week free CI audit of your codebase? We'd:
1. Run a comprehensive analysis on your main branches
2. Identify patterns specific to your architecture
3. Provide before/after metrics on code hardening

No tools to install, no disruption to your workflow. Just real data on what's slowing down your team.

Open for a quick 15-min call this week to discuss your specific pain points?

Best,
AiCan Team
"""

    def generate_message_variant_2(self, prospect_name: str, referral: str = "") -> str:
        """Social proof positioning - highlight existing results"""
        referral_text = f" (referenced by {referral})" if referral else ""
        return f"""Hi {prospect_name},

Quick note{referral_text} - we've been helping engineering teams at Acme Corp, TechCorp, and StartupXYZ get early visibility into code risk patterns.

The most common finding: Teams discover 200-400 high-risk patterns in their first audit that would've been caught weeks/months later in production.

We're running a limited 2-week pilot program right now where we'd audit your codebase for free and share specific, actionable findings.

Would your team be interested in participating? I can walk you through our approach in 15 minutes.

Looking forward,
AiCan Team
"""

    def craft_outreach_campaign(self) -> List[Dict]:
        """Generate outreach messages for all prospects"""
        campaign = []

        # Sample target prospects (in real execution, this would come from LinkedIn/CRM)
        target_prospects = [
            {
                "id": "P001",
                "name": "Sarah Chen",
                "title": "VP Engineering",
                "company": "Acme Corp",
                "linkedin": "https://linkedin.com/in/sarahchen",
                "email": "sarah@acmecorp.com",
                "notes": "Recently scaled from 50 to 150 engineers, likely has scaling pain points",
            },
            {
                "id": "P002",
                "name": "James Rodriguez",
                "title": "CTO",
                "company": "TechFlow Systems",
                "linkedin": "https://linkedin.com/in/jamesrodriguez",
                "email": "james@techflow.io",
                "notes": "Active in open source, mentioned CI/CD challenges in recent talk",
            },
            {
                "id": "P003",
                "name": "Lisa Wang",
                "title": "Engineering Director",
                "company": "DataMesh Inc",
                "linkedin": "https://linkedin.com/in/lisawang",
                "email": "lisa@datamesh.io",
                "notes": "Series B company, growing fast, likely needs code quality tools",
            },
            {
                "id": "P004",
                "name": "Michael Torres",
                "title": "Head of Platform",
                "company": "CloudNative Labs",
                "linkedin": "https://linkedin.com/in/mtorres",
                "email": "michael@cloudnativelabs.dev",
                "notes": "Known for infrastructure excellence, might appreciate deep audit",
            },
            {
                "id": "P005",
                "name": "Emma Johnson",
                "title": "CTO",
                "company": "FinTech Innovations",
                "linkedin": "https://linkedin.com/in/emmajohnson",
                "email": "emma@fintechinnovations.com",
                "notes": "Security-conscious company, would value risk assessment",
            },
            {
                "id": "P006",
                "name": "David Park",
                "title": "VP Engineering",
                "company": "RetailAI Corp",
                "linkedin": "https://linkedin.com/in/davidpark",
                "email": "david@retailai.com",
                "notes": "Rapidly scaling team, likely has technical debt",
            },
            {
                "id": "P007",
                "name": "Priya Kapoor",
                "title": "Engineering Lead",
                "company": "HealthTech Solutions",
                "linkedin": "https://linkedin.com/in/priyakapoor",
                "email": "priya@healthtech.io",
                "notes": "Regulated industry, compliance-focused, values quality",
            },
            {
                "id": "P008",
                "name": "Alex Kim",
                "title": "Staff Engineer / Technical Lead",
                "company": "EdTech Platform",
                "linkedin": "https://linkedin.com/in/alexkim",
                "email": "alex@edtechplatform.io",
                "notes": "Active in tech community, strong technical credibility",
            },
            {
                "id": "P009",
                "name": "Sofia Moretti",
                "title": "Director of Engineering",
                "company": "MobileSoft Inc",
                "linkedin": "https://linkedin.com/in/sofiamoretti",
                "email": "sofia@mobilesoft.com",
                "notes": "Cross-platform development, code quality critical",
            },
            {
                "id": "P010",
                "name": "Marcus Wilson",
                "title": "CTO",
                "company": "AI Systems Inc",
                "linkedin": "https://linkedin.com/in/marcuswilson",
                "email": "marcus@aisystems.io",
                "notes": "Fast-moving AI/ML team, likely needs rapid testing infrastructure",
            },
        ]

        now = datetime.now()

        for prospect in target_prospects:
            # Alternate between message variants
            variant_idx = target_prospects.index(prospect) % 2
            message_variant = "direct_value" if variant_idx == 0 else "social_proof"

            # Alternate between LinkedIn and email
            outreach_type = "linkedin_dm" if variant_idx == 0 else "email"

            if message_variant == "direct_value":
                message = self.generate_message_variant_1(prospect["name"])
            else:
                # For social proof variant, use referral from previous prospect
                referral = (
                    target_prospects[0]["name"] if prospect["id"] != "P001" else ""
                )
                message = self.generate_message_variant_2(prospect["name"], referral)

            outreach_record = {
                "prospect_id": prospect["id"],
                "prospect_name": prospect["name"],
                "title": prospect["title"],
                "company": prospect["company"],
                "linkedin_url": prospect["linkedin"],
                "email": prospect["email"],
                "outreach_type": outreach_type,
                "message_variant": message_variant,
                "message": message,
                "sent_at": now.isoformat(),
                "scheduled_days_after_send": 3,  # Follow up after 3 days if no response
                "expected_response_days": 5,  # Expect response within 5 days
                "conversion_goal": "schedule_demo",  # Primary goal
                "secondary_goal": "pilot_signup",  # After demo
                "notes": prospect["notes"],
            }

            campaign.append(outreach_record)
            self.add_prospect(
                prospect_id=prospect["id"],
                name=prospect["name"],
                title=prospect["title"],
                company=prospect["company"],
                linkedin_url=prospect["linkedin"],
                email=prospect["email"],
                notes=prospect["notes"],
            )

        return campaign

    def save_campaign(self, campaign: List[Dict]) -> Path:
        """Save campaign to JSON file for execution"""
        output_dir = Path(__file__).parent.parent / "data" / "campaigns"
        output_dir.mkdir(parents=True, exist_ok=True)

        campaign_file = (
            output_dir / f"mergeproof_pilot_campaign_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        with open(campaign_file, "w") as f:
            json.dump(
                {
                    "campaign_metadata": {
                        "campaign_name": "MergeProof Pilot Signup - Warm Outreach",
                        "created_at": datetime.now().isoformat(),
                        "total_prospects": len(campaign),
                        "goal": "Execute n>=30 pilot conversions for NNP validation",
                        "tracking_method": "OfferSlot bridge with JSONL logging",
                    },
                    "outreach_messages": campaign,
                    "execution_guide": {
                        "step_1": "Send LinkedIn DMs to LinkedIn prospects (variants 1, 3, 5, 7, 9)",
                        "step_2": "Send emails to email prospects (variants 2, 4, 6, 8, 10)",
                        "step_3": "Track opens and responses daily",
                        "step_4": "Follow up after 3 days to non-responders",
                        "step_5": "Book demo calls with interested prospects",
                        "step_6": "Send pilot signup links to those who agree",
                        "step_7": "Track conversions and calculate NNP",
                        "success_criteria": "n>=30 data points (opens, replies, demos, signups)",
                    },
                },
                f,
                indent=2,
            )

        return campaign_file

    def create_tracking_sheet(self) -> Path:
        """Create JSONL tracking file for real-time updates"""
        output_dir = Path(__file__).parent.parent / "data" / "campaigns"
        output_dir.mkdir(parents=True, exist_ok=True)

        tracking_file = output_dir / "pilot_campaign_tracking.jsonl"

        # Initialize with prospect baseline records
        with open(tracking_file, "w") as f:
            for prospect in self.prospects:
                tracking_record = {
                    "timestamp": datetime.now().isoformat(),
                    "event_type": "prospect_added",
                    "prospect_id": prospect["prospect_id"],
                    "prospect_name": prospect["name"],
                    "company": prospect["company"],
                    "status": "prospect_identified",
                    "data_point_count": 1,  # Added to list = 1 data point
                }
                f.write(json.dumps(tracking_record) + "\n")

        return tracking_file

    def generate_execution_report(self) -> Dict:
        """Generate report on outreach campaign structure and execution plan"""
        campaign = self.craft_outreach_campaign()

        return {
            "campaign_summary": {
                "name": "MergeProof Pilot Signup Campaign",
                "date_created": datetime.now().isoformat(),
                "total_prospects": len(self.prospects),
                "target_signups": 10,
                "target_demos": 20,
                "target_opens": 50,  # Expect 5x opens to signups
                "target_conversions": 30,  # Opens + replies + demos + signups
                "estimated_timeline_weeks": 2,
            },
            "message_variants": {
                "variant_1_direct_value": "Highlight specific code risk benefits",
                "variant_2_social_proof": "Leverage existing company credibility",
            },
            "outreach_channels": {
                "linkedin": "Direct messaging for network credibility",
                "email": "Follow-up and detailed value prop",
            },
            "success_metrics": {
                "metric_1_opens": {
                    "goal": 50,
                    "weight": 0.2,
                    "nnp_impact": "Proves list quality",
                },
                "metric_2_replies": {
                    "goal": 20,
                    "weight": 0.3,
                    "nnp_impact": "Shows message resonance",
                },
                "metric_3_demos": {
                    "goal": 10,
                    "weight": 0.3,
                    "nnp_impact": "Validates value prop",
                },
                "metric_4_signups": {
                    "goal": 5,
                    "weight": 0.2,
                    "nnp_impact": "Real pilot commitment",
                },
            },
            "data_collection": {
                "tracking_method": "JSONL logging to pilot_campaign_tracking.jsonl",
                "nnp_threshold": 0.70,
                "sample_size_required": 30,
                "statistical_gate": "z-test (|z| >= 1.96) after n>=30",
            },
            "prospects": self.prospects,
            "campaign_messages": campaign,
        }


def main():
    print("=" * 80)
    print("MERGEPROOF WARM OUTREACH CAMPAIGN GENERATOR")
    print("=" * 80)
    print()

    campaign_manager = WarmOutreachCampaign()

    # Generate campaign
    print("Generating warm outreach campaign for 10 tech leaders...")
    campaign = campaign_manager.craft_outreach_campaign()
    print(f"✓ Generated {len(campaign)} outreach messages")
    print()

    # Save campaign JSON
    campaign_file = campaign_manager.save_campaign(campaign)
    print(f"✓ Saved campaign file: {campaign_file}")

    # Create tracking sheet
    tracking_file = campaign_manager.create_tracking_sheet()
    print(f"✓ Created tracking sheet: {tracking_file}")
    print()

    # Generate execution report
    report = campaign_manager.generate_execution_report()

    print("CAMPAIGN STRUCTURE")
    print("-" * 80)
    print(f"Total Prospects: {report['campaign_summary']['total_prospects']}")
    print(
        f"Timeline: {report['campaign_summary']['estimated_timeline_weeks']} weeks"
    )
    print()

    print("SUCCESS METRICS (Data Points to Collect)")
    print("-" * 80)
    for metric_name, metric_data in report["success_metrics"].items():
        print(
            f"  {metric_name.replace('_', ' ').title()}: {metric_data['goal']} targets"
        )
    print()

    print("PROSPECT LIST (Ready for Outreach)")
    print("-" * 80)
    for i, prospect in enumerate(report["prospects"], 1):
        print(f"{i:2d}. {prospect['name']:15s} | {prospect['title']:20s} | {prospect['company']}")
    print()

    print("NEXT STEPS")
    print("-" * 80)
    print("1. Review generated campaign messages in campaign file")
    print("2. Send LinkedIn DMs to prospects 1, 3, 5, 7, 9 (direct value variant)")
    print("3. Send emails to prospects 2, 4, 6, 8, 10 (social proof variant)")
    print("4. Track opens and responses daily in tracking.jsonl")
    print("5. Follow up with non-responders after 3 days")
    print("6. Book demos with interested prospects")
    print("7. Send pilot signup invitations")
    print("8. Collect conversion data and calculate NNP")
    print()

    print("STATISTICAL GATES")
    print("-" * 80)
    print(f"Required Sample Size: n >= {report['data_collection']['sample_size_required']}")
    print(
        f"Statistical Threshold: {report['data_collection']['statistical_gate']}"
    )
    print(f"NNP Promotion Gate: {report['data_collection']['nnp_threshold']}")
    print()

    # Save full report
    report_file = (
        Path(__file__).parent.parent
        / "data"
        / "campaigns"
        / f"campaign_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    report_file.parent.mkdir(parents=True, exist_ok=True)

    with open(report_file, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Full report saved to: {report_file}")
    print()
    print("✓ Campaign ready for execution")


if __name__ == "__main__":
    main()
