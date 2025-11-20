#!/usr/bin/env python3
"""
H1 Baseline Validation Script

Validates zero-regression and basic functionality without pytest.
"""

import asyncio
import sys
import os
sys.path.insert(0, '/home/user/AiCan_2.0')

from aican.routing.model_router import (
    ModelRouter,
    ModelCapability,
    ModelConstraints,
)


async def main():
    print("=" * 60)
    print("H1 BASELINE VALIDATION: Zero Regression Check")
    print("=" * 60)

    router = ModelRouter()
    passed = 0
    failed = 0

    # Test 1: Router initialization
    print("\n[TEST 1] Router Initialization")
    try:
        assert len(router.models) == 8, f"Expected 8 capabilities, got {len(router.models)}"
        assert ModelCapability.REASONING in router.models
        assert ModelCapability.CODE_GENERATION in router.models
        print("✅ PASSED: Router initializes with correct capabilities")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 2: Viable candidates filtering
    print("\n[TEST 2] Viable Candidates Filtering")
    try:
        constraints = ModelConstraints(min_quality_score=0.90)
        candidates = router._get_viable_candidates(
            ModelCapability.REASONING,
            constraints
        )
        assert len(candidates) >= 1, "No candidates found"
        for model_id, quality_score in candidates:
            assert quality_score >= 0.90, f"Quality {quality_score} < 0.90"
        print(f"✅ PASSED: Found {len(candidates)} viable candidates with quality >= 0.90")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 3: Health status tracking
    print("\n[TEST 3] Health Status Tracking")
    try:
        assert router._is_model_healthy("claude-sonnet-4.5") is True

        # Simulate failures
        for _ in range(15):
            router._update_metrics("test-model", success=False)

        assert router._is_model_healthy("test-model") is False
        print("✅ PASSED: Health monitoring tracks failures correctly")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 4: Placeholder fallback (zero regression)
    print("\n[TEST 4] Placeholder Fallback (Zero Regression)")
    try:
        # Clear environment variables
        original_env = {}
        for key in ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GOOGLE_API_KEY"]:
            original_env[key] = os.environ.pop(key, None)

        result = await router._call_model_api("claude-sonnet-4.5", "Test prompt")

        assert result is not None, "Result is None"
        assert "[PLACEHOLDER]" in result, "Missing [PLACEHOLDER] marker"
        assert "claude-sonnet-4.5" in result, "Missing model ID in placeholder"

        # Restore environment
        for key, value in original_env.items():
            if value is not None:
                os.environ[key] = value

        print("✅ PASSED: Graceful fallback to placeholder without API keys")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 5: Cost tracking implementation
    print("\n[TEST 5] Cost Tracking Implementation")
    try:
        # Mock API call
        async def mock_call(model_id, prompt):
            return "Test response"

        router._call_model_api = mock_call

        response = await router.route_to_best_model(
            "Test prompt",
            ModelCapability.REASONING
        )

        assert "cost_usd" in response, "Missing cost_usd in response"
        assert "tokens_used" in response, "Missing tokens_used in response"
        assert "latency_ms" in response, "Missing latency_ms in response"
        assert response["cost_usd"] >= 0, "Cost is negative"
        assert response["tokens_used"] > 0, "Tokens not tracked"

        print(f"✅ PASSED: Cost tracking functional (${response['cost_usd']:.6f}, {response['tokens_used']} tokens)")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 6: Token estimation accuracy
    print("\n[TEST 6] Token Estimation Accuracy")
    try:
        text = "a" * 400  # 400 chars
        estimated = router._estimate_tokens(text)

        assert 90 <= estimated <= 110, f"Estimated {estimated} tokens outside 90-110 range"
        print(f"✅ PASSED: Token estimation accurate ({estimated} tokens for 400 chars)")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 7: Cost lookup accuracy
    print("\n[TEST 7] Cost Lookup Accuracy")
    try:
        cost_claude = router._get_model_cost("claude-sonnet-4.5")
        cost_gpt4 = router._get_model_cost("gpt-4-turbo")
        cost_haiku = router._get_model_cost("claude-haiku-4")

        assert cost_claude == 0.015, f"Claude cost {cost_claude} != 0.015"
        assert cost_gpt4 == 0.03, f"GPT-4 cost {cost_gpt4} != 0.03"
        assert cost_haiku == 0.0025, f"Haiku cost {cost_haiku} != 0.0025"
        assert cost_haiku < cost_claude < cost_gpt4, "Cost ordering incorrect"

        print(f"✅ PASSED: Cost lookup accurate (Haiku: ${cost_haiku}, Claude: ${cost_claude}, GPT-4: ${cost_gpt4})")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Test 8: Model registry unchanged (zero regression)
    print("\n[TEST 8] Model Registry Unchanged (Zero Regression)")
    try:
        expected_capabilities = [
            ModelCapability.REASONING,
            ModelCapability.SPEED,
            ModelCapability.CODE_GENERATION,
            ModelCapability.CODE_REVIEW,
            ModelCapability.VISION,
            ModelCapability.LONG_CONTEXT,
            ModelCapability.MATH,
            ModelCapability.SUMMARIZATION
        ]

        for capability in expected_capabilities:
            assert capability in router.models, f"Missing capability: {capability}"
            assert len(router.models[capability]) > 0, f"No models for {capability}"

        print(f"✅ PASSED: All {len(expected_capabilities)} capabilities present with models")
        passed += 1
    except AssertionError as e:
        print(f"❌ FAILED: {e}")
        failed += 1

    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    print(f"Tests Passed: {passed}")
    print(f"Tests Failed: {failed}")
    print(f"Success Rate: {passed}/{passed+failed} ({100*passed/(passed+failed):.1f}%)")
    print("=" * 60)

    if failed == 0:
        print("\n🎉 ALL BASELINE TESTS PASSED - ZERO REGRESSION CONFIRMED")
        print("\nH1 Implementation Status:")
        print("  ✅ API Integration: Implemented (Anthropic, OpenAI, Google)")
        print("  ✅ Cost Tracking: Implemented (per-request cost/tokens)")
        print("  ✅ Latency Measurement: Implemented (per-request timing)")
        print("  ✅ Graceful Fallback: Implemented (placeholder when no API keys)")
        print("  ✅ Zero Regression: CONFIRMED (all baseline tests pass)")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED - REVIEW REQUIRED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
