#!/usr/bin/env python3
"""
Comprehensive tests for MCP Budget-Controlled Anthropic Client

Tests cover:
- Budget tracking and enforcement
- Rate limiting
- Usage monitoring
- Error handling
- Multi-threaded access
"""

import pytest
import os
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
from dataclasses import dataclass

from aican.mcp_client import (
    get_anthropic_client,
    BudgetConfig,
    BudgetTracker,
    BudgetControlledAnthropicClient,
    UsageMetrics,
    reset_budgets,
    get_usage_stats,
)


@pytest.fixture
def budget_config():
    """Test budget configuration"""
    return BudgetConfig(
        daily_limit_usd=10.0,
        hourly_limit_usd=2.0,
        per_request_limit_tokens=50000,
        warning_threshold_pct=0.7,
        enable_hard_limits=True,
        enable_logging=False,  # Disable logging in tests
    )


@pytest.fixture
def budget_tracker(budget_config):
    """Create budget tracker for testing"""
    return BudgetTracker(budget_config)


@pytest.fixture
def mcp_client(budget_config):
    """Create MCP client for testing"""
    # Reset global state before each test
    reset_budgets()
    return get_anthropic_client(
        api_key="test_api_key",
        budget_config=budget_config,
        force_new=True
    )


class TestBudgetConfig:
    """Test budget configuration"""
    
    def test_default_config(self):
        """Test default budget configuration"""
        config = BudgetConfig()
        assert config.daily_limit_usd == 100.0
        assert config.hourly_limit_usd == 20.0
        assert config.per_request_limit_tokens == 100000
        assert config.warning_threshold_pct == 0.8
        assert config.enable_hard_limits is True
    
    def test_custom_config(self, budget_config):
        """Test custom budget configuration"""
        assert budget_config.daily_limit_usd == 10.0
        assert budget_config.hourly_limit_usd == 2.0
        assert budget_config.warning_threshold_pct == 0.7


class TestBudgetTracker:
    """Test budget tracking functionality"""
    
    def test_initialization(self, budget_tracker):
        """Test budget tracker initialization"""
        assert budget_tracker.hourly_usage.total_requests == 0
        assert budget_tracker.daily_usage.total_requests == 0
        assert budget_tracker.hourly_usage.total_cost_usd == 0.0
        assert budget_tracker.daily_usage.total_cost_usd == 0.0
    
    def test_cost_calculation_sonnet(self, budget_tracker):
        """Test cost calculation for Claude 3.5 Sonnet"""
        # Input: 1000 tokens, Output: 2000 tokens
        # Cost: (1000/1M * $3) + (2000/1M * $15) = $0.003 + $0.03 = $0.033
        cost = budget_tracker.calculate_cost("claude-3-5-sonnet-20241022", 1000, 2000)
        assert abs(cost - 0.033) < 0.0001
    
    def test_cost_calculation_opus(self, budget_tracker):
        """Test cost calculation for Claude 3 Opus"""
        # Input: 1000 tokens, Output: 1000 tokens
        # Cost: (1000/1M * $15) + (1000/1M * $75) = $0.015 + $0.075 = $0.09
        cost = budget_tracker.calculate_cost("claude-3-opus-20240229", 1000, 1000)
        assert abs(cost - 0.09) < 0.0001
    
    def test_cost_calculation_haiku(self, budget_tracker):
        """Test cost calculation for Claude 3 Haiku"""
        # Input: 1000 tokens, Output: 1000 tokens
        # Cost: (1000/1M * $0.25) + (1000/1M * $1.25) = $0.00025 + $0.00125 = $0.0015
        cost = budget_tracker.calculate_cost("claude-3-haiku-20240307", 1000, 1000)
        assert abs(cost - 0.0015) < 0.0001
    
    def test_unknown_model_fallback(self, budget_tracker):
        """Test unknown model falls back to Sonnet pricing"""
        cost = budget_tracker.calculate_cost("unknown-model", 1000, 2000)
        expected_cost = budget_tracker.calculate_cost("claude-3-sonnet-20240229", 1000, 2000)
        assert abs(cost - expected_cost) < 0.0001
    
    def test_check_budget_within_limits(self, budget_tracker):
        """Test budget check when within limits"""
        allowed, reason = budget_tracker.check_budget(estimated_tokens=1000)
        assert allowed is True
        assert reason == "OK"
    
    def test_check_budget_hourly_limit(self, budget_tracker):
        """Test hourly budget limit enforcement"""
        # Use up hourly budget
        # Hourly limit is $2.00
        # Record $2.10 worth of usage (exceeds hourly)
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 60000, 60000)  # ~$1.08
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 60000, 60000)  # ~$1.08
        # Total: ~$2.16 which exceeds hourly limit of $2.00
        
        # Try to use more - should be blocked
        allowed, reason = budget_tracker.check_budget(estimated_tokens=10000)
        assert allowed is False
        assert "Hourly budget limit reached" in reason
    
    def test_check_budget_daily_limit(self, budget_tracker):
        """Test daily budget limit enforcement"""
        # Temporarily increase hourly limit to test daily limit
        budget_tracker.config.hourly_limit_usd = 20.0  # High hourly to not hit it first
        
        # Use up daily budget
        # Daily limit is $10.00
        budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)  # ~$4.50
        budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)  # ~$4.50
        budget_tracker.record_usage("claude-3-opus-20240229", 12000, 12000)  # ~$1.08
        # Total: ~$10.08, exceeds $10.00 daily limit
        
        # Try to use more - should be blocked by daily limit
        allowed, reason = budget_tracker.check_budget(estimated_tokens=10000)
        assert allowed is False
        assert "Daily budget limit reached" in reason
    
    def test_record_usage(self, budget_tracker):
        """Test recording API usage"""
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 2000)
        
        assert budget_tracker.hourly_usage.total_requests == 1
        assert budget_tracker.hourly_usage.total_tokens == 3000
        assert budget_tracker.hourly_usage.total_cost_usd > 0
        
        assert budget_tracker.daily_usage.total_requests == 1
        assert budget_tracker.daily_usage.total_tokens == 3000
        assert budget_tracker.daily_usage.total_cost_usd > 0
    
    def test_record_multiple_usage(self, budget_tracker):
        """Test recording multiple API usages"""
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 1000)
        budget_tracker.record_usage("claude-3-haiku-20240307", 2000, 2000)
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 500, 500)
        
        assert budget_tracker.hourly_usage.total_requests == 3
        assert budget_tracker.daily_usage.total_requests == 3
        assert budget_tracker.hourly_usage.requests_by_model["claude-3-5-sonnet-20241022"] == 2
        assert budget_tracker.hourly_usage.requests_by_model["claude-3-haiku-20240307"] == 1
    
    def test_record_error(self, budget_tracker):
        """Test recording API errors"""
        budget_tracker.record_error()
        assert budget_tracker.hourly_usage.errors == 1
        assert budget_tracker.daily_usage.errors == 1
    
    def test_get_stats(self, budget_tracker):
        """Test getting usage statistics"""
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 2000)
        
        stats = budget_tracker.get_stats()
        
        assert "hourly" in stats
        assert "daily" in stats
        assert "by_model" in stats
        
        assert stats["hourly"]["requests"] == 1
        assert stats["hourly"]["tokens"] == 3000
        assert stats["hourly"]["cost_usd"] > 0
        
        assert stats["daily"]["requests"] == 1
        assert stats["daily"]["tokens"] == 3000
    
    def test_hourly_reset(self, budget_tracker):
        """Test hourly usage reset"""
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 1000)
        
        # Manually trigger reset by setting last_reset to past
        budget_tracker.hourly_usage.last_reset = datetime.now() - timedelta(hours=2)
        
        # This should trigger a reset
        budget_tracker._reset_if_needed()
        
        assert budget_tracker.hourly_usage.total_requests == 0
        assert budget_tracker.hourly_usage.total_cost_usd == 0.0
    
    def test_daily_reset(self, budget_tracker):
        """Test daily usage reset"""
        budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 1000)
        
        # Manually trigger reset by setting last_reset to past
        budget_tracker.daily_usage.last_reset = datetime.now() - timedelta(days=2)
        
        # This should trigger a reset
        budget_tracker._reset_if_needed()
        
        assert budget_tracker.daily_usage.total_requests == 0
        assert budget_tracker.daily_usage.total_cost_usd == 0.0


class TestBudgetControlledAnthropicClient:
    """Test budget-controlled client"""
    
    def test_initialization_with_api_key(self):
        """Test client initialization with API key"""
        client = BudgetControlledAnthropicClient(api_key="test_key")
        assert client.api_key == "test_key"
    
    def test_initialization_from_env(self):
        """Test client initialization from environment variable"""
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "env_key"}):
            client = BudgetControlledAnthropicClient()
            assert client.api_key == "env_key"
    
    def test_initialization_no_key_warning(self):
        """Test warning when no API key provided"""
        with patch.dict(os.environ, {}, clear=True):
            client = BudgetControlledAnthropicClient()
            assert client.api_key is None
    
    def test_client_has_messages_api(self, mcp_client):
        """Test client has messages API"""
        assert hasattr(mcp_client, "messages")
        assert mcp_client.messages is not None
    
    def test_get_stats(self, mcp_client):
        """Test getting statistics from client"""
        stats = mcp_client.get_stats()
        assert "hourly" in stats
        assert "daily" in stats
    
    def test_reset_budgets(self, mcp_client):
        """Test manual budget reset"""
        # Add some usage
        mcp_client.budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 1000)
        
        # Reset
        mcp_client.reset_budgets()
        
        # Check reset worked
        assert mcp_client.budget_tracker.hourly_usage.total_requests == 0
        assert mcp_client.budget_tracker.daily_usage.total_requests == 0


class TestBudgetControlledMessages:
    """Test budget-controlled messages API"""
    
    def test_messages_create_budget_check(self, mcp_client):
        """Test budget check before API call"""
        # Fill up the budget
        mcp_client.budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)
        mcp_client.budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)
        
        # Try to make a call - should fail
        with pytest.raises(RuntimeError, match="Budget limit exceeded"):
            mcp_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": "Hello"}]
            )
    
    def test_token_estimation(self, mcp_client):
        """Test token estimation from messages"""
        messages = [
            {"role": "user", "content": "Hello " * 100},  # ~600 chars
            {"role": "assistant", "content": "Hi " * 100},  # ~300 chars
        ]
        
        estimated = mcp_client.messages._estimate_tokens(messages)
        # Rough estimate: 900 chars / 4 = 225 tokens
        assert 200 <= estimated <= 300
    
    def test_token_estimation_with_content_blocks(self, mcp_client):
        """Test token estimation with content blocks"""
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Hello " * 100},
                ]
            }
        ]
        
        estimated = mcp_client.messages._estimate_tokens(messages)
        assert estimated > 0
    
    @patch('aican.mcp_client.BudgetControlledAnthropicClient._get_client')
    def test_messages_create_success(self, mock_get_client, mcp_client):
        """Test successful message creation with budget tracking"""
        # Mock the Anthropic client
        mock_response = MagicMock()
        mock_response.usage.input_tokens = 100
        mock_response.usage.output_tokens = 200
        
        mock_messages = MagicMock()
        mock_messages.create.return_value = mock_response
        
        mock_client = MagicMock()
        mock_client.messages = mock_messages
        mock_get_client.return_value = mock_client
        
        # Make the call
        response = mcp_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello"}]
        )
        
        # Verify response
        assert response == mock_response
        
        # Verify usage was recorded
        stats = mcp_client.get_stats()
        assert stats["hourly"]["requests"] == 1
        assert stats["hourly"]["tokens"] == 300
    
    @patch('aican.mcp_client.BudgetControlledAnthropicClient._get_client')
    def test_messages_create_api_error(self, mock_get_client, mcp_client):
        """Test API error handling"""
        # Mock API error
        mock_messages = MagicMock()
        mock_messages.create.side_effect = Exception("API Error")
        
        mock_client = MagicMock()
        mock_client.messages = mock_messages
        mock_get_client.return_value = mock_client
        
        # Make the call - should raise
        with pytest.raises(Exception, match="API Error"):
            mcp_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": "Hello"}]
            )
        
        # Verify error was recorded
        assert mcp_client.budget_tracker.hourly_usage.errors == 1


class TestGlobalClientFunctions:
    """Test global client access functions"""
    
    def test_get_anthropic_client_singleton(self):
        """Test singleton behavior of get_anthropic_client"""
        reset_budgets()
        
        client1 = get_anthropic_client(api_key="test_key", force_new=True)
        client2 = get_anthropic_client()
        
        # Should be the same instance
        assert client1 is client2
    
    def test_get_anthropic_client_force_new(self):
        """Test forcing new client creation"""
        reset_budgets()
        
        client1 = get_anthropic_client(api_key="test_key", force_new=True)
        client2 = get_anthropic_client(api_key="test_key", force_new=True)
        
        # Should be different instances
        assert client1 is not client2
    
    def test_get_usage_stats_no_client(self):
        """Test getting stats when no client exists"""
        # This might not work due to global state, but we test the function
        stats = get_usage_stats()
        assert stats is not None
    
    def test_reset_budgets_function(self):
        """Test global reset_budgets function"""
        client = get_anthropic_client(api_key="test_key", force_new=True)
        client.budget_tracker.record_usage("claude-3-5-sonnet-20241022", 1000, 1000)
        
        reset_budgets()
        
        stats = client.get_stats()
        assert stats["hourly"]["requests"] == 0


class TestConcurrency:
    """Test thread safety"""
    
    def test_concurrent_usage_recording(self, budget_tracker):
        """Test concurrent usage recording is thread-safe"""
        import threading
        
        def record_usage():
            for _ in range(10):
                budget_tracker.record_usage("claude-3-5-sonnet-20241022", 100, 100)
        
        threads = [threading.Thread(target=record_usage) for _ in range(5)]
        
        for t in threads:
            t.start()
        
        for t in threads:
            t.join()
        
        # Should have recorded 50 requests total (5 threads * 10 requests)
        assert budget_tracker.hourly_usage.total_requests == 50
        assert budget_tracker.daily_usage.total_requests == 50
    
    def test_concurrent_budget_checks(self, budget_tracker):
        """Test concurrent budget checks are thread-safe"""
        import threading
        
        results = []
        
        def check_budget():
            allowed, reason = budget_tracker.check_budget(1000)
            results.append((allowed, reason))
        
        threads = [threading.Thread(target=check_budget) for _ in range(10)]
        
        for t in threads:
            t.start()
        
        for t in threads:
            t.join()
        
        # All should succeed since we haven't used budget
        assert all(allowed for allowed, _ in results)


class TestIntegration:
    """Integration tests"""
    
    def test_full_workflow_within_budget(self, budget_config):
        """Test complete workflow within budget"""
        client = get_anthropic_client(
            api_key="test_key",
            budget_config=budget_config,
            force_new=True
        )
        
        # Record some usage
        client.budget_tracker.record_usage("claude-3-haiku-20240307", 500, 500)
        
        # Check we can still make requests
        allowed, reason = client.budget_tracker.check_budget(1000)
        assert allowed is True
        
        # Get stats
        stats = client.get_stats()
        assert stats["hourly"]["requests"] == 1
        assert stats["daily"]["requests"] == 1
    
    def test_full_workflow_exceeds_budget(self, budget_config):
        """Test workflow that exceeds budget"""
        client = get_anthropic_client(
            api_key="test_key",
            budget_config=budget_config,
            force_new=True
        )
        
        # Use up all budget
        client.budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)
        client.budget_tracker.record_usage("claude-3-opus-20240229", 50000, 50000)
        
        # Check we cannot make more requests
        allowed, reason = client.budget_tracker.check_budget(1000)
        assert allowed is False
        assert "budget limit reached" in reason.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
