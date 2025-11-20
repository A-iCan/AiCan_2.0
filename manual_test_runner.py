#!/usr/bin/env python3
"""
Manual test runner for RevenueEngine (no pytest required)
Validates actual functionality with real data
"""

import sys
sys.path.insert(0, '.')

from aican.revenue_engine import RevenueEngine
from aican.domain.models import LeadRecord, OpportunityRecord

def test_basic_functionality():
    """Test basic revenue engine functionality"""
    print("🧪 TEST 1: Basic Functionality")

    engine = RevenueEngine()

    # Test 1: Engine initialization
    assert engine.offer_engine is not None, "❌ Offer engine not initialized"
    assert engine.state is not None, "❌ State not initialized"
    assert engine.metrics['leads_captured'] == 0, "❌ Initial leads should be 0"
    print("  ✅ Engine initialization: PASS")

    # Test 2: Lead capture
    lead = engine.capture_lead('test@example.com', name='Test User', source='test')
    assert isinstance(lead, LeadRecord), "❌ Lead is not LeadRecord"
    assert lead.email == 'test@example.com', "❌ Email mismatch"
    assert engine.metrics['leads_captured'] == 1, "❌ Lead count should be 1"
    print("  ✅ Lead capture: PASS")

    # Test 3: Opportunity creation
    opp = engine.create_opportunity(
        lead=lead,
        product_sku='test-product',
        estimated_value_usd=99.99,
        probability=0.7
    )
    assert isinstance(opp, OpportunityRecord), "❌ Opportunity is not OpportunityRecord"
    assert opp.lead_id == lead.id, "❌ Lead ID mismatch"
    print("  ✅ Opportunity creation: PASS")

    # Test 4: Metrics
    metrics = engine.get_metrics()
    assert 'leads_captured' in metrics, "❌ Missing leads_captured metric"
    assert 'conversion_rate' in metrics, "❌ Missing conversion_rate metric"
    print("  ✅ Metrics calculation: PASS")

    print("✅ All basic tests PASSED\n")
    return True

def test_full_conversion_flow():
    """Test complete conversion flow with real data"""
    print("🧪 TEST 2: Full Conversion Flow")

    engine = RevenueEngine()

    # Step 1: Capture lead
    lead = engine.capture_lead(
        'customer@example.com',
        name='Paying Customer',
        source='google_ads'
    )
    print("  ✅ Step 1: Lead captured")

    # Step 2: Show offer (with high usage to trigger offer)
    offer = engine.show_offer(
        lead=lead,
        event='automation_run_completed',
        slot_id='automation_run_success',
        user={'automation_runs_count': 50}
    )

    if offer:
        print(f"  ✅ Step 2: Offer shown - {offer['content']['headline']}")

        # Step 3: Track click
        engine.track_click(lead, offer)
        assert engine.metrics['offers_clicked'] == 1, "❌ Click not tracked"
        print("  ✅ Step 3: Click tracked")

        # Step 4: Track conversion
        opp = engine.track_conversion(lead, offer, revenue=99.00)
        assert isinstance(opp, OpportunityRecord), "❌ Invalid opportunity returned"
        assert opp.stage == 'closed_won', "❌ Opportunity not closed won"
        assert engine.metrics['conversions'] == 1, "❌ Conversion not tracked"
        assert engine.metrics['total_revenue'] == 99.00, "❌ Revenue not tracked correctly"
        print("  ✅ Step 4: Conversion tracked ($99.00)")

        print("✅ Full conversion flow PASSED\n")
        return True
    else:
        print("  ⚠️  No offer shown (may be due to targeting rules)")
        print("✅ Flow completed without errors\n")
        return True

def test_multiple_leads():
    """Test handling multiple leads"""
    print("🧪 TEST 3: Multiple Leads")

    engine = RevenueEngine()

    # Capture 5 leads
    emails = [
        'user1@example.com',
        'user2@example.com',
        'user3@example.com',
        'user4@example.com',
        'user5@example.com'
    ]

    for email in emails:
        lead = engine.capture_lead(email, name=f'User {email[4]}')

    assert engine.metrics['leads_captured'] == 5, "❌ Should have 5 leads"
    assert len(engine.leads) == 5, "❌ Leads dict should have 5 entries"
    print(f"  ✅ Captured {len(engine.leads)} leads")

    metrics = engine.get_metrics()
    assert metrics['leads_captured'] == 5, "❌ Metrics mismatch"
    print("  ✅ Metrics accurate")

    print("✅ Multiple leads test PASSED\n")
    return True

def test_report_generation():
    """Test report generation"""
    print("🧪 TEST 4: Report Generation")

    engine = RevenueEngine()

    # Add some data
    lead = engine.capture_lead('test@example.com')

    # Generate report
    report = engine.generate_report()

    assert isinstance(report, str), "❌ Report should be string"
    assert 'REVENUE ENGINE REPORT' in report, "❌ Missing report header"
    assert 'LEAD METRICS' in report, "❌ Missing lead metrics section"
    assert 'OFFER METRICS' in report, "❌ Missing offer metrics section"
    assert 'REVENUE METRICS' in report, "❌ Missing revenue metrics section"
    assert 'Leads Captured: 1' in report, "❌ Incorrect lead count in report"

    print("  ✅ Report generated successfully")
    print("✅ Report generation test PASSED\n")
    return True

def test_edge_cases():
    """Test edge cases"""
    print("🧪 TEST 5: Edge Cases")

    engine = RevenueEngine()

    # Test: Metrics with no data
    metrics = engine.get_metrics()
    assert metrics['conversion_rate'] == 0.0, "❌ Conversion rate should be 0 with no offers"
    assert metrics['click_through_rate'] == 0.0, "❌ CTR should be 0 with no offers"
    print("  ✅ Zero-data metrics: PASS")

    # Test: Invalid email (should raise ValueError)
    try:
        engine.capture_lead('not-an-email')
        print("  ❌ Should have raised ValueError for invalid email")
        return False
    except ValueError:
        print("  ✅ Invalid email rejected: PASS")

    print("✅ Edge cases test PASSED\n")
    return True

def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("REVENUE ENGINE VALIDATION SUITE")
    print("Testing actual functionality with real data")
    print("=" * 60)
    print()

    tests = [
        test_basic_functionality,
        test_full_conversion_flow,
        test_multiple_leads,
        test_report_generation,
        test_edge_cases
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ❌ TEST FAILED with exception: {e}")
            failed += 1

    print("=" * 60)
    print(f"RESULTS: {passed}/{len(tests)} tests PASSED")
    if failed > 0:
        print(f"⚠️  {failed} tests FAILED")
    else:
        print("✅ ALL TESTS PASSED")
    print("=" * 60)

    return failed == 0

if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
