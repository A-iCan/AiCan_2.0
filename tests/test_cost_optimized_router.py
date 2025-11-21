"""Tests for Cost-Optimized Model Router.

Tests Priority 1 implementation from ENTERPRISE_AI_ASSESSMENT_2025.md.
"""

import pytest
import asyncio
from aican.routing.model_router import (
    CostOptimizedRouter,
    ModelCapability,
    NoViableModelException,
)


@pytest.mark.asyncio
async def test_route_with_budget_success():
    """Test successful routing within budget constraints."""
    router = CostOptimizedRouter()

    # Simple prompt
    prompt = "Analyze this data and provide insights"

    model_id, model_info = await router.route_with_budget(
        prompt=prompt,
        capability=ModelCapability.REASONING,
        max_cost_per_request=0.05,
        min_quality_score=0.85,
    )

    # Verify model selected
    assert model_id in [
        "claude-sonnet-4.5",
        "gpt-4-turbo",
        "gemini-1.5-pro",
        "claude-haiku-4",
    ]

    # Verify cost within budget
    assert model_info["estimated_cost"] <= 0.05

    # Verify quality threshold met
    assert model_info["quality_score"] >= 0.85

    # Verify value score calculated
    assert "value_score" in model_info
    assert model_info["value_score"] > 0


@pytest.mark.asyncio
async def test_route_with_tight_budget():
    """Test routing with very tight budget forces cheaper model."""
    router = CostOptimizedRouter()

    prompt = "Quick summary of this text"

    model_id, model_info = await router.route_with_budget(
        prompt=prompt,
        capability=ModelCapability.SUMMARIZATION,
        max_cost_per_request=0.001,  # Very tight budget
        min_quality_score=0.70,  # Lower quality acceptable
    )

    # Should select cheap model like Haiku or GPT-4o-mini
    assert model_id in ["claude-haiku-4", "gpt-4o-mini", "gemini-1.5-flash"]

    # Verify cost within budget
    assert model_info["estimated_cost"] <= 0.001


@pytest.mark.asyncio
async def test_route_with_impossible_budget():
    """Test that impossible budget raises exception."""
    router = CostOptimizedRouter()

    prompt = "Very long prompt " * 1000  # Long prompt

    with pytest.raises(NoViableModelException) as excinfo:
        await router.route_with_budget(
            prompt=prompt,
            capability=ModelCapability.REASONING,
            max_cost_per_request=0.0001,  # Impossible budget
            min_quality_score=0.95,  # High quality
        )

    assert "No models found" in str(excinfo.value)
    assert "within budget" in str(excinfo.value)


@pytest.mark.asyncio
async def test_optimize_batch_priority_strategy():
    """Test batch optimization with priority strategy."""
    router = CostOptimizedRouter()

    requests = [
        {
            "prompt": "Critical: Analyze security vulnerability",
            "capability": ModelCapability.CODE_REVIEW,
            "priority": 10,
        },
        {
            "prompt": "Medium: Review code changes",
            "capability": ModelCapability.CODE_REVIEW,
            "priority": 5,
        },
        {
            "prompt": "Low: Format this code",
            "capability": ModelCapability.CODE_GENERATION,
            "priority": 2,
        },
    ]

    result = await router.optimize_batch(
        requests=requests, total_budget=0.10, allocation_strategy="priority"
    )

    # Verify structure
    assert "assignments" in result
    assert "total_cost" in result
    assert "budget_utilization" in result
    assert result["allocation_strategy"] == "priority"

    # Verify cost within budget
    assert result["total_cost"] <= 0.10

    # Verify all requests assigned
    assert len(result["assignments"]) == 3

    # Verify highest priority got best model
    high_priority_assignment = next(
        a for a in result["assignments"] if a["priority"] == 10
    )
    assert high_priority_assignment["quality_score"] >= 0.90


@pytest.mark.asyncio
async def test_optimize_batch_equal_strategy():
    """Test batch optimization with equal allocation."""
    router = CostOptimizedRouter()

    requests = [
        {
            "prompt": "Task 1",
            "capability": ModelCapability.REASONING,
            "priority": 5,
        },
        {
            "prompt": "Task 2",
            "capability": ModelCapability.SUMMARIZATION,
            "priority": 5,
        },
    ]

    result = await router.optimize_batch(
        requests=requests, total_budget=0.10, allocation_strategy="equal"
    )

    assert result["allocation_strategy"] == "equal"
    assert result["total_cost"] <= 0.10
    assert len(result["assignments"]) == 2


@pytest.mark.asyncio
async def test_optimize_batch_adaptive_strategy():
    """Test batch optimization with adaptive strategy."""
    router = CostOptimizedRouter()

    requests = [
        {
            "prompt": "Complex reasoning task",
            "capability": ModelCapability.REASONING,
            "priority": 8,
        },
        {
            "prompt": "Simple summary",
            "capability": ModelCapability.SUMMARIZATION,
            "priority": 3,
        },
        {
            "prompt": "Code generation",
            "capability": ModelCapability.CODE_GENERATION,
            "priority": 6,
        },
    ]

    result = await router.optimize_batch(
        requests=requests, total_budget=0.15, allocation_strategy="adaptive"
    )

    assert result["allocation_strategy"] == "adaptive"
    assert result["total_cost"] <= 0.15
    assert "total_quality" in result

    # Adaptive should maximize total quality
    assert result["total_quality"] > 0


def test_estimate_tokens():
    """Test token estimation."""
    router = CostOptimizedRouter()

    # Test various text lengths
    assert router.estimate_tokens("Hello world") > 0
    assert router.estimate_tokens("A" * 400) == 100  # 400 chars / 4 = 100 tokens
    assert router.estimate_tokens("") == 0


def test_get_cost_report():
    """Test cost report generation."""
    router = CostOptimizedRouter()

    report = router.get_cost_report()

    assert "total_cost" in report
    assert "request_count" in report
    assert "average_cost" in report
    assert "recent_requests" in report

    # Initially empty
    assert report["total_cost"] == 0.0
    assert report["request_count"] == 0


@pytest.mark.asyncio
async def test_value_score_optimization():
    """Test that router optimizes for quality per dollar."""
    router = CostOptimizedRouter()

    prompt = "Medium complexity task"

    model_id, model_info = await router.route_with_budget(
        prompt=prompt,
        capability=ModelCapability.CODE_GENERATION,
        max_cost_per_request=0.10,
        min_quality_score=0.80,
    )

    # Verify value score is calculated correctly
    expected_value = model_info["quality_score"] / (
        model_info["estimated_cost"] + 0.001
    )
    assert abs(model_info["value_score"] - expected_value) < 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
