#!/usr/bin/env python3
"""
Simple test runner for functional tests (no pytest required)

ANTI-HALLUCINATION PROTOCOL:
- Actually runs tests and reports real results
- No mocking, no shortcuts
"""

import sys
import traceback
from datetime import datetime


def run_test_class(test_class, class_name):
    """Run all test methods in a test class"""
    instance = test_class()
    test_methods = [
        method for method in dir(instance) if method.startswith("test_")
    ]

    passed = 0
    failed = 0
    results = []

    print(f"\n{'='*80}")
    print(f"Running {class_name}: {len(test_methods)} tests")
    print(f"{'='*80}")

    for method_name in test_methods:
        try:
            print(f"\n▶ {method_name}...")
            method = getattr(instance, method_name)
            method()
            passed += 1
            results.append((method_name, "PASS", None))
            print(f"  ✅ PASSED")
        except Exception as e:
            failed += 1
            error_msg = traceback.format_exc()
            results.append((method_name, "FAIL", error_msg))
            print(f"  ❌ FAILED: {e}")

    return passed, failed, results


def main():
    """Run all functional tests"""
    print(f"\n{'='*80}")
    print(f"FUNCTIONAL TEST SUITE - {datetime.now().isoformat()}")
    print(f"{'='*80}")

    total_passed = 0
    total_failed = 0
    all_results = []

    # Test 1: SalesAgent Functional Tests
    try:
        from test_sales_agent_functional import TestSalesAgentFunctional

        passed, failed, results = run_test_class(
            TestSalesAgentFunctional, "TestSalesAgentFunctional"
        )
        total_passed += passed
        total_failed += failed
        all_results.extend(results)
    except Exception as e:
        print(f"❌ Failed to run SalesAgent tests: {e}")
        traceback.print_exc()

    # Test 2: Monetization Workflow Functional Tests
    try:
        from test_monetization_workflow_functional import (
            TestMonetizationWorkflowFunctional,
        )

        passed, failed, results = run_test_class(
            TestMonetizationWorkflowFunctional, "TestMonetizationWorkflowFunctional"
        )
        total_passed += passed
        total_failed += failed
        all_results.extend(results)
    except Exception as e:
        print(f"❌ Failed to run Workflow tests: {e}")
        traceback.print_exc()

    # Summary
    print(f"\n{'='*80}")
    print(f"TEST SUMMARY")
    print(f"{'='*80}")
    print(f"Total Passed: {total_passed}")
    print(f"Total Failed: {total_failed}")
    print(f"Total Tests: {total_passed + total_failed}")
    print(f"Pass Rate: {total_passed / (total_passed + total_failed) * 100:.1f}%")

    if total_failed > 0:
        print(f"\n❌ {total_failed} TESTS FAILED")
        print("\nFailed Tests:")
        for test_name, status, error in all_results:
            if status == "FAIL":
                print(f"  - {test_name}")
        sys.exit(1)
    else:
        print(f"\n✅ ALL {total_passed} TESTS PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
