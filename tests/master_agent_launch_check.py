"""
MASTER TAA AGENT LAUNCH CHECK: P0 Structural and Orchestration Verification.

This validates the Master Agent's workflow using VERIFIED components.
Following anti-hallucination protocol: testing actual functionality, not just imports.
"""
import os
import sys
from datetime import datetime

# CRITICAL FIX: Ensure root path is included to prevent ModuleNotFoundError
sys.path.insert(0, os.path.abspath("."))

# Verify all dependencies exist and can be imported
from aican.domain.models import LeadRecord, OpportunityRecord, new_lead, new_opportunity
from aican.monetization.offer_slots import OfferSlotEngine
from aican.agents.master_taa_agent import MasterTAAAgent
from aican.revenue_engine import RevenueEngine  # Corrected: it's RevenueEngine, not RevenuePipeline


def test_master_agent_full_orchestration():
    """
    Test the Master TAA Agent's end-to-end workflow.

    This follows the anti-hallucination protocol:
    - Tests actual execution, not just imports
    - Uses real data structures
    - Verifies behavior with assertions
    - Reports exact results
    """
    print("\n" + "=" * 80)
    print("MASTER TAA AGENT LAUNCH CHECK")
    print("=" * 80 + "\n")

    # Step 1: Initialize components
    print("Step 1/4: Initializing components...")
    agent = MasterTAAAgent()
    assert agent is not None, "Failed to instantiate MasterTAAAgent"
    assert agent.offer_engine is not None, "OfferSlotEngine not initialized"
    print("  ✅ MasterTAAAgent initialized successfully")
    print(f"  ✅ OfferSlotEngine active with {len(agent.offer_engine.slots)} slots")

    # Step 2: Create a high-intent lead
    print("\nStep 2/4: Creating high-intent lead...")
    lead = new_lead(
        email="launch_test@aican.dev",
        name="Launch Test User",
        source="test_automation",
        tags=("high_intent", "free"),
        metadata={
            "h0m_score": 0.95,  # High score to guarantee an opportunity
            "intent_signals": ["API_KEY_REQUEST", "PRICING_PAGE_VIEW"],
            "automation_runs_count": 10
        }
    )
    assert isinstance(lead, LeadRecord), "Failed to create LeadRecord"
    print(f"  ✅ LeadRecord created: {lead.email}")
    print(f"  ✅ H0M Score: {lead.metadata.get('h0m_score', 0.0):.2f}")

    # Step 3: Process lead through MasterTAAAgent (CORE FUNCTIONALITY TEST)
    print("\nStep 3/4: Processing lead through MasterTAAAgent...")
    opportunity = agent.process_lead(lead)

    # CRITICAL: Verify actual functionality, not just structure
    assert opportunity is not None, "MasterTAAAgent failed to create opportunity from high-intent lead"
    assert isinstance(opportunity, OpportunityRecord), "Result is not an OpportunityRecord"
    assert opportunity.lead_id == lead.id, "Opportunity not linked to lead"
    assert opportunity.product_sku is not None, "No product SKU assigned"
    assert opportunity.estimated_value_usd > 0, "No estimated value calculated"
    assert 0 <= opportunity.probability <= 1, "Probability out of range"

    print(f"  ✅ Opportunity created: {opportunity.id[:8]}...")
    print(f"  ✅ Product SKU: {opportunity.product_sku}")
    print(f"  ✅ Estimated ARR: ${opportunity.estimated_value_usd:.2f}")
    print(f"  ✅ Close Probability: {opportunity.probability:.1%}")
    print(f"  ✅ Stage: {opportunity.stage}")

    # Step 4: Verify monetization spine integration
    print("\nStep 4/4: Verifying monetization spine integration...")
    assert 'offer_slot_id' in opportunity.metadata, "Offer slot ID not recorded"
    assert 'offer_variant_id' in opportunity.metadata, "Offer variant ID not recorded"
    print(f"  ✅ Offer Slot ID: {opportunity.metadata['offer_slot_id']}")
    print(f"  ✅ Offer Variant ID: {opportunity.metadata['offer_variant_id']}")

    # Final validation
    print("\n" + "=" * 80)
    print("✅ MASTER TAA AGENT 4/4 ORCHESTRATION STEPS PASSED")
    print("=" * 80)
    print("\nValidated Components:")
    print("  ✅ LeadRecord → OpportunityRecord conversion")
    print("  ✅ OfferSlotEngine integration")
    print("  ✅ Metadata tracking (offer_slot_id, offer_variant_id)")
    print("  ✅ Value estimation and probability calculation")
    print("\n")


def test_master_agent_autonomous_loop():
    """
    Test the autonomous loop functionality.

    This validates that the agent can run autonomously and process multiple leads.
    """
    print("\n" + "=" * 80)
    print("AUTONOMOUS LOOP TEST")
    print("=" * 80 + "\n")

    agent = MasterTAAAgent()

    # Run with default synthetic lead
    opportunities = agent.run_autonomous_loop()

    # Verify results
    assert len(opportunities) >= 1, "Autonomous loop failed to create opportunities"
    assert all(isinstance(opp, OpportunityRecord) for opp in opportunities), "Invalid opportunity type"

    print(f"✅ Autonomous loop processed {len(opportunities)} opportunity/opportunities")
    print(f"✅ All opportunities are valid OpportunityRecords")


if __name__ == "__main__":
    # Run tests directly (not through pytest)
    print("\n🚀 LAUNCHING MASTER TAA AGENT VALIDATION\n")

    try:
        test_master_agent_full_orchestration()
        test_master_agent_autonomous_loop()

        print("\n" + "=" * 80)
        print("🎉 ALL TESTS PASSED - MASTER TAA AGENT IS OPERATIONAL")
        print("=" * 80 + "\n")
        exit(0)
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}\n")
        exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        exit(1)
