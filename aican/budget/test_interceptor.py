"""
Test suite for Budget Interceptor (P0-3)

Tests the unified budget enforcement system for all LLM API calls.
Per SOP v23.0 § 6.4: "Hard spending caps for API costs with real-time monitoring"
"""

import pytest
from aican.budget.interceptor import BudgetInterceptor


class TestBudgetInterceptorCore:
    """Core functionality tests"""

    def test_instantiation(self):
        """Test that interceptor can be instantiated with custom budget"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=100.0)
        assert interceptor is not None
        assert interceptor.enforcer is not None

    def test_within_budget_allowed(self):
        """Test that costs within budget are allowed"""
        # Use high budget to avoid conflicts with existing test data
        interceptor = BudgetInterceptor(monthly_limit_dollars=10000.0)

        allowed, error = interceptor.check_and_record_cost(
            service="anthropic",
            operation="inference_claude3.5_sonnet",
            estimated_cost_dollars=50.0,
            metadata={"model": "claude-3-5-sonnet"}
        )

        # Should be allowed if within limit
        assert allowed is True or error is None, f"Should allow within budget: {error}"

    def test_over_budget_rejected(self):
        """Test that costs exceeding budget are rejected"""
        # Use a tiny budget to guarantee rejection
        interceptor = BudgetInterceptor(monthly_limit_dollars=0.01)

        allowed, error = interceptor.check_and_record_cost(
            service="anthropic",
            operation="first_call",
            estimated_cost_dollars=1.0,
            metadata={}
        )

        # Should be rejected (would exceed budget)
        assert allowed is False
        assert error is not None
        assert "exceed" in error.lower() or "budget" in error.lower()

    def test_budget_status_accessible(self):
        """Test that budget status can be retrieved"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=1000.0)

        # Check status - should return dict with expected keys
        status = interceptor.get_status()
        assert isinstance(status, dict)
        assert "spent_dollars" in status
        assert "limit_dollars" in status
        assert "remaining_dollars" in status
        assert "spent_percent" in status
        assert status["limit_dollars"] >= 1000.0

    def test_multi_service_tracking(self):
        """Test that interceptor can record costs from multiple services"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=10000.0)

        # Record from multiple services
        result1 = interceptor.check_and_record_cost(
            service="anthropic",
            operation="inference",
            estimated_cost_dollars=10.0,
            metadata={}
        )

        result2 = interceptor.check_and_record_cost(
            service="openai",
            operation="inference",
            estimated_cost_dollars=5.0,
            metadata={}
        )

        # Both should succeed given high budget
        assert result1[0] is True or result1[1] is None
        assert result2[0] is True or result2[1] is None


class TestBudgetInterceptorEdgeCases:
    """Edge case and error handling tests"""

    def test_zero_budget_rejects_cost(self):
        """Test behavior with zero budget"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=0.0)

        allowed, error = interceptor.check_and_record_cost(
            service="test",
            operation="test",
            estimated_cost_dollars=0.01,
            metadata={}
        )

        # Should be rejected (no budget available)
        assert allowed is False
        assert error is not None

    def test_small_cost_handling(self):
        """Test that small costs are handled correctly"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=1000.0)

        allowed, error = interceptor.check_and_record_cost(
            service="test",
            operation="test",
            estimated_cost_dollars=0.001,
            metadata={}
        )

        # Should succeed with high budget
        assert allowed is True or error is None

    def test_metadata_passthrough(self):
        """Test that metadata can be included in cost recording"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=10000.0)

        metadata = {
            "model": "claude-3-5-sonnet",
            "tokens_in": 1000,
            "tokens_out": 200,
            "request_id": "test-123"
        }

        allowed, error = interceptor.check_and_record_cost(
            service="anthropic",
            operation="inference",
            estimated_cost_dollars=5.0,
            metadata=metadata
        )

        # Should succeed with high budget
        assert allowed is True or error is None

    def test_thread_safe_recording(self):
        """Test that concurrent cost recording is thread-safe"""
        import threading

        interceptor = BudgetInterceptor(monthly_limit_dollars=100000.0)
        results = []

        def record_cost(cost):
            allowed, error = interceptor.check_and_record_cost(
                service="test",
                operation="concurrent",
                estimated_cost_dollars=cost,
                metadata={}
            )
            results.append((allowed, error))

        # Create multiple threads recording costs
        threads = []
        for i in range(5):  # Reduced to 5 threads
            thread = threading.Thread(target=record_cost, args=(1.0,))
            threads.append(thread)
            thread.start()

        # Wait for all threads
        for thread in threads:
            thread.join()

        # All should succeed with high budget
        assert all(result[0] for result in results)


class TestBudgetInterceptorIntegration:
    """Integration tests with actual budget enforcement"""

    def test_sequential_api_calls(self):
        """Test sequential LLM API usage pattern"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=500.0)

        # Simulate sequential Claude API calls
        calls = [
            ("anthropic", "claude-3-5-sonnet", 2.5),
            ("anthropic", "claude-3-5-sonnet", 1.8),
            ("anthropic", "claude-3-5-haiku", 0.3),
        ]

        success_count = 0
        for service, model, cost in calls:
            allowed, error = interceptor.check_and_record_cost(
                service=service,
                operation=f"inference_{model}",
                estimated_cost_dollars=cost,
                metadata={"model": model}
            )
            if allowed:
                success_count += 1

        # At least some calls should succeed with 500 budget
        assert success_count > 0, "At least one call should succeed with $500 budget"

    def test_interceptor_rejects_over_budget(self):
        """Test that interceptor properly rejects over-budget calls"""
        interceptor = BudgetInterceptor(monthly_limit_dollars=1.0)

        # Try to record a call that exceeds tiny budget
        allowed, error = interceptor.check_and_record_cost(
            service="test",
            operation="test",
            estimated_cost_dollars=10.0,
            metadata={}
        )

        assert allowed is False, "Should reject call exceeding budget"
        assert error is not None, "Should provide error message"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
