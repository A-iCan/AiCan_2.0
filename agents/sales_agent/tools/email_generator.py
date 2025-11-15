"""
EmailGenerator Tool: Proposal Email Generation

Generates personalized sales proposal emails based on lead scores and pricing data.

In production, this would:
- Use LLM (GPT-4, Claude, Gemini) for personalization
- Integrate with email service (SendGrid, AWS SES, etc.)
- Track open rates, click rates, responses
- A/B test subject lines and content

This stub uses template-based generation for testing.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
from datetime import datetime, timedelta


@dataclass
class EmailProposal:
    """Generated email proposal"""
    to_email: str
    subject: str
    body_text: str
    body_html: str
    lead_id: str
    recommended_tier: str
    pricing: float
    generated_at: str


class EmailGenerator:
    """
    Email proposal generator.

    Generates personalized pricing proposals based on lead qualificationand business context.
    """

    def __init__(self, sender_email: str = "sales@aican.ai", sender_name: str = "AiCan Sales Team"):
        """
        Initialize email generator.

        Args:
            sender_email: From email address
            sender_name: From name
        """
        self.sender_email = sender_email
        self.sender_name = sender_name

        print(f"[EmailGenerator] Initialized (Template Mode)")
        print(f"[EmailGenerator] Sender: {sender_name} <{sender_email}>")

    def generate_proposal(
        self,
        lead_data: Dict[str, Any],
        score_result: Any,  # LeadScoreResult
        pricing_data: Dict[str, Any]
    ) -> EmailProposal:
        """
        Generate personalized proposal email.

        Args:
            lead_data: Lead information from CRM
            score_result: Lead score result from LeadScorer
            pricing_data: Available pricing tiers

        Returns:
            EmailProposal with subject, body, and metadata
        """
        print(f"[EmailGenerator] Generating proposal for lead {lead_data.get('id', 'unknown')}")

        # Determine recommended tier and pricing
        tier_map = {
            'hot': 'premium_tier',     # Hot leads → Premium offering
            'warm': 'standard_tier',   # Warm leads → Standard offering
            'cold': 'starter_tier'     # Cold leads → Entry-level offering
        }

        category = score_result.category
        recommended_tier = tier_map.get(category, 'standard_tier')

        # Get pricing (with fallback)
        tier_pricing = pricing_data.get(recommended_tier, 0)
        if tier_pricing == 0:
            # If exact tier not found, use first available tier
            recommended_tier = list(pricing_data.keys())[0] if pricing_data else 'standard_tier'
            tier_pricing = list(pricing_data.values())[0] if pricing_data else 1000

        # Personalization
        contact_name = lead_data.get('contact_name', 'there')
        company = lead_data.get('company', 'your organization')
        role = lead_data.get('role', 'team member')

        # Generate subject line based on urgency
        if category == 'hot':
            subject = f"Urgent: {company} Pricing Proposal - {recommended_tier.replace('_', ' ').title()}"
        elif category == 'warm':
            subject = f"Custom Pricing Proposal for {company}"
        else:
            subject = f"Introduction to AiCan Platform - Getting Started"

        # Generate email body
        body_text = self._generate_text_body(
            contact_name=contact_name,
            company=company,
            role=role,
            category=category,
            recommended_tier=recommended_tier,
            tier_pricing=tier_pricing,
            score_reason=score_result.reason,
            interest=lead_data.get('interest', '')
        )

        body_html = self._generate_html_body(
            contact_name=contact_name,
            company=company,
            role=role,
            category=category,
            recommended_tier=recommended_tier,
            tier_pricing=tier_pricing,
            score_reason=score_result.reason,
            interest=lead_data.get('interest', '')
        )

        proposal = EmailProposal(
            to_email=lead_data.get('email', 'unknown@example.com'),
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            lead_id=lead_data.get('id', 'unknown'),
            recommended_tier=recommended_tier,
            pricing=tier_pricing,
            generated_at=datetime.now().isoformat()
        )

        print(f"[EmailGenerator] ✅ Proposal generated")
        print(f"[EmailGenerator]   To: {proposal.to_email}")
        print(f"[EmailGenerator]   Subject: {proposal.subject}")
        print(f"[EmailGenerator]   Tier: {recommended_tier} (${tier_pricing}/mo)")

        return proposal

    def _generate_text_body(
        self,
        contact_name: str,
        company: str,
        role: str,
        category: str,
        recommended_tier: str,
        tier_pricing: float,
        score_reason: str,
        interest: str
    ) -> str:
        """Generate plain text email body"""

        # Customize opening based on lead temperature
        if category == 'hot':
            opening = (
                f"Thank you for your urgent inquiry about our {recommended_tier.replace('_', ' ')}. "
                f"I understand you're looking to move quickly, so I've prepared a tailored proposal "
                f"for {company}."
            )
        elif category == 'warm':
            opening = (
                f"Thank you for your interest in AiCan. Based on our understanding of {company}'s needs, "
                f"I've prepared a proposal that I believe will be a strong fit."
            )
        else:
            opening = (
                f"Thank you for exploring AiCan. I wanted to reach out and share how we might be able "
                f"to help {company} achieve its goals."
            )

        # Build proposal body
        tier_name = recommended_tier.replace('_tier', '').replace('_', ' ').title()

        body = f"""Hi {contact_name},

{opening}

**Recommended Plan: {tier_name}**
Monthly Investment: ${tier_pricing:,.2f}

This plan includes:
- Advanced AI-powered automation
- Priority support and onboarding
- Custom integrations tailored to your workflow
- 99.9% uptime SLA
- Dedicated account manager

**Why This Fits {company}:**

Based on your inquiry ("{interest}"), our {tier_name} plan provides the capabilities you're looking for while delivering exceptional ROI.

{score_reason}

**Next Steps:**

1. Schedule a 30-minute discovery call to discuss your specific requirements
2. Review our detailed feature comparison and case studies
3. Start your 14-day free trial (no credit card required)

Would you be available for a brief call this week? I'd love to understand your goals for {company} and ensure this solution is the perfect fit.

Best regards,

{self.sender_name}
{self.sender_email}

P.S. If you'd like to see our platform in action, I can arrange a personalized demo tailored to your industry and use case.
"""

        return body

    def _generate_html_body(
        self,
        contact_name: str,
        company: str,
        role: str,
        category: str,
        recommended_tier: str,
        tier_pricing: float,
        score_reason: str,
        interest: str
    ) -> str:
        """Generate HTML email body (simplified for stub)"""

        # For stub: just wrap text in basic HTML
        # In production: use professional email template with branding

        text_body = self._generate_text_body(
            contact_name, company, role, category,
            recommended_tier, tier_pricing, score_reason, interest
        )

        html = f"""
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #0066cc; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9f9f9; }}
        .tier-highlight {{ background-color: #fff; border-left: 4px solid #0066cc; padding: 15px; margin: 20px 0; }}
        .cta-button {{ background-color: #0066cc; color: white; padding: 12px 30px; text-decoration: none; display: inline-block; margin: 10px 0; }}
        .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>AiCan Pricing Proposal</h1>
        </div>
        <div class="content">
            <pre style="white-space: pre-wrap; font-family: Arial, sans-serif;">{text_body}</pre>
        </div>
        <div class="footer">
            <p>© 2025 AiCan Platform. All rights reserved.</p>
            <p><a href="#">Unsubscribe</a> | <a href="#">Privacy Policy</a></p>
        </div>
    </div>
</body>
</html>
"""

        return html

    def send_email(self, proposal: EmailProposal) -> bool:
        """
        Send email via email service.

        In production: Integrate with SendGrid, AWS SES, etc.
        For stub: Just log it.

        Args:
            proposal: Email proposal to send

        Returns:
            True if sent successfully
        """
        print(f"[EmailGenerator] Sending email to {proposal.to_email}")
        print(f"[EmailGenerator]   Subject: {proposal.subject}")
        print(f"[EmailGenerator]   Tier: {proposal.recommended_tier} (${proposal.pricing}/mo)")

        # In production: API call to email service
        # For stub: simulate send
        print(f"[EmailGenerator] ✅ Email sent successfully (mock)")

        return True


# Self-test block
if __name__ == "__main__":
    print("=" * 70)
    print("EmailGenerator Self-Test")
    print("=" * 70)

    generator = EmailGenerator()

    # Mock lead data
    lead_data = {
        "id": "lead_001_hot",
        "company": "Acme Corp",
        "contact_name": "Jane Smith",
        "email": "jane.smith@acme.com",
        "role": "VP Sales",
        "interest": "Need urgent pricing quote for premium_tier. Want to purchase this week.",
    }

    # Mock score result (simulating LeadScorer output)
    class MockScoreResult:
        def __init__(self):
            self.score = 95.0
            self.category = "hot"
            self.reason = "Lead qualified as HOT. Explicitly mentioned 'premium_tier' pricing tier."
            self.confidence = 0.91

    score_result = MockScoreResult()

    # Mock pricing data
    pricing_data = {
        "starter_tier": 99,
        "standard_tier": 299,
        "premium_tier": 999
    }

    print("\n[Test 1: Generate Hot Lead Proposal]")
    proposal = generator.generate_proposal(lead_data, score_result, pricing_data)
    assert proposal.to_email == "jane.smith@acme.com"
    assert "Urgent" in proposal.subject or "Pricing" in proposal.subject
    assert proposal.recommended_tier == "premium_tier"
    assert proposal.pricing == 999
    print(f"✅ Generated proposal for hot lead")
    print(f"\n--- Email Preview ---")
    print(f"To: {proposal.to_email}")
    print(f"Subject: {proposal.subject}")
    print(f"\n{proposal.body_text[:500]}...")

    print("\n[Test 2: Send Email (Mock)]")
    sent = generator.send_email(proposal)
    assert sent is True
    print(f"✅ Email sent successfully")

    print("\n[Test 3: Warm Lead Proposal]")
    lead_data['interest'] = "Interested in learning about pricing options"
    score_result.category = "warm"
    score_result.score = 55.0

    proposal_warm = generator.generate_proposal(lead_data, score_result, pricing_data)
    assert proposal_warm.recommended_tier == "standard_tier"
    assert proposal_warm.pricing == 299
    print(f"✅ Generated proposal for warm lead")
    print(f"   Tier: {proposal_warm.recommended_tier} (${proposal_warm.pricing}/mo)")

    print("\n" + "=" * 70)
    print("✅ All EmailGenerator tests PASSED!")
    print("=" * 70)
