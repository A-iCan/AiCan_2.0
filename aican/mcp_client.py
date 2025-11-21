#!/usr/bin/env python3
"""
MCP Client for Budget-Controlled Anthropic API Routing

This module provides centralized Anthropic API client instantiation with:
- Budget tracking and enforcement
- Rate limiting
- Usage monitoring
- Cost control mechanisms
- Audit logging

Usage:
    Instead of:
        from anthropic import Anthropic
        client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    Use:
        from aican.mcp_client import get_anthropic_client
        client = get_anthropic_client()  # Budget-controlled MCP routing
"""

from __future__ import annotations

import os
import sys
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from pathlib import Path
import json

# Import standard library logging before local imports to avoid name collision
import logging

logger = logging.getLogger(__name__)


@dataclass
class BudgetConfig:
    """Budget configuration for API usage"""
    
    daily_limit_usd: float = 100.0
    hourly_limit_usd: float = 20.0
    per_request_limit_tokens: int = 100000
    warning_threshold_pct: float = 0.8  # Warn at 80% of budget
    enable_hard_limits: bool = True
    enable_logging: bool = True


@dataclass
class UsageMetrics:
    """Track API usage metrics"""
    
    total_requests: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    requests_by_model: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    tokens_by_model: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    cost_by_model: Dict[str, float] = field(default_factory=lambda: defaultdict(float))
    last_reset: datetime = field(default_factory=datetime.now)
    errors: int = 0
    rate_limit_hits: int = 0


class BudgetTracker:
    """Track and enforce budget limits for Anthropic API usage"""
    
    # Token pricing (as of 2024, subject to change)
    # Prices in USD per million tokens
    PRICING = {
        "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
        "claude-3-5-sonnet-20240620": {"input": 3.0, "output": 15.0},
        "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
        "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    }
    
    def __init__(self, config: BudgetConfig):
        self.config = config
        self.hourly_usage = UsageMetrics()
        self.daily_usage = UsageMetrics()
        self._lock = threading.Lock()
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup audit logging"""
        if self.config.enable_logging:
            log_dir = Path("logs/mcp_api_usage")
            log_dir.mkdir(parents=True, exist_ok=True)
            
            handler = logging.FileHandler(log_dir / f"api_usage_{datetime.now():%Y%m%d}.log")
            handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
    
    def _reset_if_needed(self):
        """Reset usage metrics if time period has elapsed"""
        now = datetime.now()
        
        # Reset hourly
        if now - self.hourly_usage.last_reset >= timedelta(hours=1):
            logger.info(
                f"Hourly reset - Requests: {self.hourly_usage.total_requests}, "
                f"Tokens: {self.hourly_usage.total_tokens}, "
                f"Cost: ${self.hourly_usage.total_cost_usd:.4f}"
            )
            self.hourly_usage = UsageMetrics()
        
        # Reset daily
        if now - self.daily_usage.last_reset >= timedelta(days=1):
            logger.info(
                f"Daily reset - Requests: {self.daily_usage.total_requests}, "
                f"Tokens: {self.daily_usage.total_tokens}, "
                f"Cost: ${self.daily_usage.total_cost_usd:.4f}"
            )
            self.daily_usage = UsageMetrics()
    
    def calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for a request"""
        if model not in self.PRICING:
            logger.warning(f"Unknown model {model}, using Claude 3 Sonnet pricing")
            model = "claude-3-sonnet-20240229"
        
        pricing = self.PRICING[model]
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        
        return input_cost + output_cost
    
    def check_budget(self, estimated_tokens: int = 4000) -> tuple[bool, str]:
        """
        Check if request is within budget
        
        Returns:
            (allowed, reason) - allowed is True if request can proceed
        """
        with self._lock:
            self._reset_if_needed()
            
            # Estimate cost (assuming Claude 3.5 Sonnet)
            estimated_cost = self.calculate_cost(
                "claude-3-5-sonnet-20241022",
                estimated_tokens // 2,  # Assume 50/50 split
                estimated_tokens // 2
            )
            
            # Check hourly limit
            if self.config.enable_hard_limits:
                if self.hourly_usage.total_cost_usd + estimated_cost > self.config.hourly_limit_usd:
                    return False, f"Hourly budget limit reached: ${self.hourly_usage.total_cost_usd:.2f} / ${self.config.hourly_limit_usd:.2f}"
                
                # Check daily limit
                if self.daily_usage.total_cost_usd + estimated_cost > self.config.daily_limit_usd:
                    return False, f"Daily budget limit reached: ${self.daily_usage.total_cost_usd:.2f} / ${self.config.daily_limit_usd:.2f}"
            
            # Check warning threshold
            hourly_pct = self.hourly_usage.total_cost_usd / self.config.hourly_limit_usd
            daily_pct = self.daily_usage.total_cost_usd / self.config.daily_limit_usd
            
            if hourly_pct >= self.config.warning_threshold_pct:
                logger.warning(
                    f"⚠️  Hourly budget at {hourly_pct*100:.1f}% "
                    f"(${self.hourly_usage.total_cost_usd:.2f} / ${self.config.hourly_limit_usd:.2f})"
                )
            
            if daily_pct >= self.config.warning_threshold_pct:
                logger.warning(
                    f"⚠️  Daily budget at {daily_pct*100:.1f}% "
                    f"(${self.daily_usage.total_cost_usd:.2f} / ${self.config.daily_limit_usd:.2f})"
                )
            
            return True, "OK"
    
    def record_usage(self, model: str, input_tokens: int, output_tokens: int):
        """Record API usage"""
        with self._lock:
            cost = self.calculate_cost(model, input_tokens, output_tokens)
            total_tokens = input_tokens + output_tokens
            
            # Update hourly metrics
            self.hourly_usage.total_requests += 1
            self.hourly_usage.total_tokens += total_tokens
            self.hourly_usage.total_cost_usd += cost
            self.hourly_usage.requests_by_model[model] += 1
            self.hourly_usage.tokens_by_model[model] += total_tokens
            self.hourly_usage.cost_by_model[model] += cost
            
            # Update daily metrics
            self.daily_usage.total_requests += 1
            self.daily_usage.total_tokens += total_tokens
            self.daily_usage.total_cost_usd += cost
            self.daily_usage.requests_by_model[model] += 1
            self.daily_usage.tokens_by_model[model] += total_tokens
            self.daily_usage.cost_by_model[model] += cost
            
            if self.config.enable_logging:
                logger.info(
                    f"API Request - Model: {model}, "
                    f"Tokens: {total_tokens} (in:{input_tokens}, out:{output_tokens}), "
                    f"Cost: ${cost:.4f}, "
                    f"Daily Total: ${self.daily_usage.total_cost_usd:.4f}"
                )
    
    def record_error(self):
        """Record an API error"""
        with self._lock:
            self.hourly_usage.errors += 1
            self.daily_usage.errors += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current usage statistics"""
        with self._lock:
            return {
                "hourly": {
                    "requests": self.hourly_usage.total_requests,
                    "tokens": self.hourly_usage.total_tokens,
                    "cost_usd": round(self.hourly_usage.total_cost_usd, 4),
                    "limit_usd": self.config.hourly_limit_usd,
                    "utilization_pct": round(
                        (self.hourly_usage.total_cost_usd / self.config.hourly_limit_usd) * 100, 2
                    ),
                    "errors": self.hourly_usage.errors,
                },
                "daily": {
                    "requests": self.daily_usage.total_requests,
                    "tokens": self.daily_usage.total_tokens,
                    "cost_usd": round(self.daily_usage.total_cost_usd, 4),
                    "limit_usd": self.config.daily_limit_usd,
                    "utilization_pct": round(
                        (self.daily_usage.total_cost_usd / self.config.daily_limit_usd) * 100, 2
                    ),
                    "errors": self.daily_usage.errors,
                },
                "by_model": {
                    model: {
                        "requests": self.daily_usage.requests_by_model[model],
                        "tokens": self.daily_usage.tokens_by_model[model],
                        "cost_usd": round(self.daily_usage.cost_by_model[model], 4),
                    }
                    for model in self.daily_usage.requests_by_model.keys()
                },
            }


class BudgetControlledAnthropicClient:
    """Wrapper around Anthropic client with budget controls"""
    
    def __init__(self, api_key: Optional[str] = None, budget_config: Optional[BudgetConfig] = None):
        """
        Initialize budget-controlled Anthropic client
        
        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            budget_config: Budget configuration (defaults to conservative limits)
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            logger.warning("No Anthropic API key provided - client will fail on actual API calls")
        
        self.budget_config = budget_config or BudgetConfig()
        self.budget_tracker = BudgetTracker(self.budget_config)
        
        # Lazy-load Anthropic to avoid import errors if not installed
        self._client = None
        self._client_initialized = False
    
    def _get_client(self):
        """Lazy-load Anthropic client"""
        if not self._client_initialized:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
                self._client_initialized = True
                logger.info("Anthropic client initialized with budget controls")
            except ImportError:
                logger.error(
                    "anthropic package not installed. "
                    "Install with: pip install anthropic"
                )
                raise
        return self._client
    
    @property
    def messages(self):
        """Access messages API with budget controls"""
        return BudgetControlledMessages(self)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics"""
        return self.budget_tracker.get_stats()
    
    def reset_budgets(self):
        """Manually reset budget counters (for testing)"""
        self.budget_tracker.hourly_usage = UsageMetrics()
        self.budget_tracker.daily_usage = UsageMetrics()


class BudgetControlledMessages:
    """Budget-controlled messages API"""
    
    def __init__(self, client: BudgetControlledAnthropicClient):
        self.client = client
    
    def create(self, **kwargs):
        """
        Create a message with budget controls
        
        All standard Anthropic API parameters are supported.
        Budget checks happen before the API call.
        """
        # Estimate tokens from messages
        estimated_tokens = self._estimate_tokens(kwargs.get("messages", []))
        estimated_tokens += kwargs.get("max_tokens", 4096)
        
        # Check budget
        allowed, reason = self.client.budget_tracker.check_budget(estimated_tokens)
        if not allowed:
            error_msg = f"Budget limit exceeded: {reason}"
            logger.error(error_msg)
            self.client.budget_tracker.record_error()
            raise RuntimeError(error_msg)
        
        # Make API call
        try:
            actual_client = self.client._get_client()
            response = actual_client.messages.create(**kwargs)
            
            # Record usage
            model = kwargs.get("model", "claude-3-5-sonnet-20241022")
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            
            self.client.budget_tracker.record_usage(model, input_tokens, output_tokens)
            
            return response
            
        except Exception as e:
            logger.error(f"API call failed: {e}")
            self.client.budget_tracker.record_error()
            raise
    
    def _estimate_tokens(self, messages: list) -> int:
        """Rough estimation of tokens in messages"""
        total_chars = 0
        for message in messages:
            if isinstance(message.get("content"), str):
                total_chars += len(message["content"])
            elif isinstance(message.get("content"), list):
                for content_block in message["content"]:
                    if isinstance(content_block, dict) and "text" in content_block:
                        total_chars += len(content_block["text"])
        
        # Rough estimate: 1 token ≈ 4 characters
        return total_chars // 4


# Global client instance
_global_client: Optional[BudgetControlledAnthropicClient] = None
_global_lock = threading.Lock()


def get_anthropic_client(
    api_key: Optional[str] = None,
    budget_config: Optional[BudgetConfig] = None,
    force_new: bool = False
) -> BudgetControlledAnthropicClient:
    """
    Get budget-controlled Anthropic client (singleton by default)
    
    Args:
        api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
        budget_config: Budget configuration (defaults to conservative limits)
        force_new: Force creation of new client instead of using singleton
    
    Returns:
        BudgetControlledAnthropicClient instance
    
    Example:
        # Basic usage
        client = get_anthropic_client()
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Hello!"}]
        )
        
        # With custom budget
        from aican.mcp_client import get_anthropic_client, BudgetConfig
        
        budget = BudgetConfig(
            daily_limit_usd=50.0,
            hourly_limit_usd=10.0
        )
        client = get_anthropic_client(budget_config=budget)
    """
    global _global_client
    
    if force_new or _global_client is None:
        with _global_lock:
            if force_new or _global_client is None:
                _global_client = BudgetControlledAnthropicClient(
                    api_key=api_key,
                    budget_config=budget_config
                )
    
    return _global_client


def get_usage_stats() -> Dict[str, Any]:
    """Get usage statistics from global client"""
    if _global_client:
        return _global_client.get_stats()
    return {"error": "No client initialized yet"}


def reset_budgets():
    """Reset budget counters (for testing)"""
    if _global_client:
        _global_client.reset_budgets()


# Convenience function for backward compatibility
def create_anthropic_client(api_key: Optional[str] = None) -> BudgetControlledAnthropicClient:
    """
    Create Anthropic client with default budget controls
    
    This is an alias for get_anthropic_client() for backward compatibility
    """
    return get_anthropic_client(api_key=api_key)


if __name__ == "__main__":
    # Demo usage
    logging.basicConfig(level=logging.INFO)
    
    print("MCP Budget-Controlled Anthropic Client Demo")
    print("=" * 60)
    
    # Get client
    client = get_anthropic_client()
    
    # Show initial stats
    print("\nInitial Stats:")
    print(json.dumps(client.get_stats(), indent=2))
    
    print("\n✅ MCP client initialized successfully")
    print("Replace direct Anthropic() instantiation with get_anthropic_client()")
