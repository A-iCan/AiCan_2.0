"""Tests for Multi-Model Router.

Tests dynamic model selection, failover, and performance tracking.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from aican.routing.model_router import (
    ModelRouter,
    ModelCapability,
    ModelConstraints,
    ModelException,
    NoViableModelException,
    ModelTimeoutException
)


class TestModelRouter:
    """Test ModelRouter functionality."""

    @pytest.fixture
    def router(self):
        """Create model router fixture."""
        return ModelRouter()

    def test_model_registry_initialization(self, router):
        """Test that model registry is properly initialized."""
        assert ModelCapability.REASONING in router.models
        assert ModelCapability.SPEED in router.models
        assert ModelCapability.CODE_GENERATION in router.models

        # Check reasoning models
        reasoning_models = router.models[ModelCapability.REASONING]
        assert len(reasoning_models) > 0
        assert any("claude" in model[0] for model in reasoning_models)

    def test_get_viable_candidates(self, router):
        """Test getting viable candidates."""
        candidates = router._get_viable_candidates(
            ModelCapability.REASONING,
            ModelConstraints()
        )

        assert len(candidates) > 0
        assert all(isinstance(c[0], str) for c in candidates)  # model_id
        assert all(isinstance(c[1], float) for c in candidates)  # quality_score

    def test_filter_by_quality_score(self, router):
        """Test filtering by minimum quality score."""
        constraints = ModelConstraints(min_quality_score=0.95)

        candidates = router._get_viable_candidates(
            ModelCapability.REASONING,
            constraints
        )

        # All candidates should have quality >= 0.95
        assert all(quality >= 0.95 for _, quality in candidates)

    @pytest.mark.asyncio
    async def test_route_to_best_model_success(self, router):
        """Test successful routing to best model."""
        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            return_value="Test response"
        ):
            result = await router.route_to_best_model(
                "Test prompt",
                ModelCapability.SPEED
            )

            assert result["response"] == "Test response"
            assert "model_id" in result
            assert "quality_score" in result
            assert result["capability"] == "speed"

    @pytest.mark.asyncio
    async def test_route_with_timeout(self, router):
        """Test routing with timeout."""
        async def slow_api_call(*args, **kwargs):
            await asyncio.sleep(10)  # Simulate slow call
            return "response"

        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            side_effect=slow_api_call
        ):
            constraints = ModelConstraints(timeout_seconds=1)

            with pytest.raises((NoViableModelException, ModelTimeoutException)):
                await router.route_to_best_model(
                    "Test prompt",
                    ModelCapability.CODE_GENERATION,
                    constraints
                )

    @pytest.mark.asyncio
    async def test_automatic_failover(self, router):
        """Test automatic failover to backup models."""
        call_count = {"count": 0}

        async def failing_then_success(*args, **kwargs):
            call_count["count"] += 1
            if call_count["count"] < 2:
                raise ModelException("Model unavailable")
            return "Success from backup model"

        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            side_effect=failing_then_success
        ):
            result = await router.route_to_best_model(
                "Test prompt",
                ModelCapability.REASONING
            )

            # Should succeed with backup model
            assert result["response"] == "Success from backup model"
            # Should have tried failover
            assert call_count["count"] >= 2

    @pytest.mark.asyncio
    async def test_all_models_fail(self, router):
        """Test when all models fail."""
        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            side_effect=ModelException("All models down")
        ):
            with pytest.raises(NoViableModelException) as exc_info:
                await router.route_to_best_model(
                    "Test prompt",
                    ModelCapability.CODE_GENERATION
                )

            assert "All models failed" in str(exc_info.value)

    def test_update_metrics_success(self, router):
        """Test updating metrics on success."""
        model_id = "test-model"

        router._update_metrics(model_id, success=True)
        metrics = router.get_model_metrics(model_id)

        assert metrics["total_requests"] == 1
        assert metrics["successful_requests"] == 1
        assert metrics["failed_requests"] == 0
        assert metrics["success_rate"] == 1.0

    def test_update_metrics_failure(self, router):
        """Test updating metrics on failure."""
        model_id = "test-model"

        router._update_metrics(model_id, success=False)
        metrics = router.get_model_metrics(model_id)

        assert metrics["total_requests"] == 1
        assert metrics["successful_requests"] == 0
        assert metrics["failed_requests"] == 1
        assert metrics["success_rate"] == 0.0

    def test_metrics_success_rate_calculation(self, router):
        """Test success rate calculation."""
        model_id = "test-model"

        # 3 successes, 2 failures = 60% success rate
        for _ in range(3):
            router._update_metrics(model_id, success=True)
        for _ in range(2):
            router._update_metrics(model_id, success=False)

        metrics = router.get_model_metrics(model_id)

        assert metrics["total_requests"] == 5
        assert metrics["successful_requests"] == 3
        assert metrics["failed_requests"] == 2
        assert metrics["success_rate"] == 0.6

    def test_model_marked_unhealthy(self, router):
        """Test model marked unhealthy after failures."""
        model_id = "failing-model"

        # Generate enough failures to mark unhealthy
        for _ in range(15):
            router._update_metrics(model_id, success=False)

        # Model should be marked unhealthy
        assert not router._is_model_healthy(model_id)

    def test_reset_model_health(self, router):
        """Test resetting model health status."""
        model_id = "test-model"

        # Mark as unhealthy
        router._health_status[model_id] = False

        # Reset
        router.reset_model_health(model_id)

        # Should be healthy again
        assert router._is_model_healthy(model_id)

    def test_model_healthy_by_default(self, router):
        """Test new models are healthy by default."""
        assert router._is_model_healthy("new-unknown-model")

    @pytest.mark.asyncio
    async def test_constraints_respected(self, router):
        """Test that constraints are respected in model selection."""
        # This test would need more complex mocking
        # For now, we test that constraints are passed correctly
        constraints = ModelConstraints(
            max_cost_per_request=0.01,
            max_latency_ms=1000.0,
            min_quality_score=0.90
        )

        candidates = router._get_viable_candidates(
            ModelCapability.SPEED,
            constraints
        )

        # All candidates should meet quality constraint
        assert all(quality >= 0.90 for _, quality in candidates)

    def test_get_nonexistent_model_metrics(self, router):
        """Test getting metrics for non-existent model."""
        metrics = router.get_model_metrics("nonexistent-model")
        assert metrics == {}


@pytest.mark.integration
class TestModelRouterIntegration:
    """Integration tests for model router."""

    @pytest.mark.asyncio
    async def test_full_routing_workflow(self):
        """Test complete routing workflow."""
        router = ModelRouter()

        # Mock the API call to avoid actual model invocation
        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            return_value="Generated code:\ndef hello(): print('Hello')"
        ):
            result = await router.route_to_best_model(
                "Generate a hello world function in Python",
                ModelCapability.CODE_GENERATION
            )

            assert "response" in result
            assert "model_id" in result
            assert "Generated code" in result["response"]

    @pytest.mark.asyncio
    async def test_capability_based_selection(self):
        """Test that different capabilities select different models."""
        router = ModelRouter()

        async def mock_api(model_id, prompt):
            return f"Response from {model_id}"

        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            side_effect=mock_api
        ):
            # Get model for reasoning
            reasoning_result = await router.route_to_best_model(
                "Complex reasoning task",
                ModelCapability.REASONING
            )

            # Get model for speed
            speed_result = await router.route_to_best_model(
                "Quick task",
                ModelCapability.SPEED
            )

            # Models might be different (or same if best at both)
            # But both should succeed
            assert "response" in reasoning_result
            assert "response" in speed_result

    @pytest.mark.asyncio
    async def test_performance_tracking_across_requests(self):
        """Test performance tracking across multiple requests."""
        router = ModelRouter()

        request_count = {"count": 0}

        async def tracked_api(*args, **kwargs):
            request_count["count"] += 1
            if request_count["count"] % 3 == 0:
                raise ModelException("Intermittent failure")
            return "Success"

        with patch.object(
            router,
            '_call_model_api',
            new_callable=AsyncMock,
            side_effect=tracked_api
        ):
            # Make multiple requests
            results = []
            for i in range(10):
                try:
                    result = await router.route_to_best_model(
                        f"Request {i}",
                        ModelCapability.SPEED
                    )
                    results.append(result)
                except Exception:
                    pass  # Some will fail

            # Should have some successful results
            assert len(results) > 0

            # Check that metrics were tracked
            # Note: exact metrics depend on which models were tried
            # and failover behavior
            assert request_count["count"] >= 10
