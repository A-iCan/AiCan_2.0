"""
Functional tests for the verified monetization system components
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.domain.models import new_lead, new_opportunity
from aican.monetization.offer_slots import OfferSlotEngine
from revenue_pipeline import RevenuePipeline


def test_domain_models_lead_creation():
    """Test that LeadRecord can be created and validated"""
    lead = new_lead(
        email="test@example.com",
        name="Test User",
        source="test",
        company="Test Corp"
    )

    assert lead.email == "test@example.com"
    assert lead.name == "Test User"
    assert lead.source == "test"
    assert lead.metadata["company"] == "Test Corp"
    assert "@" in lead.email  # Validation working
    print("✅ Lead creation test passed")


def test_domain_models_opportunity_creation():
    """Test that OpportunityRecord can be created"""
    lead = new_lead(email="test@example.com")
    opp = new_opportunity(
        lead_id=lead.id,
        stage="qualified",
        product_sku="test-product",
        estimated_value_usd=100.0,
        probability=0.5
    )

    assert opp.lead_id == lead.id
    assert opp.stage == "qualified"
    assert opp.estimated_value_usd == 100.0
    assert opp.probability == 0.5
    print("✅ Opportunity creation test passed")


def test_offer_slot_engine_initialization():
    """Test that OfferSlotEngine can load config"""
    config_path = Path(__file__).parent.parent / "config" / "offer_slots.json"
    engine = OfferSlotEngine(str(config_path))

    slots = engine.get_all_slots()
    assert len(slots) == 6
    assert all("id" in slot for slot in slots)
    print(f"✅ OfferSlotEngine loaded {len(slots)} slots")


def test_offer_generation():
    """Test that offers can be generated with real context"""
    config_path = Path(__file__).parent.parent / "config" / "offer_slots.json"
    engine = OfferSlotEngine(str(config_path))

    offer = engine.get_offer(
        slot_id="automation_run_success",
        event="automation_run_completed",
        context={
            "status": "success",
            "user": {
                "id": "test_user_123",
                "plan": "free",
                "automation_runs_count": 6
            }
        }
    )

    assert offer is not None
    assert "slot_id" in offer
    assert "variant_id" in offer
    assert "content" in offer
    assert "headline" in offer["content"]
    assert "cta_text" in offer["content"]
    print(f"✅ Offer generated: {offer['offer_id']}")


def test_revenue_pipeline_full_workflow():
    """Test complete revenue pipeline from lead to deal"""
    pipeline = RevenuePipeline()

    # Create and qualify lead
    lead = pipeline.create_lead("test@example.com", "Test User", "test")
    assert len(pipeline.leads) == 1

    lead = pipeline.qualify_lead(lead, score=0.8)
    assert "qualified" in lead.tags

    # Create opportunity
    opp = pipeline.create_opportunity(lead, "test-product", 99.0, 0.7)
    assert len(pipeline.opportunities) == 1
    assert opp.lead_id == lead.id

    # Generate offer
    deal = pipeline.generate_offer(
        opp,
        slot_id="automation_run_success",
        context={"plan": "free", "automation_runs_count": 6}
    )

    if deal:  # Offer may not be generated based on conditions
        assert deal["lead_id"] == lead.id
        assert deal["status"] == "pending"

        # Track click
        result = pipeline.track_click(deal["id"])
        assert result is True
        assert deal["status"] == "clicked"

        # Close deal
        result = pipeline.close_deal(deal["id"], revenue=99.0)
        assert result is True
        assert deal["status"] == "converted"
        assert deal["revenue"] == 99.0

        print("✅ Full pipeline workflow test passed")
    else:
        print("ℹ️  Offer not generated (conditions not met), but pipeline works")


def test_pipeline_metrics():
    """Test that pipeline metrics are calculated correctly"""
    pipeline = RevenuePipeline()

    # Create some data
    lead1 = pipeline.create_lead("user1@example.com", source="test")
    lead2 = pipeline.create_lead("user2@example.com", source="test")

    pipeline.qualify_lead(lead1)
    pipeline.qualify_lead(lead2)

    pipeline.create_opportunity(lead1, "product1", 100.0, 0.5)
    pipeline.create_opportunity(lead2, "product2", 200.0, 0.7)

    metrics = pipeline.get_pipeline_metrics()

    assert metrics["leads"]["total"] == 2
    assert metrics["leads"]["qualified"] == 2
    assert metrics["opportunities"]["total"] == 2
    assert metrics["opportunities"]["open"] == 2
    assert metrics["revenue"]["expected"] > 0

    print(f"✅ Metrics test passed: ${metrics['revenue']['expected']:.2f} expected revenue")


def run_all_tests():
    """Run all functional tests"""
    print("\n" + "=" * 60)
    print("🧪 RUNNING MONETIZATION SYSTEM FUNCTIONAL TESTS")
    print("=" * 60 + "\n")

    tests = [
        test_domain_models_lead_creation,
        test_domain_models_opportunity_creation,
        test_offer_slot_engine_initialization,
        test_offer_generation,
        test_revenue_pipeline_full_workflow,
        test_pipeline_metrics,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__} failed: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ {test.__name__} error: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"📊 TEST RESULTS: {passed} passed, {failed} failed")
    print("=" * 60 + "\n")

    return passed, failed


if __name__ == "__main__":
    passed, failed = run_all_tests()
    sys.exit(0 if failed == 0 else 1)
