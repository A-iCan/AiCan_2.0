"""
Tests for canonical domain models (LeadRecord and OpportunityRecord).

Ensures all agents have a consistent, validated schema for leads and opportunities.
"""

import pytest
from datetime import datetime, timezone
from dataclasses import replace

from aican.domain import LeadRecord, OpportunityRecord, new_lead, new_opportunity


class TestLeadRecord:
    """Test suite for LeadRecord domain model."""

    def test_new_lead_creates_valid_record(self):
        """Test that new_lead factory creates a valid LeadRecord with UUID."""
        lead = new_lead(
            email="test@example.com",
            name="Test User",
            source="email_inbound",
            tags=["prospect"]
        )

        assert lead.email == "test@example.com"
        assert lead.name == "Test User"
        assert lead.source == "email_inbound"
        assert "prospect" in lead.tags
        assert lead.id  # UUID should be generated
        assert isinstance(lead.created_at, datetime)

    def test_lead_requires_valid_email(self):
        """Test that LeadRecord validates email format."""
        with pytest.raises(ValueError, match="Invalid email"):
            LeadRecord(
                id="test-id",
                email="not-an-email"  # Missing @
            )

    def test_lead_with_tag_creates_new_instance(self):
        """Test that with_tag creates a new immutable instance."""
        original = new_lead("test@example.com", tags=["tag1"])
        updated = original.with_tag("tag2")

        # Original unchanged
        assert original.tags == ("tag1",)
        # New instance has both tags
        assert updated.tags == ("tag1", "tag2")
        # Different objects
        assert original is not updated

    def test_lead_with_metadata_creates_new_instance(self):
        """Test that with_metadata creates a new immutable instance."""
        original = new_lead("test@example.com", campaign="spring2025")
        updated = original.with_metadata(utm_source="google")

        # Original has first metadata
        assert original.metadata == {"campaign": "spring2025"}
        # New instance has both
        assert updated.metadata == {"campaign": "spring2025", "utm_source": "google"}
        # Different objects
        assert original is not updated

    def test_lead_serialization_roundtrip(self):
        """Test that LeadRecord can serialize/deserialize correctly."""
        original = new_lead(
            email="roundtrip@example.com",
            name="Round Trip",
            source="test",
            tags=["tag1", "tag2"],
            custom_field="value"
        )

        # Serialize to dict
        data = original.to_dict()
        assert data["email"] == "roundtrip@example.com"
        assert data["tags"] == ["tag1", "tag2"]

        # Deserialize from dict
        restored = LeadRecord.from_dict(data)
        assert restored.email == original.email
        assert restored.name == original.name
        assert restored.tags == original.tags
        assert restored.metadata == original.metadata

    def test_lead_tags_are_immutable(self):
        """Test that tags tuple cannot be modified in place."""
        lead = new_lead("test@example.com", tags=["tag1"])

        # Trying to modify should fail (tuples are immutable)
        with pytest.raises(AttributeError):
            lead.tags.append("tag2")


class TestOpportunityRecord:
    """Test suite for OpportunityRecord domain model."""

    def test_new_opportunity_creates_valid_record(self):
        """Test that new_opportunity factory creates a valid OpportunityRecord."""
        opp = new_opportunity(
            lead_id="lead-123",
            stage="qualified",
            product_sku="aican-pro",
            estimated_value_usd=49.99,
            probability=0.7
        )

        assert opp.lead_id == "lead-123"
        assert opp.stage == "qualified"
        assert opp.product_sku == "aican-pro"
        assert opp.estimated_value_usd == 49.99
        assert opp.probability == 0.7
        assert opp.id  # UUID should be generated
        assert isinstance(opp.created_at, datetime)

    def test_opportunity_validates_probability_range(self):
        """Test that OpportunityRecord validates probability is between 0 and 1."""
        with pytest.raises(ValueError, match="Probability must be between 0 and 1"):
            OpportunityRecord(
                id="test-id",
                lead_id="lead-123",
                stage="new",
                probability=1.5  # Invalid: > 1.0
            )

        with pytest.raises(ValueError, match="Probability must be between 0 and 1"):
            OpportunityRecord(
                id="test-id",
                lead_id="lead-123",
                stage="new",
                probability=-0.1  # Invalid: < 0.0
            )

    def test_opportunity_advance_stage_creates_new_instance(self):
        """Test that advance_stage creates a new immutable instance."""
        original = new_opportunity(lead_id="lead-123", stage="new")
        updated = original.advance_stage("qualified", "Validated fit with customer needs")

        # Original unchanged
        assert original.stage == "new"
        assert "" in original.notes

        # New instance updated
        assert updated.stage == "qualified"
        assert "Validated fit" in updated.notes
        assert original is not updated

    def test_opportunity_auto_closes_on_closed_stage(self):
        """Test that closed_at is set automatically when stage becomes closed_*."""
        opp = new_opportunity(lead_id="lead-123", stage="negotiation")
        assert opp.closed_at is None

        # Advance to closed_won
        closed = opp.advance_stage("closed_won", "Deal signed!")
        assert closed.closed_at is not None
        assert isinstance(closed.closed_at, datetime)

    def test_opportunity_serialization_roundtrip(self):
        """Test that OpportunityRecord can serialize/deserialize correctly."""
        original = new_opportunity(
            lead_id="lead-456",
            stage="proposal",
            product_sku="aican-enterprise",
            estimated_value_usd=499.99,
            probability=0.5,
            custom_tracking="Q1-2025"
        )

        # Serialize to dict
        data = original.to_dict()
        assert data["lead_id"] == "lead-456"
        assert data["stage"] == "proposal"

        # Deserialize from dict
        restored = OpportunityRecord.from_dict(data)
        assert restored.lead_id == original.lead_id
        assert restored.stage == original.stage
        assert restored.estimated_value_usd == original.estimated_value_usd
        assert restored.metadata == original.metadata


class TestIntegration:
    """Integration tests for Lead + Opportunity workflow."""

    def test_typical_sales_flow(self):
        """Test a typical sales pipeline flow with Lead → Opportunity."""
        # 1. Create a lead from email
        lead = new_lead(
            email="prospect@bigcorp.com",
            name="Jane Prospect",
            source="email_inbound",
            tags=["enterprise"]
        )
        assert lead.email == "prospect@bigcorp.com"

        # 2. Create an opportunity for this lead
        opp = new_opportunity(
            lead_id=lead.id,
            stage="new",
            product_sku="aican-enterprise",
            estimated_value_usd=999.99,
            probability=0.1
        )
        assert opp.lead_id == lead.id

        # 3. Qualify the opportunity
        qualified_opp = opp.advance_stage("qualified", "Had discovery call, good fit")
        assert qualified_opp.stage == "qualified"
        assert "discovery call" in qualified_opp.notes

        # 4. Send proposal
        proposal_opp = qualified_opp.advance_stage("proposal", "Sent pricing deck")
        assert proposal_opp.stage == "proposal"

        # 5. Close the deal
        won_opp = proposal_opp.advance_stage("closed_won", "Contract signed!")
        assert won_opp.stage == "closed_won"
        assert won_opp.closed_at is not None

        # 6. Update lead with "customer" tag
        customer_lead = lead.with_tag("customer")
        assert "customer" in customer_lead.tags
        assert "enterprise" in customer_lead.tags  # Original tags preserved

    def test_lead_and_opportunity_can_be_serialized_together(self):
        """Test that Lead and Opportunity can be persisted together."""
        lead = new_lead("test@example.com", name="Test")
        opp = new_opportunity(lead_id=lead.id, stage="new")

        # Simulate persistence (e.g., to Notion, database, JSON)
        pipeline_state = {
            "lead": lead.to_dict(),
            "opportunity": opp.to_dict()
        }

        # Verify round-trip
        restored_lead = LeadRecord.from_dict(pipeline_state["lead"])
        restored_opp = OpportunityRecord.from_dict(pipeline_state["opportunity"])

        assert restored_lead.email == lead.email
        assert restored_opp.lead_id == opp.lead_id
        assert restored_opp.lead_id == restored_lead.id  # Relationship preserved
