#!/usr/bin/env python3
"""
Functional Tests for SalesAgent

ANTI-HALLUCINATION PROTOCOL:
- Tests ACTUAL instantiation, not mocks
- Tests ACTUAL method calls with REAL data
- Verifies ACTUAL behavior, not just structure
"""

from aican.agents.sales_agent import SalesAgent, LeadSegment, LeadSource


class TestSalesAgentFunctional:
    """Functional tests for SalesAgent using real instantiation"""

    def test_sales_agent_instantiation(self):
        """Verify SalesAgent can be instantiated"""
        agent = SalesAgent()
        assert agent is not None
        assert agent.agent_id == "sales_agent"

    def test_score_lead_high_value_founder(self):
        """Test scoring for high-value founder lead"""
        agent = SalesAgent()

        lead = {
            "email": "john@startup.com",
            "name": "John Doe",
            "company": "StartupCo",
            "role": "Founder & CEO",
            "use_case": "Automate sales workflows with AI agents",
            "source": LeadSource.GUMROAD.value,
        }

        result = agent.score_lead(lead)

        # Verify result structure
        assert result is not None
        assert hasattr(result, "total_score")
        assert hasattr(result, "segment")
        assert hasattr(result, "fit_score")
        assert hasattr(result, "engagement_score")

        # Verify scoring logic
        assert result.total_score > 0
        assert result.total_score <= 100
        assert result.segment == LeadSegment.FOUNDER
        assert result.fit_score > 0
        assert result.engagement_score > 0
        assert result.confidence > 0.5  # Should be confident with full data

        # Verify recommendation
        assert result.recommended_action in [
            "contact_immediately",
            "contact_within_24h",
            "add_to_campaign",
            "nurture_low_priority",
        ]

        print(f"✅ High-value founder scored: {result.total_score:.1f}/100")

    def test_score_lead_developer(self):
        """Test scoring for developer lead"""
        agent = SalesAgent()

        lead = {
            "email": "dev@gmail.com",
            "name": "Developer User",
            "role": "Senior Software Engineer",
            "use_case": "Build automation tools",
            "source": LeadSource.GITHUB.value,
        }

        result = agent.score_lead(lead)

        assert result.total_score > 0
        assert result.segment == LeadSegment.DEVELOPER
        assert result.confidence > 0
        print(f"✅ Developer scored: {result.total_score:.1f}/100")

    def test_score_lead_minimal_data(self):
        """Test scoring with minimal data (just email)"""
        agent = SalesAgent()

        lead = {
            "email": "unknown@example.com",
        }

        result = agent.score_lead(lead)

        # Should still return valid result, but lower score and confidence
        assert result is not None
        assert result.total_score >= 0
        assert result.confidence < 0.5  # Low confidence with minimal data
        print(f"✅ Minimal lead scored: {result.total_score:.1f}/100 (low confidence)")

    def test_score_lead_enterprise(self):
        """Test scoring for enterprise lead"""
        agent = SalesAgent()

        lead = {
            "email": "director@bigcorp.com",
            "name": "Enterprise User",
            "company": "BigCorp Inc",
            "role": "Director of Engineering",
            "use_case": "Enterprise workflow automation",
            "source": LeadSource.REFERRAL.value,
        }

        result = agent.score_lead(lead)

        assert result.segment == LeadSegment.ENTERPRISE
        assert result.total_score > 50  # Should be high for enterprise
        print(f"✅ Enterprise lead scored: {result.total_score:.1f}/100")

    def test_score_lead_unqualified(self):
        """Test scoring for low-quality lead"""
        agent = SalesAgent()

        lead = {
            "email": "test@test.com",
            "source": LeadSource.UNKNOWN.value,
        }

        result = agent.score_lead(lead)

        assert result.total_score < 50  # Low score
        assert result.segment == LeadSegment.UNQUALIFIED
        assert result.recommended_action == "nurture_low_priority"
        print(f"✅ Unqualified lead scored: {result.total_score:.1f}/100")

    def test_score_multiple_leads(self):
        """Test scoring multiple leads in sequence"""
        agent = SalesAgent()

        leads = [
            {"email": "founder1@startup.com", "role": "CEO", "source": "gumroad"},
            {"email": "dev1@gmail.com", "role": "Developer", "source": "github"},
            {"email": "spam@example.com", "source": "unknown"},
        ]

        results = [agent.score_lead(lead) for lead in leads]

        assert len(results) == 3
        assert all(r.total_score >= 0 for r in results)
        assert all(r.total_score <= 100 for r in results)

        # Verify ordering (founder should score higher than spam)
        assert results[0].total_score > results[2].total_score

        print(f"✅ Multiple leads scored successfully")

    def test_capabilities_defined(self):
        """Verify agent capabilities are properly defined"""
        agent = SalesAgent()
        capabilities = agent.capabilities

        assert "lead_scoring" in capabilities
        assert "segmentation" in capabilities
        assert capabilities["lead_scoring"] > 0.5
        assert capabilities["segmentation"] > 0.5

        print(f"✅ Agent capabilities defined: {list(capabilities.keys())}")


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestSalesAgentFunctional()
    test_methods = [m for m in dir(test_instance) if m.startswith("test_")]
    for method_name in test_methods:
        print(f"\nRunning {method_name}...")
        getattr(test_instance, method_name)()
    print("\n✅ All SalesAgent tests passed!")
