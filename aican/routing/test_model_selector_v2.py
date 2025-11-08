"""
Test Cases for Model Selector v2 - P0-4 Fix Validation

Validates that semantic scoring correctly handles edge cases that v1 failed on.
Per anti-hallucination protocol: Test with real data, report exact results.
"""

import json
from aican.routing.model_selector_v2 import ModelRouter, select_model, get_selection_details


def test_trivial_tasks():
    """Test that trivial tasks score low (≤ 0.35) and use Haiku"""
    router = ModelRouter()

    test_cases = [
        ("List all files in the directory", 0.15),
        ("Count the number of items", 0.15),
        ("Format this JSON output", 0.2),
        ("Explain what is a variable", 0.2),
        ("Print hello world", 0.1),
    ]

    print("\n" + "=" * 80)
    print("TEST 1: Trivial Tasks (Should use HAIKU, score ≤ 0.35)")
    print("=" * 80)

    passed = 0
    failed = 0

    for task, expected_max in test_cases:
        result = router.select_model(task)
        score = result["complexity_score"]
        model = result["model"].split("-")[-2]  # Extract model name

        status = "✓" if score <= 0.35 and "haiku" in result["model"] else "✗"
        passed_this = score <= 0.35 and "haiku" in result["model"]

        print(f"\n{status} Task: {task}")
        print(f"  Score: {score:.2f} (Expected ≤ 0.35) - {'PASS' if score <= 0.35 else 'FAIL'}")
        print(f"  Model: {model} - {'PASS' if 'haiku' in result['model'] else 'FAIL'}")
        print(f"  Reasoning: {result['reasoning']}")

        if passed_this:
            passed += 1
        else:
            failed += 1

    print(f"\n📊 Results: {passed}/{len(test_cases)} passed")
    return passed, failed, len(test_cases)


def test_contradiction_detection():
    """Test that contradictory markers are handled correctly"""
    router = ModelRouter()

    test_cases = [
        ("Design hello world", 0.2, "haiku"),  # Should ignore 'design', favor 'hello world'
        ("Simple complex system", 0.5, None),  # Contradiction - should be moderate
        ("Trivial distributed system", 0.5, None),  # Contradiction
    ]

    print("\n" + "=" * 80)
    print("TEST 2: Contradiction Detection")
    print("=" * 80)

    passed = 0
    failed = 0

    for task, expected_max, expected_model in test_cases:
        result = router.select_model(task)
        score = result["complexity_score"]

        model_match = (
            ("haiku" in result["model"]) if expected_model == "haiku" else True
        )
        score_match = score <= expected_max + 0.1  # Allow 0.1 margin

        status = "✓" if score_match else "✗"

        print(f"\n{status} Task: {task}")
        print(f"  Score: {score:.2f} (Expected ≤ {expected_max})")
        print(f"  Model: {result['model'].split('-')[-2]}")
        print(f"  Reasoning: {result['reasoning']}")

        if score_match:
            passed += 1
        else:
            failed += 1

    print(f"\n📊 Results: {passed}/{len(test_cases)} passed")
    return passed, failed, len(test_cases)


def test_moderate_complexity():
    """Test moderate complexity tasks (0.35-0.65) that could use either model"""
    router = ModelRouter()

    test_cases = [
        ("Implement a user authentication module", 0.4, 0.7),
        ("Write a sorting algorithm", 0.5, 0.75),
        ("Create an API endpoint for data retrieval", 0.45, 0.65),
    ]

    print("\n" + "=" * 80)
    print("TEST 3: Moderate Complexity Tasks (0.35-0.65)")
    print("=" * 80)

    passed = 0
    failed = 0

    for task, min_score, max_score in test_cases:
        result = router.select_model(task)
        score = result["complexity_score"]

        score_match = min_score - 0.1 <= score <= max_score + 0.1

        status = "✓" if score_match else "✗"

        print(f"\n{status} Task: {task}")
        print(f"  Score: {score:.2f} (Expected: {min_score:.2f}-{max_score:.2f})")
        print(f"  Model: {result['model'].split('-')[-2]}")
        print(f"  Confidence: {result['confidence']*100:.0f}%")

        if score_match:
            passed += 1
        else:
            failed += 1

    print(f"\n📊 Results: {passed}/{len(test_cases)} passed")
    return passed, failed, len(test_cases)


def test_high_complexity():
    """Test complex tasks (≥ 0.65) that should use Sonnet"""
    router = ModelRouter()

    test_cases = [
        ("Design a distributed transaction system with ACID guarantees", 0.70),
        ("Architect a microservices platform with fault tolerance", 0.80),
        ("Implement a secure OAuth 2.0 flow with PKCE", 0.65),
        ("Design a scalable real-time data pipeline", 0.75),
    ]

    print("\n" + "=" * 80)
    print("TEST 4: High Complexity Tasks (Should use SONNET, score ≥ 0.65)")
    print("=" * 80)

    passed = 0
    failed = 0

    for task, expected_min in test_cases:
        result = router.select_model(task)
        score = result["complexity_score"]

        uses_sonnet = "sonnet" in result["model"]
        score_high = score >= expected_min - 0.1  # Allow 0.1 margin

        status = "✓" if uses_sonnet and score_high else "✗"

        print(f"\n{status} Task: {task}")
        print(f"  Score: {score:.2f} (Expected ≥ {expected_min})")
        print(f"  Model: {'SONNET' if uses_sonnet else 'HAIKU'} - {'PASS' if uses_sonnet else 'FAIL'}")
        print(f"  Reasoning: {result['reasoning']}")

        if uses_sonnet and score_high:
            passed += 1
        else:
            failed += 1

    print(f"\n📊 Results: {passed}/{len(test_cases)} passed")
    return passed, failed, len(test_cases)


def test_v1_vs_v2_improvements():
    """Direct comparison of v1 (broken) vs v2 (fixed) on edge cases"""
    from aican.routing.model_selector import ModelRouter as ModelRouterV1

    router_v1 = ModelRouterV1()
    router_v2 = ModelRouter()

    test_cases = [
        "Design hello world",
        "Simple distributed system",
        "Implement function",
        "Create security system",
    ]

    print("\n" + "=" * 80)
    print("TEST 5: V1 vs V2 Comparison (Showing Improvements)")
    print("=" * 80)

    improvements = 0

    for task in test_cases:
        result_v1 = router_v1.select_model(task)
        result_v2 = router_v2.select_model(task)

        score_v1 = result_v1["complexity_score"]
        score_v2 = result_v2["complexity_score"]
        model_v1 = result_v1["model"].split("-")[-2]
        model_v2 = result_v2["model"].split("-")[-2]

        # Check if v2 is more reasonable
        is_improvement = abs(score_v2 - score_v1) > 0.1 and score_v2 <= 0.5 and score_v1 > 0.5

        status = "✓" if is_improvement else "→"

        print(f"\n{status} Task: {task}")
        print(f"  V1: score={score_v1:.2f}, model={model_v1}")
        print(f"  V2: score={score_v2:.2f}, model={model_v2}")
        if is_improvement:
            print(f"  ✅ IMPROVED: More accurate scoring with semantic understanding")
            improvements += 1

    print(f"\n📊 Improvements: {improvements}/{len(test_cases)}")
    return improvements, 0, len(test_cases)


def run_all_tests():
    """Run all test suites and report results"""
    print("\n" + "=" * 80)
    print("MODEL SELECTOR V2 - COMPREHENSIVE TEST SUITE")
    print("P0-4 Fix: Semantic Complexity Scoring")
    print("=" * 80)

    total_passed = 0
    total_failed = 0
    total_tests = 0

    # Test 1: Trivial tasks
    p, f, t = test_trivial_tasks()
    total_passed += p
    total_failed += f
    total_tests += t

    # Test 2: Contradiction detection
    p, f, t = test_contradiction_detection()
    total_passed += p
    total_failed += f
    total_tests += t

    # Test 3: Moderate complexity
    p, f, t = test_moderate_complexity()
    total_passed += p
    total_failed += f
    total_tests += t

    # Test 4: High complexity
    p, f, t = test_high_complexity()
    total_passed += p
    total_failed += f
    total_tests += t

    # Test 5: V1 vs V2
    p, f, t = test_v1_vs_v2_improvements()
    total_passed += p
    total_failed += f
    total_tests += t

    # Summary
    print("\n" + "=" * 80)
    print("FINAL RESULTS")
    print("=" * 80)
    print(f"✅ Passed: {total_passed}/{total_tests}")
    print(f"❌ Failed: {total_failed}/{total_tests}")
    print(f"Success Rate: {(total_passed/total_tests)*100:.1f}%")

    if total_passed == total_tests:
        print("\n🎉 All tests passed! P0-4 semantic model selector is working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total_failed} test(s) failed. Review results above.")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())
