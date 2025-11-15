"""
Lead Scorer Tool: AI-powered lead qualification and prioritization.

Architecture inspired by Microsoft Dynamics 365 Sales Qualification Agent:
- Automated lead research and scoring
- Ideal customer profile matching
- Context-aware prioritization
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta


class LeadScorer:
    """
    Production-grade lead scoring system.

    Best practices implemented:
    - Multi-factor scoring (Meta's recommendation system approach)
    - Behavioral analysis (AWS personalization patterns)
    - Transparent reasoning (Salesforce Einstein principles)
    """

    def __init__(self, model_id: str = None):
        """
        Initialize lead scorer.

        Args:
            model_id: ML model identifier (stub mode if None)
        """
        self.model_id = model_id
        self.stub_mode = model_id is None

        # Ideal Customer Profile (ICP) weights
        self.icp_weights = {
            "company_size": 0.25,
            "budget_fit": 0.30,
            "engagement_recency": 0.20,
            "pain_point_match": 0.15,
            "decision_timeline": 0.10,
        }

        if self.stub_mode:
            print("[LeadScorer] Running in STUB mode with rule-based scoring")
        else:
            print(f"[LeadScorer] Using ML model: {model_id}")

    async def score_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Score a lead against ideal customer profile.

        Args:
            lead_data: Lead information from CRM

        Returns:
            Scoring result with score (0-1), reason, and recommendations
        """
        if self.stub_mode:
            return self._rule_based_score(lead_data)

        # Production implementation would use ML model
        raise NotImplementedError("Production ML scoring pending")

    def _rule_based_score(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Rule-based scoring for stub/testing.

        Implements transparent scoring logic following Salesforce Einstein principles.
        """
        scores = {}
        reasons = []

        # Company size scoring
        company_size = lead_data.get("company_size", "Unknown")
        if company_size in ["500-1000", "1000+"]:
            scores["company_size"] = 1.0
            reasons.append(f"Enterprise size ({company_size})")
        elif company_size in ["100-500", "50-100"]:
            scores["company_size"] = 0.7
            reasons.append(f"Mid-market size ({company_size})")
        else:
            scores["company_size"] = 0.3
            reasons.append(f"Small company size ({company_size})")

        # Budget fit scoring
        metadata = lead_data.get("metadata", {})
        budget = metadata.get("budget_range", "Unknown")
        if budget in ["100k+", "50k-100k"]:
            scores["budget_fit"] = 1.0
            reasons.append(f"Strong budget fit ({budget})")
        elif budget in ["25k-50k", "10k-25k"]:
            scores["budget_fit"] = 0.6
            reasons.append(f"Moderate budget ({budget})")
        else:
            scores["budget_fit"] = 0.2
            reasons.append(f"Limited budget ({budget})")

        # Engagement recency (AWS personalization pattern)
        last_interaction = lead_data.get("last_interaction")
        if last_interaction:
            try:
                last_dt = datetime.fromisoformat(last_interaction.replace('Z', '+00:00'))
                days_ago = (datetime.now(last_dt.tzinfo) - last_dt).days

                if days_ago <= 3:
                    scores["engagement_recency"] = 1.0
                    reasons.append(f"Very recent engagement ({days_ago}d ago)")
                elif days_ago <= 7:
                    scores["engagement_recency"] = 0.7
                    reasons.append(f"Recent engagement ({days_ago}d ago)")
                else:
                    scores["engagement_recency"] = 0.3
                    reasons.append(f"Older engagement ({days_ago}d ago)")
            except Exception:
                scores["engagement_recency"] = 0.5
        else:
            scores["engagement_recency"] = 0.0
            reasons.append("No recent engagement")

        # Pain point matching
        pain_points = metadata.get("pain_points", [])
        relevant_pain_points = ["manual data entry", "lack of AI automation",
                               "lead qualification", "email personalization"]
        matches = len([p for p in pain_points if p in relevant_pain_points])

        if matches >= 2:
            scores["pain_point_match"] = 1.0
            reasons.append(f"Strong pain point alignment ({matches} matches)")
        elif matches == 1:
            scores["pain_point_match"] = 0.6
            reasons.append(f"Some pain point alignment ({matches} match)")
        else:
            scores["pain_point_match"] = 0.2
            reasons.append("Limited pain point alignment")

        # Decision timeline
        timeline = metadata.get("decision_timeline", "Unknown")
        if timeline == "Immediate":
            scores["decision_timeline"] = 1.0
            reasons.append("Immediate decision timeline")
        elif "Q1" in timeline or "Q2" in timeline:
            scores["decision_timeline"] = 0.7
            reasons.append(f"Near-term timeline ({timeline})")
        else:
            scores["decision_timeline"] = 0.3
            reasons.append(f"Distant timeline ({timeline})")

        # Calculate weighted score
        total_score = sum(
            scores.get(factor, 0) * weight
            for factor, weight in self.icp_weights.items()
        )

        # Determine priority and recommendations
        if total_score >= 0.75:
            priority = "HIGH"
            recommendation = "Immediate outreach with executive-level messaging"
        elif total_score >= 0.50:
            priority = "MEDIUM"
            recommendation = "Personalized outreach within 24-48 hours"
        else:
            priority = "LOW"
            recommendation = "Nurture campaign enrollment"

        # Analyze interaction history for context
        interaction_history = lead_data.get("interaction_history", [])
        context_signals = []

        for interaction in interaction_history:
            if interaction.get("type") == "website_visit":
                page = interaction.get("page", "")
                if "pricing" in page:
                    context_signals.append(f"Viewed pricing page: {page}")
            elif interaction.get("type") == "demo_request":
                product = interaction.get("product", "")
                context_signals.append(f"Requested demo for: {product}")
            elif interaction.get("type") == "whitepaper_download":
                topic = interaction.get("topic", "")
                context_signals.append(f"Downloaded whitepaper: {topic}")

        return {
            "score": round(total_score, 3),
            "priority": priority,
            "scores_breakdown": scores,
            "reasoning": reasons,
            "context_signals": context_signals,
            "recommendation": recommendation,
            "scored_at": datetime.utcnow().isoformat(),
        }


if __name__ == "__main__":
    import asyncio

    async def test_lead_scorer():
        """Self-test for lead scorer."""
        print("--- [LeadScorer Self-Test] ---\n")

        scorer = LeadScorer()

        # Test high-value lead
        print("[Test 1: High-Value Lead]")
        high_value_lead = {
            "id": "lead_001",
            "name": "Acme Corporation",
            "company_size": "500-1000",
            "last_interaction": datetime.utcnow().isoformat(),
            "interaction_history": [
                {"type": "website_visit", "page": "/pricing/standard_tier"},
                {"type": "demo_request", "product": "AI CRM Suite"},
            ],
            "metadata": {
                "budget_range": "50k-100k",
                "decision_timeline": "Q1 2026",
                "pain_points": ["manual data entry", "lack of AI automation"],
            }
        }

        result = await scorer.score_lead(high_value_lead)
        print(f"Score: {result['score']:.3f} ({result['priority']})")
        print(f"Reasoning: {', '.join(result['reasoning'])}")
        print(f"Recommendation: {result['recommendation']}")

        # Test low-value lead
        print("\n[Test 2: Low-Value Lead]")
        low_value_lead = {
            "id": "lead_004",
            "name": "Small Biz",
            "company_size": "1-10",
            "last_interaction": (datetime.utcnow() - timedelta(days=30)).isoformat(),
            "interaction_history": [],
            "metadata": {
                "budget_range": "Unknown",
                "decision_timeline": "Unknown",
                "pain_points": [],
            }
        }

        result = await scorer.score_lead(low_value_lead)
        print(f"Score: {result['score']:.3f} ({result['priority']})")
        print(f"Reasoning: {', '.join(result['reasoning'])}")
        print(f"Recommendation: {result['recommendation']}")

        print("\n--- [LeadScorer Self-Test Complete] ---")

    asyncio.run(test_lead_scorer())
