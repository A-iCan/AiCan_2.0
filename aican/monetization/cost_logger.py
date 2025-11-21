#!/usr/bin/env python3
"""
Production-Grade Cost Logger for P0 Monetization

Tracks LLM API costs in JSONL format following Stripe usage-based billing patterns.
Based on research from top tech companies (Stripe, Salesforce, AWS).

Architecture:
- Simple JSONL append-only log (no database needed for P0)
- Thread-safe file writes
- Automatic cost calculation for OpenAI, Anthropic, Google
- Correlation ID tracking for attribution
- Ready for Stripe Billing API integration (P1)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import threading

# Thread-safe file lock
_write_lock = threading.Lock()


class LLMProvider(str, Enum):
    """Supported LLM providers with pricing"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    CUSTOM = "custom"


# Pricing as of Nov 2025 (per million tokens)
# Source: Official API docs
PRICING = {
    LLMProvider.OPENAI: {
        "gpt-4.5-preview": {"input": 2.50, "output": 10.00},
        "gpt-4-turbo": {"input": 10.00, "output": 30.00},
        "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    },
    LLMProvider.ANTHROPIC: {
        "claude-sonnet-4.5": {"input": 3.00, "output": 15.00},
        "claude-sonnet-3.5": {"input": 3.00, "output": 15.00},
        "claude-haiku-3.5": {"input": 0.25, "output": 1.25},
    },
    LLMProvider.GOOGLE: {
        "gemini-2.0-flash": {"input": 0.075, "output": 0.30},
        "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    },
}


@dataclass
class CostEntry:
    """Single cost entry following Stripe usage event format"""

    # Core identifiers
    timestamp: str  # ISO 8601 with UTC timezone
    correlation_id: str  # Links to bus message or task
    idempotency_key: str  # Prevents duplicate charges

    # Provider and model
    provider: str  # openai, anthropic, google, custom
    model: str  # Specific model name

    # Usage metrics
    tokens_input: int
    tokens_output: int
    tokens_total: int

    # Cost calculation
    cost_input_usd: float
    cost_output_usd: float
    cost_total_usd: float

    # Attribution
    user_id: Optional[str] = None  # For multi-tenant billing
    agent_id: Optional[str] = None  # Which agent made the call
    task_type: Optional[str] = None  # email_analysis, research, etc.

    # Metadata for analytics
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class CostLogger:
    """
    Production-grade cost logger for LLM API usage.

    Features:
    - Thread-safe JSONL append
    - Automatic cost calculation
    - Idempotency key generation
    - Ready for Stripe Billing integration

    Usage:
        logger = CostLogger()
        logger.log_cost(
            provider="openai",
            model="gpt-4.5-preview",
            tokens_input=1000,
            tokens_output=500,
            correlation_id="task-123",
            agent_id="email_agent"
        )
    """

    def __init__(self, log_path: Optional[str] = None):
        """
        Initialize cost logger.

        Args:
            log_path: Path to cost log file (default: DevAge/metrics/costs.jsonl)
        """
        if log_path is None:
            repo_root = Path(__file__).parent.parent.parent
            log_path = repo_root / "DevAge" / "metrics" / "costs.jsonl"

        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_cost(
        self,
        provider: str,
        model: str,
        tokens_input: int,
        tokens_output: int,
        correlation_id: str,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
        task_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> CostEntry:
        """
        Log LLM API cost with automatic calculation.

        Args:
            provider: LLM provider (openai, anthropic, google, custom)
            model: Model name (e.g., gpt-4.5-preview)
            tokens_input: Input tokens used
            tokens_output: Output tokens generated
            correlation_id: Links to bus message or task
            agent_id: Which agent made the call
            user_id: For multi-tenant billing attribution
            task_type: Type of task (email_analysis, research, etc.)
            metadata: Additional metadata
            idempotency_key: Optional idempotency key (auto-generated if not provided)

        Returns:
            CostEntry with calculated costs
        """
        # Calculate costs
        cost_input, cost_output = self._calculate_costs(
            provider, model, tokens_input, tokens_output
        )

        # Generate idempotency key if not provided
        if idempotency_key is None:
            idempotency_key = f"{correlation_id}:{model}:{tokens_input}:{tokens_output}:{datetime.now(timezone.utc).timestamp()}"

        # Create cost entry
        entry = CostEntry(
            timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            provider=provider,
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            tokens_total=tokens_input + tokens_output,
            cost_input_usd=cost_input,
            cost_output_usd=cost_output,
            cost_total_usd=cost_input + cost_output,
            user_id=user_id,
            agent_id=agent_id,
            task_type=task_type,
            metadata=metadata or {},
        )

        # Write to log (thread-safe)
        self._write_entry(entry)

        return entry

    def _calculate_costs(
        self, provider: str, model: str, tokens_input: int, tokens_output: int
    ) -> tuple[float, float]:
        """
        Calculate cost based on provider and model pricing.

        Returns:
            (cost_input_usd, cost_output_usd)
        """
        # Get pricing for provider and model
        provider_pricing = PRICING.get(LLMProvider(provider), {})
        model_pricing = provider_pricing.get(model)

        if not model_pricing:
            # Unknown model - log warning and use average pricing
            print(f"WARNING: Unknown model pricing for {provider}/{model}, using default rates")
            cost_input = (tokens_input / 1_000_000) * 1.00  # $1 per million tokens
            cost_output = (tokens_output / 1_000_000) * 5.00  # $5 per million tokens
            return cost_input, cost_output

        # Calculate costs (pricing is per million tokens)
        cost_input = (tokens_input / 1_000_000) * model_pricing["input"]
        cost_output = (tokens_output / 1_000_000) * model_pricing["output"]

        return cost_input, cost_output

    def _write_entry(self, entry: CostEntry) -> None:
        """Write cost entry to JSONL log (thread-safe)"""
        with _write_lock:
            with open(self.log_path, "a") as f:
                json.dump(asdict(entry), f, separators=(",", ":"))
                f.write("\n")

    def get_total_cost(
        self,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> float:
        """
        Calculate total cost with optional filters.

        Args:
            correlation_id: Filter by correlation ID
            user_id: Filter by user ID
            agent_id: Filter by agent ID
            since: Only include costs after this timestamp

        Returns:
            Total cost in USD
        """
        if not self.log_path.exists():
            return 0.0

        total = 0.0

        with open(self.log_path, "r") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())

                    # Apply filters
                    if correlation_id and entry.get("correlation_id") != correlation_id:
                        continue
                    if user_id and entry.get("user_id") != user_id:
                        continue
                    if agent_id and entry.get("agent_id") != agent_id:
                        continue
                    if since:
                        entry_time = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                        if entry_time < since:
                            continue

                    total += entry.get("cost_total_usd", 0.0)

                except (json.JSONDecodeError, KeyError):
                    continue

        return total

    def get_usage_summary(self, since: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get usage summary for billing dashboards.

        Returns:
            Summary with total costs, token usage, breakdown by model/agent
        """
        if not self.log_path.exists():
            return {
                "total_cost_usd": 0.0,
                "total_tokens": 0,
                "total_calls": 0,
                "by_model": {},
                "by_agent": {},
                "by_provider": {},
            }

        summary = {
            "total_cost_usd": 0.0,
            "total_tokens": 0,
            "total_calls": 0,
            "by_model": {},
            "by_agent": {},
            "by_provider": {},
        }

        with open(self.log_path, "r") as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())

                    # Apply time filter
                    if since:
                        entry_time = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                        # Ensure since is timezone-aware
                        if since.tzinfo is None:
                            since = since.replace(tzinfo=timezone.utc)
                        if entry_time < since:
                            continue

                    # Update totals
                    summary["total_cost_usd"] += entry.get("cost_total_usd", 0.0)
                    summary["total_tokens"] += entry.get("tokens_total", 0)
                    summary["total_calls"] += 1

                    # Update by_model
                    model = entry.get("model", "unknown")
                    if model not in summary["by_model"]:
                        summary["by_model"][model] = {"cost": 0.0, "tokens": 0, "calls": 0}
                    summary["by_model"][model]["cost"] += entry.get("cost_total_usd", 0.0)
                    summary["by_model"][model]["tokens"] += entry.get("tokens_total", 0)
                    summary["by_model"][model]["calls"] += 1

                    # Update by_agent
                    agent = entry.get("agent_id", "unknown")
                    if agent not in summary["by_agent"]:
                        summary["by_agent"][agent] = {"cost": 0.0, "tokens": 0, "calls": 0}
                    summary["by_agent"][agent]["cost"] += entry.get("cost_total_usd", 0.0)
                    summary["by_agent"][agent]["tokens"] += entry.get("tokens_total", 0)
                    summary["by_agent"][agent]["calls"] += 1

                    # Update by_provider
                    provider = entry.get("provider", "unknown")
                    if provider not in summary["by_provider"]:
                        summary["by_provider"][provider] = {"cost": 0.0, "tokens": 0, "calls": 0}
                    summary["by_provider"][provider]["cost"] += entry.get("cost_total_usd", 0.0)
                    summary["by_provider"][provider]["tokens"] += entry.get("tokens_total", 0)
                    summary["by_provider"][provider]["calls"] += 1

                except (json.JSONDecodeError, KeyError):
                    continue

        return summary


# Singleton instance for easy import
_cost_logger: Optional[CostLogger] = None


def get_cost_logger() -> CostLogger:
    """Get or create singleton cost logger instance"""
    global _cost_logger
    if _cost_logger is None:
        _cost_logger = CostLogger()
    return _cost_logger


# Convenience function for quick logging
def log_llm_cost(
    provider: str,
    model: str,
    tokens_input: int,
    tokens_output: int,
    correlation_id: str,
    **kwargs
) -> CostEntry:
    """
    Quick logging function.

    Usage:
        from aican.monetization.cost_logger import log_llm_cost

        log_llm_cost(
            provider="openai",
            model="gpt-4.5-preview",
            tokens_input=1000,
            tokens_output=500,
            correlation_id="task-123",
            agent_id="email_agent"
        )
    """
    logger = get_cost_logger()
    return logger.log_cost(
        provider=provider,
        model=model,
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        correlation_id=correlation_id,
        **kwargs
    )


# Example usage
if __name__ == "__main__":
    # Example: Log a cost
    logger = CostLogger()

    entry = logger.log_cost(
        provider="openai",
        model="gpt-4.5-preview",
        tokens_input=1000,
        tokens_output=500,
        correlation_id="test-task-123",
        agent_id="email_agent",
        task_type="email_analysis"
    )

    print(f"✅ Logged cost: ${entry.cost_total_usd:.4f}")
    print(f"   - Input: {entry.tokens_input} tokens (${entry.cost_input_usd:.4f})")
    print(f"   - Output: {entry.tokens_output} tokens (${entry.cost_output_usd:.4f})")
    print(f"   - Written to: {logger.log_path}")

    # Get total cost
    total = logger.get_total_cost()
    print(f"\n📊 Total cost: ${total:.4f}")

    # Get usage summary
    summary = logger.get_usage_summary()
    print(f"\n📈 Usage Summary:")
    print(f"   - Total calls: {summary['total_calls']}")
    print(f"   - Total tokens: {summary['total_tokens']:,}")
    print(f"   - Total cost: ${summary['total_cost_usd']:.4f}")
