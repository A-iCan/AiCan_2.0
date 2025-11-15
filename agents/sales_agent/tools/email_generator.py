"""
Email Generator Tool: AI-powered personalized email creation.

Architecture inspired by best practices from:
- Salesforce Einstein: Data-driven personalization
- HubSpot: 1:1 personalization at scale (82% conversion improvement)
- AWS SES: Dynamic content generation
- Meta: Hyper-relevant messaging
"""

from typing import Dict, Any, List, Optional
from datetime import datetime


class EmailGenerator:
    """
    Production-grade email generation system.

    Best practices implemented:
    - Hyper-personalization (HubSpot 82% conversion improvement pattern)
    - Context-aware messaging (Meta recommendation system approach)
    - Dynamic content insertion (AWS SES architecture)
    - Transparent data usage (Salesforce ethical AI principles)
    """

    def __init__(self, model_id: str = None):
        """
        Initialize email generator.

        Args:
            model_id: LLM model identifier (template mode if None)
        """
        self.model_id = model_id
        self.template_mode = model_id is None

        # Email templates based on priority/context
        self.templates = self._initialize_templates()

        if self.template_mode:
            print("[EmailGenerator] Running in TEMPLATE mode with dynamic personalization")
        else:
            print(f"[EmailGenerator] Using LLM model: {model_id}")

    def _initialize_templates(self) -> Dict[str, Dict[str, str]]:
        """
        Initialize email templates for different scenarios.

        Following Salesforce best practice: pre-tested templates with
        dynamic content placeholders.
        """
        return {
            "HIGH_PRIORITY_PRICING": {
                "subject": "Quick follow-up: {product} pricing for {company_name}",
                "body": """Hi {contact_name},

I noticed you recently viewed our {product} pricing page{context_signal}. I wanted to reach out personally to see if you have any questions.

{pain_point_address}

Based on your company size ({company_size}) and needs, I believe {product} could deliver significant value. {value_proposition}

Would you be available for a brief 15-minute call this week to discuss how we can help {company_name} achieve {outcome}?

I'm happy to walk you through our pricing tiers and customize a package that fits your {budget_context}.

Best regards,
AiCan Sales Team

P.S. {social_proof}"""
            },
            "MEDIUM_PRIORITY_NURTURE": {
                "subject": "Thought this might interest you, {contact_name}",
                "body": """Hi {contact_name},

I came across {company_name} and saw that you're in the {industry} space. I thought you might find this relevant:

{content_offer}

{pain_point_address}

Many companies in {industry} have found this helpful for {use_case}. {social_proof}

If you'd like to learn more about how {product} can help with {pain_point}, I'm happy to set up a quick call.

Best,
AiCan Sales Team"""
            },
            "DEMO_FOLLOWUP": {
                "subject": "Thanks for your interest in {product}",
                "body": """Hi {contact_name},

Thank you for requesting a demo of {product}! I'm excited to show you how we can help {company_name} {outcome}.

{context_signal}

I've reviewed your company profile and believe our {feature_focus} would be particularly valuable for {use_case}.

{pain_point_address}

I have availability for a demo this week:
- [Time slot 1]
- [Time slot 2]
- [Time slot 3]

Which works best for you?

Looking forward to connecting,
AiCan Sales Team

{social_proof}"""
            },
            "LOW_PRIORITY_NURTURE": {
                "subject": "Quick question, {contact_name}",
                "body": """Hi {contact_name},

I noticed {company_name} operates in {industry}. Many companies in your space struggle with {common_pain_point}.

Is this something you're experiencing?

If so, I'd love to share some insights on how {product} has helped similar companies {outcome}.

Best,
AiCan Sales Team"""
            }
        }

    async def draft_email(
        self,
        lead_data: Dict[str, Any],
        score_details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate personalized email based on lead data and scoring.

        Implements Meta's hyper-relevant messaging approach with HubSpot's
        1:1 personalization at scale methodology.

        Args:
            lead_data: Lead information from CRM
            score_details: Scoring results from LeadScorer

        Returns:
            Email draft with subject, body, metadata
        """
        if self.template_mode:
            return self._template_based_generation(lead_data, score_details)

        # Production implementation would use LLM
        raise NotImplementedError("LLM-based generation pending")

    def _template_based_generation(
        self,
        lead_data: Dict[str, Any],
        score_details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Template-based email generation with dynamic personalization.

        Following AWS SES dynamic content architecture.
        """
        priority = score_details.get("priority", "LOW")
        context_signals = score_details.get("context_signals", [])

        # Select template based on context
        template_key = self._select_template(priority, context_signals, lead_data)
        template = self.templates[template_key]

        # Extract lead information
        company_name = lead_data.get("name", "your company")
        contact_name = self._extract_contact_name(lead_data)
        industry = lead_data.get("industry", "your industry")
        company_size = lead_data.get("company_size", "organization size")
        metadata = lead_data.get("metadata", {})

        # Build dynamic content
        personalization_data = self._build_personalization_data(
            lead_data, score_details, context_signals
        )

        # Populate template
        subject = template["subject"].format(
            contact_name=contact_name,
            company_name=company_name,
            product=personalization_data["product"],
        )

        body = template["body"].format(
            contact_name=contact_name,
            company_name=company_name,
            industry=industry,
            company_size=company_size,
            product=personalization_data["product"],
            context_signal=personalization_data["context_signal"],
            pain_point_address=personalization_data["pain_point_address"],
            value_proposition=personalization_data["value_proposition"],
            outcome=personalization_data["outcome"],
            budget_context=personalization_data["budget_context"],
            social_proof=personalization_data["social_proof"],
            content_offer=personalization_data.get("content_offer", ""),
            use_case=personalization_data["use_case"],
            pain_point=personalization_data["pain_point"],
            common_pain_point=personalization_data.get("common_pain_point", "inefficiency"),
            feature_focus=personalization_data.get("feature_focus", "automation features"),
        )

        return {
            "to": lead_data.get("email"),
            "subject": subject,
            "body": body,
            "template_used": template_key,
            "personalization_score": score_details.get("score", 0),
            "priority": priority,
            "generated_at": datetime.utcnow().isoformat(),
            "metadata": {
                "lead_id": lead_data.get("id"),
                "scoring_details": score_details,
                "personalization_factors": list(personalization_data.keys()),
            }
        }

    def _select_template(
        self,
        priority: str,
        context_signals: List[str],
        lead_data: Dict[str, Any]
    ) -> str:
        """Select appropriate template based on context."""
        # Check for demo request
        for signal in context_signals:
            if "demo" in signal.lower():
                return "DEMO_FOLLOWUP"

        # Check for pricing interest
        for signal in context_signals:
            if "pricing" in signal.lower():
                return "HIGH_PRIORITY_PRICING"

        # Priority-based selection
        if priority == "HIGH":
            return "HIGH_PRIORITY_PRICING"
        elif priority == "MEDIUM":
            return "MEDIUM_PRIORITY_NURTURE"
        else:
            return "LOW_PRIORITY_NURTURE"

    def _extract_contact_name(self, lead_data: Dict[str, Any]) -> str:
        """Extract contact name from lead data."""
        name = lead_data.get("name", "")

        # If company name, use generic greeting
        if any(suffix in name.lower() for suffix in ["inc", "corp", "llc", "ltd", "corporation"]):
            return "there"

        return name.split()[0] if name else "there"

    def _build_personalization_data(
        self,
        lead_data: Dict[str, Any],
        score_details: Dict[str, Any],
        context_signals: List[str]
    ) -> Dict[str, str]:
        """
        Build personalization data for template population.

        Implements HubSpot's hyper-relevant messaging approach.
        """
        metadata = lead_data.get("metadata", {})
        pain_points = metadata.get("pain_points", [])

        # Determine product focus from context
        product = "AI CRM Suite"
        for signal in context_signals:
            if "AI Sales Automation" in signal:
                product = "AI Sales Automation Platform"
            elif "CRM" in signal:
                product = "AI CRM Suite"

        # Build context signal narrative
        context_signal = ""
        if context_signals:
            if len(context_signals) == 1:
                context_signal = f" and {context_signals[0].lower()}"
            else:
                context_signal = f". I also noticed you've {', and '.join(s.lower() for s in context_signals[:2])}"

        # Address pain points
        pain_point_address = ""
        if pain_points:
            primary_pain = pain_points[0]
            if "manual data entry" in primary_pain:
                pain_point_address = "I understand manual data entry can be a significant time drain. Our AI automation handles this automatically, saving teams 15+ hours per week."
            elif "lack of AI automation" in primary_pain:
                pain_point_address = "AI automation is becoming essential for staying competitive. Our platform integrates seamlessly with your existing tools."
            elif "lead qualification" in primary_pain:
                pain_point_address = "Lead qualification is one of the biggest pain points we hear about. Our AI scores and prioritizes leads automatically."
            elif "email personalization" in primary_pain:
                pain_point_address = "Email personalization at scale is challenging. Our AI generates personalized emails that convert 82% better than generic outreach."
            else:
                pain_point_address = f"I noticed {primary_pain} is a challenge for your team. We've helped similar companies solve this."

        # Value proposition based on company size
        company_size = lead_data.get("company_size", "")
        if company_size in ["1000+", "500-1000"]:
            value_proposition = "At enterprise scale, our AI platform has helped companies reduce sales cycle time by 35% while increasing conversion rates."
        elif company_size in ["100-500", "50-100"]:
            value_proposition = "For mid-market companies, we typically see 3-5x ROI within the first quarter."
        else:
            value_proposition = "Our platform is designed to scale with you as you grow."

        # Outcome focus
        outcome = "streamline sales operations and close more deals"
        if "lack of AI automation" in pain_points:
            outcome = "automate repetitive tasks and focus on high-value activities"
        elif "lead qualification" in pain_points:
            outcome = "identify and prioritize your best opportunities automatically"

        # Budget context
        budget_range = metadata.get("budget_range", "Unknown")
        if budget_range in ["100k+", "50k-100k"]:
            budget_context = "goals and scale"
        else:
            budget_context = "budget"

        # Social proof
        social_proof = "Companies like yours have seen 82% improvement in email response rates with our platform."
        if lead_data.get("industry") == "Technology":
            social_proof = "We've helped over 200 technology companies automate their sales workflows."
        elif lead_data.get("industry") == "SaaS":
            social_proof = "SaaS companies using our platform see an average 45% reduction in time-to-close."

        # Use case
        use_case = "improving sales efficiency"
        if pain_points:
            if "manual data entry" in pain_points[0]:
                use_case = "eliminating manual data entry"
            elif "lead qualification" in pain_points[0]:
                use_case = "automating lead qualification"

        return {
            "product": product,
            "context_signal": context_signal,
            "pain_point_address": pain_point_address,
            "value_proposition": value_proposition,
            "outcome": outcome,
            "budget_context": budget_context,
            "social_proof": social_proof,
            "use_case": use_case,
            "pain_point": pain_points[0] if pain_points else "sales inefficiency",
            "content_offer": "📊 New whitepaper: 'AI Sales Automation: 2025 Benchmark Report'",
            "feature_focus": "AI-powered lead qualification",
            "common_pain_point": "manual lead qualification and follow-up",
        }


if __name__ == "__main__":
    import asyncio

    async def test_email_generator():
        """Self-test for email generator."""
        print("--- [EmailGenerator Self-Test] ---\n")

        generator = EmailGenerator()

        # Test 1: High-priority pricing email
        print("[Test 1: High-Priority Pricing Email]")
        lead_1 = {
            "id": "lead_001",
            "name": "Acme Corporation",
            "email": "contact@acme.com",
            "industry": "Technology",
            "company_size": "500-1000",
            "metadata": {
                "budget_range": "50k-100k",
                "pain_points": ["manual data entry", "lack of AI automation"],
            }
        }
        score_1 = {
            "score": 0.85,
            "priority": "HIGH",
            "context_signals": ["Viewed pricing page: /pricing/standard_tier"],
            "recommendation": "Immediate outreach"
        }

        email = await generator.draft_email(lead_1, score_1)
        print(f"To: {email['to']}")
        print(f"Subject: {email['subject']}")
        print(f"Template: {email['template_used']}")
        print(f"Priority: {email['priority']}")
        print("\nBody Preview:")
        print(email['body'][:300] + "...")

        # Test 2: Demo follow-up
        print("\n[Test 2: Demo Follow-Up Email]")
        lead_2 = {
            "id": "lead_002",
            "name": "TechStart Inc",
            "email": "info@techstart.io",
            "industry": "SaaS",
            "company_size": "50-100",
            "metadata": {
                "pain_points": ["lead qualification"],
            }
        }
        score_2 = {
            "score": 0.72,
            "priority": "MEDIUM",
            "context_signals": ["Requested demo for: AI CRM Suite"],
            "recommendation": "Personalized outreach within 24-48 hours"
        }

        email = await generator.draft_email(lead_2, score_2)
        print(f"Subject: {email['subject']}")
        print(f"Template: {email['template_used']}")

        print("\n--- [EmailGenerator Self-Test Complete] ---")

    asyncio.run(test_email_generator())
