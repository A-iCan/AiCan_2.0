"""
Tests for domain models (LeadRecord, OpportunityRecord)
========================================================

Comprehensive test suite for canonical domain models.

Author: Claude Code (CC) - Test Infrastructure
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import sys
from pathlib import Path
from datetime import datetime, timezone

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.domain.models import (
    LeadRecord,
    OpportunityRecord,
    new_lead,
    new_opportunity
)


class TestLeadRecord:
    """Test suite for LeadRecord."""

    def test_new_lead_basic(self):
        """Test basic lead creation."""
        lead = new_lead(
            email="test@example.com",
            name="Test User",
            source="test_suite"
        )

        assert lead.email == "test@example.com"
        assert lead.name == "Test User"
        assert lead.source == "test_suite"
        assert lead.id is not None
        assert len(lead.id) > 0

    def test_new_lead_with_tags(self):
        """Test lead creation with tags."""
        lead = new_lead(
            email="tagged@example.com",
            tags=["customer", "vip"]
        )

        assert "customer" in lead.tags
        assert "vip" in lead.tags
        assert len(lead.tags) == 2

    def test_new_lead_with_metadata(self):
        """Test lead creation with metadata."""
        lead = new_lead(
            email="meta@example.com",
            company="AiCan",
            industry="SaaS"
        )

        assert lead.metadata["company"] == "AiCan"
        assert lead.metadata["industry"] == "SaaS"

    def test_lead_email_validation(self):
        """Test email validation."""
        try:
            lead = new_lead(email="invalid")
            assert False, "Should have raised ValueError for invalid email"
        except ValueError as e:
            assert "Invalid email" in str(e)

    def test_lead_immutability(self):
        """Test that LeadRecord is immutable."""
        lead = new_lead(email="immutable@example.com")

        try:
            lead.email = "changed@example.com"
            assert False, "Should not allow attribute modification"
        except Exception:
            pass  # Expected - frozen dataclass

    def test_lead_with_tag(self):
        """Test adding tag creates new instance."""
        lead = new_lead(email="tag@example.com", tags=["initial"])

        updated = lead.with_tag("added")

        # Original unchanged
        assert "added" not in lead.tags
        assert "initial" in lead.tags

        # New instance has both
        assert "initial" in updated.tags
        assert "added" in updated.tags

    def test_lead_with_metadata(self):
        """Test updating metadata creates new instance."""
        lead = new_lead(email="meta@example.com", company="OldCo")

        updated = lead.with_metadata(company="NewCo", plan="pro")

        # Original unchanged
        assert lead.metadata["company"] == "OldCo"
        assert "plan" not in lead.metadata

        # New instance updated
        assert updated.metadata["company"] == "NewCo"
        assert updated.metadata["plan"] == "pro"

    def test_lead_to_dict(self):
        """Test serialization to dict."""
        lead = new_lead(
            email="serialize@example.com",
            name="Serialize Test",
            tags=["test"]
        )

        data = lead.to_dict()

        assert data["email"] == "serialize@example.com"
        assert data["name"] == "Serialize Test"
        assert "test" in data["tags"]
        assert "created_at" in data
        assert "id" in data

    def test_lead_from_dict(self):
        """Test deserialization from dict."""
        original = new_lead(email="deserialize@example.com", name="Test")
        data = original.to_dict()

        restored = LeadRecord.from_dict(data)

        assert restored.email == original.email
        assert restored.name == original.name
        assert restored.id == original.id

    def test_lead_roundtrip(self):
        """Test serialize -> deserialize roundtrip."""
        original = new_lead(
            email="roundtrip@example.com",
            name="Roundtrip Test",
            source="test",
            tags=["tag1", "tag2"],
            custom_field="custom_value"
        )

        # Roundtrip
        data = original.to_dict()
        restored = LeadRecord.from_dict(data)

        assert restored.email == original.email
        assert restored.name == original.name
        assert restored.source == original.source
        assert restored.tags == original.tags
        assert restored.metadata == original.metadata


class TestOpportunityRecord:
    """Test suite for OpportunityRecord."""

    def test_new_opportunity_basic(self):
        """Test basic opportunity creation."""
        opp = new_opportunity(
            lead_id="lead-123",
            stage="qualified",
            product_sku="aican-pro"
        )

        assert opp.lead_id == "lead-123"
        assert opp.stage == "qualified"
        assert opp.product_sku == "aican-pro"
        assert opp.id is not None

    def test_new_opportunity_with_value(self):
        """Test opportunity with estimated value."""
        opp = new_opportunity(
            lead_id="lead-456",
            estimated_value_usd=99.99,
            probability=0.7
        )

        assert opp.estimated_value_usd == 99.99
        assert opp.probability == 0.7

    def test_opportunity_probability_validation(self):
        """Test probability range validation."""
        # Valid probabilities
        opp1 = new_opportunity(lead_id="lead-1", probability=0.0)
        assert opp1.probability == 0.0

        opp2 = new_opportunity(lead_id="lead-2", probability=1.0)
        assert opp2.probability == 1.0

        # Invalid probabilities
        try:
            new_opportunity(lead_id="lead-3", probability=1.5)
            assert False, "Should raise ValueError for probability > 1"
        except ValueError as e:
            assert "between 0 and 1" in str(e)

        try:
            new_opportunity(lead_id="lead-4", probability=-0.1)
            assert False, "Should raise ValueError for probability < 0"
        except ValueError as e:
            assert "between 0 and 1" in str(e)

    def test_opportunity_advance_stage(self):
        """Test stage advancement."""
        opp = new_opportunity(lead_id="lead-123", stage="new")

        qualified = opp.advance_stage("qualified", "Validated fit")

        # Original unchanged
        assert opp.stage == "new"
        assert "Validated fit" not in opp.notes

        # New instance updated
        assert qualified.stage == "qualified"
        assert "Validated fit" in qualified.notes

    def test_opportunity_advance_to_closed_won(self):
        """Test closing opportunity sets closed_at."""
        opp = new_opportunity(lead_id="lead-123", stage="negotiation")

        closed = opp.advance_stage("closed_won", "Deal closed!")

        assert closed.stage == "closed_won"
        assert closed.closed_at is not None
        assert "Deal closed!" in closed.notes

    def test_opportunity_advance_to_closed_lost(self):
        """Test losing opportunity sets closed_at."""
        opp = new_opportunity(lead_id="lead-123", stage="proposal")

        closed = opp.advance_stage("closed_lost", "Lost to competitor")

        assert closed.stage == "closed_lost"
        assert closed.closed_at is not None
        assert "Lost to competitor" in closed.notes

    def test_opportunity_with_metadata(self):
        """Test updating metadata."""
        opp = new_opportunity(lead_id="lead-123")

        updated = opp.with_metadata(competitor="CompetitorX", deal_size="large")

        # Original unchanged
        assert "competitor" not in opp.metadata

        # New instance updated
        assert updated.metadata["competitor"] == "CompetitorX"
        assert updated.metadata["deal_size"] == "large"

    def test_opportunity_to_dict(self):
        """Test serialization to dict."""
        opp = new_opportunity(
            lead_id="lead-789",
            stage="qualified",
            product_sku="aican-enterprise",
            estimated_value_usd=499.99,
            probability=0.8
        )

        data = opp.to_dict()

        assert data["lead_id"] == "lead-789"
        assert data["stage"] == "qualified"
        assert data["estimated_value_usd"] == 499.99
        assert data["probability"] == 0.8

    def test_opportunity_from_dict(self):
        """Test deserialization from dict."""
        original = new_opportunity(
            lead_id="lead-abc",
            stage="proposal",
            notes="Test notes"
        )
        data = original.to_dict()

        restored = OpportunityRecord.from_dict(data)

        assert restored.lead_id == original.lead_id
        assert restored.stage == original.stage
        assert restored.notes == original.notes

    def test_opportunity_roundtrip(self):
        """Test serialize -> deserialize roundtrip."""
        original = new_opportunity(
            lead_id="lead-roundtrip",
            stage="negotiation",
            product_sku="aican-pro",
            estimated_value_usd=199.99,
            probability=0.65,
            notes="Important deal",
            custom_metric=42
        )

        # Roundtrip
        data = original.to_dict()
        restored = OpportunityRecord.from_dict(data)

        assert restored.lead_id == original.lead_id
        assert restored.stage == original.stage
        assert restored.product_sku == original.product_sku
        assert restored.estimated_value_usd == original.estimated_value_usd
        assert restored.probability == original.probability
        assert restored.notes == original.notes
        assert restored.metadata == original.metadata


class TestIntegration:
    """Integration tests for lead + opportunity workflow."""

    def test_lead_to_opportunity_workflow(self):
        """Test creating lead and then opportunity."""
        # Create lead
        lead = new_lead(
            email="customer@example.com",
            name="Jane Doe",
            source="website_form"
        )

        # Create opportunity for this lead
        opp = new_opportunity(
            lead_id=lead.id,
            stage="new",
            product_sku="aican-starter",
            estimated_value_usd=49.99
        )

        assert opp.lead_id == lead.id

        # Advance through stages
        qualified = opp.advance_stage("qualified", "Demo completed")
        proposal = qualified.advance_stage("proposal", "Sent pricing")
        won = proposal.advance_stage("closed_won", "Contract signed!")

        assert won.stage == "closed_won"
        assert won.closed_at is not None

        # Tag lead as customer
        customer_lead = lead.with_tag("paying_customer")
        assert "paying_customer" in customer_lead.tags


# Run tests if executed directly
if __name__ == "__main__":
    import traceback

    test_classes = [TestLeadRecord, TestOpportunityRecord, TestIntegration]
    total_tests = 0
    passed_tests = 0
    failed_tests = 0

    for test_class in test_classes:
        print(f"\n{'=' * 80}")
        print(f"Running {test_class.__name__}")
        print('=' * 80)

        test_instance = test_class()
        test_methods = [m for m in dir(test_instance) if m.startswith("test_")]

        for test_method in test_methods:
            total_tests += 1
            test_name = test_method.replace("_", " ").title()

            try:
                getattr(test_instance, test_method)()
                print(f"✅ {test_name}")
                passed_tests += 1
            except Exception as e:
                print(f"❌ {test_name}")
                print(f"   Error: {str(e)}")
                traceback.print_exc()
                failed_tests += 1

    print(f"\n{'=' * 80}")
    print("SUMMARY")
    print('=' * 80)
    print(f"Total: {total_tests}")
    print(f"Passed: {passed_tests} ✅")
    print(f"Failed: {failed_tests} ❌")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")

    sys.exit(0 if failed_tests == 0 else 1)
