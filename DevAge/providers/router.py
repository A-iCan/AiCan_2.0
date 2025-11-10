"""
Provider Routing Layer - Factory-Floor v2

Centralized model routing with cost governance and telemetry.

Key Principles:
- API-first: All programmatic agents use explicit provider APIs
- BYOK: Bring Your Own Key for all providers
- Cost tracking: Log all usage with cost estimates
- Budget enforcement: Soft alerts + hard limits
- Telemetry: Full observability for cost forensics
"""

import os
import json
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pathlib import Path
import yaml


class ModelRouter:
    """Routes AI model requests with cost governance and telemetry."""
    
    def __init__(self, config_path: str = "providers/config.yaml"):
        self.config = self._load_config(config_path)
        self.usage_log: list = []
        self.monthly_spend: Dict[str, float] = {}
        
    def _load_config(self, path: str) -> Dict[str, Any]:
        """Load provider configuration from YAML."""
        with open(path, 'r') as f:
            return yaml.safe_load(f)
    
    def _get_provider_config(self, provider: str) -> Dict[str, Any]:
        """Get configuration for a specific provider."""
        return self.config['providers'][provider]
    
    def _check_budget(self, provider: str, cost_estimate: float) -> bool:
        """Check if request is within budget."""
        provider_config = self._get_provider_config(provider)
        monthly_budget = provider_config.get('budget_usd_per_month', 0)
        
        current_spend = self.monthly_spend.get(provider, 0.0)
        if current_spend + cost_estimate > monthly_budget:
            return False
        return True
    
    def _estimate_cost(self, provider: str, model: str, tokens_in: int, tokens_out: int) -> float:
        """Estimate cost based on provider pricing."""
        # Simplified cost estimation - replace with actual pricing tables
        pricing = {
            'anthropic': {
                'claude-sonnet': {'input': 0.000003, 'output': 0.000015},
                'claude-opus': {'input': 0.000015, 'output': 0.000075}
            },
            'google': {
                'gemini-pro': {'input': 0.00000125, 'output': 0.000005},
                'gemini-flash': {'input': 0.000000075, 'output': 0.0000003}
            }
        }
        
        model_pricing = pricing.get(provider, {}).get(model, {'input': 0, 'output': 0})
        cost = (tokens_in * model_pricing['input']) + (tokens_out * model_pricing['output'])
        return cost
    
    def _log_usage(self, entry: Dict[str, Any]):
        """Log usage to telemetry file."""
        self.usage_log.append(entry)
        
        # Write to JSONL file
        log_path = Path(self.config['telemetry']['log_path'])
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(log_path, 'a') as f:
            f.write(json.dumps(entry) + '\n')
    
    def complete(
        self,
        provider: str,
        model: str,
        prompt: str,
        max_tokens: int = 1000,
        service: str = "unknown",
        agent: str = "unknown"
    ) -> Dict[str, Any]:
        """
        Route completion request with cost governance.
        
        Args:
            provider: Provider name (anthropic, google)
            model: Model alias (claude-sonnet, gemini-pro, etc.)
            prompt: Input prompt
            max_tokens: Maximum output tokens
            service: Service name for telemetry
            agent: Agent identifier for telemetry
            
        Returns:
            Response dict with content, usage, and cost metadata
        """
        start_time = time.time()
        
        # Get provider config
        provider_config = self._get_provider_config(provider)
        api_key = os.getenv(provider_config['api_key_env'])
        
        if not api_key:
            raise ValueError(f"API key not found: {provider_config['api_key_env']}")
        
        # Estimate cost before request
        tokens_in = len(prompt.split()) * 1.3  # Rough estimate
        tokens_out_estimate = max_tokens
        cost_estimate = self._estimate_cost(provider, model, int(tokens_in), tokens_out_estimate)
        
        # Check budget
        if not self._check_budget(provider, cost_estimate):
            raise BudgetExceededError(
                f"Budget exceeded for {provider}/{model}. "
                f"Current: ${self.monthly_spend.get(provider, 0):.2f}, "
                f"Request: ${cost_estimate:.4f}"
            )
        
        # Make API call (simplified - implement actual API calls)
        # This is a placeholder - implement actual Anthropic/Google API calls
        response_content = f"[MOCK] Response from {provider}/{model}"
        actual_tokens_out = len(response_content.split()) * 1.3
        
        # Calculate actual cost
        actual_cost = self._estimate_cost(provider, model, int(tokens_in), int(actual_tokens_out))
        latency_ms = int((time.time() - start_time) * 1000)
        
        # Update monthly spend
        self.monthly_spend[provider] = self.monthly_spend.get(provider, 0.0) + actual_cost
        
        # Log usage
        usage_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "provider": provider,
            "model": model,
            "tokens_in": int(tokens_in),
            "tokens_out": int(actual_tokens_out),
            "cost_estimate_usd": round(actual_cost, 6),
            "latency_ms": latency_ms,
            "service": service,
            "agent": agent
        }
        self._log_usage(usage_entry)
        
        return {
            "content": response_content,
            "usage": usage_entry,
            "cost_usd": actual_cost
        }


class BudgetExceededError(Exception):
    """Raised when budget limit is exceeded."""
    pass


# Example usage
if __name__ == "__main__":
    router = ModelRouter("providers/config.example.yaml")
    
    try:
        result = router.complete(
            provider="anthropic",
            model="claude-sonnet",
            prompt="Generate email briefing",
            max_tokens=1000,
            service="email_briefing",
            agent="cu-02"
        )
        print(f"Response: {result['content']}")
        print(f"Cost: ${result['cost_usd']:.4f}")
    except BudgetExceededError as e:
        print(f"Budget error: {e}")

