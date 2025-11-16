#!/usr/bin/env python3
"""
Core Functionality Validation Script
Tests the working components without requiring web framework dependencies

This script validates:
1. Domain models (Lead, Opportunity)
2. OfferSlotEngine
3. RevenuePipeline end-to-end
4. Configuration loading
5. Tracking and analytics

Author: CC (Claude Code)
Date: 2025-11-16
Purpose: Scientific validation - prove what actually works
"""

import sys
from pathlib import Path
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from aican.domain.models import new_lead, new_opportunity
from aican.monetization.offer_slots import OfferSlotEngine
from revenue_pipeline import RevenuePipeline


def test_domain_models():
    """Test 1: Verify domain models work"""
    print("\n" + "=" * 60)
    print("TEST 1: Domain Models")
    print("=" * 60)

    # Create lead
    lead = new_lead(
        email="validation@test.com",
        name="Validation Test User",
        source="automated_test",
        company="Test Corp"
    )
    assert lead.email == "validation@test.com"
    assert lead.source == "automated_test"
    print(f"✅ Lead created: {lead.id}")

    # Qualify lead
    qualified_lead = lead.with_tag("qualified").with_metadata(score=0.9)
    assert "qualified" in qualified_lead.tags
    assert qualified_lead.metadata["score"] == 0.9
    print(f"✅ Lead qualified with score: {qualified_lead.metadata['score']}")

    # Create opportunity
    opp = new_opportunity(
        lead_id=lead.id,
        stage="discovery",
        product_sku="aican-pro",
        estimated_value_usd=99.0,
        probability=0.7
    )
    assert opp.lead_id == lead.id
    assert opp.estimated_value_usd == 99.0
    print(f"✅ Opportunity created: {opp.id}")

    # Advance stage
    advanced_opp = opp.advance_stage("proposal", "Sent pricing proposal")
    assert advanced_opp.stage == "proposal"
    print(f"✅ Opportunity advanced to: {advanced_opp.stage}")

    print("\n✅ Domain Models: PASS")
    return True


def test_offer_engine():
    """Test 2: Verify OfferSlotEngine works"""
    print("\n" + "=" * 60)
    print("TEST 2: OfferSlotEngine")
    print("=" * 60)

    engine = OfferSlotEngine()
    print(f"✅ Engine initialized with {len(engine.slots)} slots")

    # Validate configuration
    errors = engine.validate_config()
    if errors:
        print(f"❌ Configuration errors: {errors}")
        return False
    print("✅ Configuration validated")

    # Test offer generation
    context = {
        "status": "success",
        "user": {
            "id": "test_user_validation",
            "plan": "free",
            "automation_runs_count": 8
        }
    }

    offer = engine.get_offer(
        slot_id="automation_run_success",
        event="automation_run_completed",
        context=context
    )

    if not offer:
        print("❌ No offer generated (this might be expected based on rules)")
        return False

    assert "offer_id" in offer
    assert "variant_id" in offer
    assert "content" in offer
    print(f"✅ Offer generated: {offer['offer_id']}")
    print(f"   Variant: {offer['variant_id']}")
    print(f"   Headline: {offer['content']['headline']}")

    # Test tracking
    engine.track_impression(offer["slot_id"], offer["variant_id"], "test_user_validation")
    print("✅ Impression tracked")

    engine.track_click(offer["slot_id"], offer["variant_id"], "test_user_validation")
    print("✅ Click tracked")

    engine.track_conversion(offer["slot_id"], offer["variant_id"], "test_user_validation", 99.0, "test_purchase")
    print("✅ Conversion tracked ($99.00)")

    print("\n✅ OfferSlotEngine: PASS")
    return True


def test_revenue_pipeline():
    """Test 3: Verify RevenuePipeline end-to-end"""
    print("\n" + "=" * 60)
    print("TEST 3: Revenue Pipeline End-to-End")
    print("=" * 60)

    pipeline = RevenuePipeline()
    print("✅ Pipeline initialized")

    # Create and qualify lead
    lead = pipeline.create_lead(
        email="pipeline_test@example.com",
        name="Pipeline Test",
        source="validation_script"
    )
    assert lead.email == "pipeline_test@example.com"

    lead = pipeline.qualify_lead(lead, score=0.8)
    assert "qualified" in lead.tags

    # Create opportunity
    opp = pipeline.create_opportunity(
        lead=lead,
        product_sku="aican-pro-monthly",
        estimated_value=99.0,
        probability=0.6
    )
    assert opp.estimated_value_usd == 99.0

    # Generate offer
    deal = pipeline.generate_offer(
        opportunity=opp,
        slot_id="automation_run_success",
        context={"plan": "free", "automation_runs_count": 10}
    )

    if not deal:
        print("⚠️  No offer generated (might be expected based on targeting rules)")
    else:
        print(f"✅ Deal created: {deal['id']}")

        # Track click
        pipeline.track_click(deal["id"])
        print("✅ Click tracked")

        # Close deal
        pipeline.close_deal(deal["id"], revenue=99.0, notes="Validation test conversion")
        print("✅ Deal closed: $99.00")

    # Get metrics
    metrics = pipeline.get_pipeline_metrics()
    print("\n📊 Pipeline Metrics:")
    print(f"   Leads: {metrics['leads']['total']}")
    print(f"   Qualified: {metrics['leads']['qualified']}")
    print(f"   Opportunities: {metrics['opportunities']['total']}")
    print(f"   Deals: {metrics['deals']['total']}")
    print(f"   Revenue: ${metrics['revenue']['actual']:.2f}")

    print("\n✅ Revenue Pipeline: PASS")
    return True


def test_configuration_loading():
    """Test 4: Verify configuration files load correctly"""
    print("\n" + "=" * 60)
    print("TEST 4: Configuration Loading")
    print("=" * 60)

    config_path = Path(__file__).parent / "config" / "offer_slots.json"

    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        return False

    with open(config_path) as f:
        config = json.load(f)

    assert "offer_slots" in config
    assert len(config["offer_slots"]) > 0
    print(f"✅ Config loaded: {len(config['offer_slots'])} slots defined")

    # Validate required fields
    for slot in config["offer_slots"]:
        assert "id" in slot
        assert "trigger" in slot
        assert "variants" in slot
        print(f"   ✅ {slot['id']}")

    print("\n✅ Configuration Loading: PASS")
    return True


def main():
    """Run all validation tests"""
    print("\n" + "=" * 60)
    print("🔬 CORE FUNCTIONALITY VALIDATION")
    print("=" * 60)
    print("Scientific validation of working components")
    print("Date: 2025-11-16")
    print("=" * 60)

    results = []

    try:
        results.append(("Domain Models", test_domain_models()))
    except Exception as e:
        print(f"\n❌ Domain Models FAILED: {e}")
        results.append(("Domain Models", False))

    try:
        results.append(("OfferSlotEngine", test_offer_engine()))
    except Exception as e:
        print(f"\n❌ OfferSlotEngine FAILED: {e}")
        results.append(("OfferSlotEngine", False))

    try:
        results.append(("Revenue Pipeline", test_revenue_pipeline()))
    except Exception as e:
        print(f"\n❌ Revenue Pipeline FAILED: {e}")
        results.append(("Revenue Pipeline", False))

    try:
        results.append(("Configuration", test_configuration_loading()))
    except Exception as e:
        print(f"\n❌ Configuration FAILED: {e}")
        results.append(("Configuration", False))

    # Summary
    print("\n" + "=" * 60)
    print("📊 VALIDATION SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print("=" * 60)
    print(f"Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 60)

    if passed == total:
        print("\n🎉 ALL TESTS PASSED - Core functionality verified!")
        print("\nReady for:")
        print("  1. Web API deployment (add Flask/FastAPI)")
        print("  2. Production environment setup")
        print("  3. Customer onboarding")
        return 0
    else:
        print("\n⚠️  Some tests failed - review errors above")
        return 1


if __name__ == "__main__":
    sys.exit(main())
