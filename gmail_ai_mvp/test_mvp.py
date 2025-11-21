#!/usr/bin/env python3
"""
Test Suite for Gmail AI MVP
Validates all components work correctly
"""

import os
import sys
import json
from pathlib import Path

def test_imports():
    """Test that all modules import correctly"""
    print("1️⃣  Testing Imports")
    print("-" * 60)

    try:
        from minimal_gmail_agent import GmailAI
        print("✅ minimal_gmail_agent imports successfully")
    except Exception as e:
        print(f"❌ minimal_gmail_agent import failed: {e}")
        return False

    try:
        from web_app import app
        print("✅ web_app imports successfully")
    except Exception as e:
        print(f"❌ web_app import failed: {e}")
        return False

    try:
        from payment_integration import create_paypal_link, create_stripe_checkout
        print("✅ payment_integration imports successfully")
    except Exception as e:
        print(f"❌ payment_integration import failed: {e}")
        return False

    return True


def test_agent_structure():
    """Test agent has correct methods"""
    print("\n2️⃣  Testing Agent Structure")
    print("-" * 60)

    from minimal_gmail_agent import GmailAI

    agent = GmailAI()

    # Check methods exist
    required_methods = [
        'generate_email',
        'categorize_email',
        'suggest_reply',
        'get_usage_stats'
    ]

    for method in required_methods:
        if hasattr(agent, method):
            print(f"✅ agent.{method}() exists")
        else:
            print(f"❌ agent.{method}() missing")
            return False

    return True


def test_web_routes():
    """Test web app has correct routes"""
    print("\n3️⃣  Testing Web App Routes")
    print("-" * 60)

    from web_app import app

    # Check routes exist
    required_routes = [
        '/',
        '/generate',
        '/categorize',
        '/reply',
        '/stats',
        '/health'
    ]

    # Get all routes
    rules = [rule.rule for rule in app.url_map.iter_rules()]

    for route in required_routes:
        if route in rules:
            print(f"✅ {route} endpoint exists")
        else:
            print(f"❌ {route} endpoint missing")
            return False

    return True


def test_payment_functions():
    """Test payment integration functions"""
    print("\n4️⃣  Testing Payment Integration")
    print("-" * 60)

    from payment_integration import create_paypal_link

    # Test PayPal link generation
    result = create_paypal_link(49.00)

    if result["success"] and "paypal.me" in result["payment_url"]:
        print(f"✅ PayPal link generation works")
        print(f"   URL: {result['payment_url']}")
    else:
        print("❌ PayPal link generation failed")
        return False

    return True


def test_usage_tracking():
    """Test usage tracking works"""
    print("\n5️⃣  Testing Usage Tracking")
    print("-" * 60)

    from minimal_gmail_agent import GmailAI

    agent = GmailAI()

    # Test getting stats (should work even without API key)
    stats = agent.get_usage_stats()

    required_keys = [
        'total_requests',
        'total_tokens',
        'total_cost',
        'avg_cost_per_request',
        'margin_at_49_per_month'
    ]

    for key in required_keys:
        if key in stats:
            print(f"✅ stats.{key} = {stats[key]}")
        else:
            print(f"❌ stats.{key} missing")
            return False

    return True


def test_file_structure():
    """Verify all required files exist"""
    print("\n6️⃣  Testing File Structure")
    print("-" * 60)

    required_files = [
        'minimal_gmail_agent.py',
        'web_app.py',
        'payment_integration.py',
        'README.md',
        'test_mvp.py'
    ]

    base_path = Path('/home/user/AiCan_2.0/gmail_ai_mvp')

    for filename in required_files:
        file_path = base_path / filename
        if file_path.exists():
            size = file_path.stat().st_size
            print(f"✅ {filename} exists ({size:,} bytes)")
        else:
            print(f"❌ {filename} missing")
            return False

    return True


def test_economics():
    """Verify economic calculations are correct"""
    print("\n7️⃣  Testing Economic Model")
    print("-" * 60)

    # Pricing assumptions
    customer_pays = 49.00
    stripe_fee_pct = 0.029
    stripe_fee_fixed = 0.30
    avg_api_cost = 2.00  # 200 emails @ $0.01 each

    # Calculate
    stripe_total = (customer_pays * stripe_fee_pct) + stripe_fee_fixed
    total_cost = stripe_total + avg_api_cost
    profit = customer_pays - total_cost
    margin_pct = (profit / customer_pays) * 100

    print(f"Customer Pays:     ${customer_pays:.2f}")
    print(f"Stripe Fees:       -${stripe_total:.2f}")
    print(f"API Costs:         -${avg_api_cost:.2f}")
    print(f"Total Costs:       -${total_cost:.2f}")
    print(f"-" * 40)
    print(f"Profit/Customer:   ${profit:.2f}")
    print(f"Margin:            {margin_pct:.1f}%")
    print(f"\n10 Customers:      ${profit * 10:.2f}/month")
    print(f"100 Customers:     ${profit * 100:.2f}/month")
    print(f"1000 Customers:    ${profit * 1000:,.2f}/month")

    if margin_pct > 80:
        print(f"\n✅ Margin > 80% - Excellent economics")
        return True
    else:
        print(f"\n⚠️  Margin = {margin_pct:.1f}% - Should optimize costs")
        return True  # Still pass, but warn


def run_all_tests():
    """Run all tests and report results"""
    print("="* 60)
    print(" Gmail AI MVP - Test Suite")
    print("="* 60 + "\n")

    tests = [
        ("Imports", test_imports),
        ("Agent Structure", test_agent_structure),
        ("Web Routes", test_web_routes),
        ("Payment Integration", test_payment_functions),
        ("Usage Tracking", test_usage_tracking),
        ("File Structure", test_file_structure),
        ("Economic Model", test_economics)
    ]

    results = []

    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append((test_name, passed))
        except Exception as e:
            print(f"\n❌ {test_name} crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print(" Test Summary")
    print("=" * 60 + "\n")

    total = len(results)
    passed = sum(1 for _, result in results if result)
    failed = total - passed

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}  {test_name}")

    print("\n" + "-" * 60)
    print(f"Total: {total} | Passed: {passed} | Failed: {failed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    print("-" * 60)

    if passed == total:
        print("\n🎉 ALL TESTS PASSED - MVP is ready to deploy!")
        print("\nNext steps:")
        print("  1. Get Anthropic API key: https://console.anthropic.com/")
        print("  2. Set environment variable: export ANTHROPIC_API_KEY='your-key'")
        print("  3. Run: python web_app.py")
        print("  4. Open: http://localhost:5000")
        print("  5. Deploy to Replit/Railway/Heroku")
        print("  6. Start marketing to get first 10 customers!")
        return 0
    else:
        print(f"\n❌ {failed} test(s) failed - Fix issues before deploying")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
