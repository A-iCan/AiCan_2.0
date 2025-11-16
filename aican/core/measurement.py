"""
AiCan Measurement Infrastructure
Based on industry best practices from AWS Bedrock, Google Gemini, Anthropic Claude
H₀M Framework: Hypothesis-Outcome-Measurement with statistical rigor
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """Token usage metrics per request"""
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    latency_ms: float
    timestamp: str
    task_type: str
    success: bool


@dataclass
class ModelMetrics:
    """Aggregated metrics per model"""
    model: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    avg_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float


class MeasurementCollector:
    """
    Production-grade measurement collector
    Based on AWS Bedrock AgentCore observability patterns
    """

    def __init__(self, storage_path: str = "/home/user/AiCan_2.0/data/metrics"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.current_usage: List[TokenUsage] = []

        # Real pricing from API providers (as of 2025-11)
        self.pricing = {
            # Anthropic Claude
            "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
            "claude-3-5-haiku-20241022": {"input": 0.25, "output": 1.25},
            "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},

            # OpenAI
            "gpt-4o": {"input": 2.5, "output": 10.0},
            "gpt-4o-mini": {"input": 0.15, "output": 0.60},
            "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},

            # Google Gemini
            "gemini-1.5-pro": {"input": 1.25, "output": 5.0},
            "gemini-1.5-flash": {"input": 0.10, "output": 0.40},
            "gemini-2.0-flash-exp": {"input": 0.0, "output": 0.0},  # Free tier
        }

    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        task_type: str = "general",
        success: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> TokenUsage:
        """
        Record a single API call usage

        Args:
            model: Model identifier (e.g., "claude-3-5-sonnet-20241022")
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            latency_ms: Request latency in milliseconds
            task_type: Task classification (h0m_validation, code_review, etc.)
            success: Whether the request succeeded
            metadata: Optional additional metadata

        Returns:
            TokenUsage record
        """
        total_tokens = input_tokens + output_tokens

        # Calculate cost based on real pricing
        pricing = self.pricing.get(model, {"input": 0.0, "output": 0.0})
        cost_usd = (
            (input_tokens / 1_000_000) * pricing["input"] +
            (output_tokens / 1_000_000) * pricing["output"]
        )

        usage = TokenUsage(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            timestamp=datetime.now(timezone.utc).isoformat(),
            task_type=task_type,
            success=success
        )

        self.current_usage.append(usage)

        # Write to persistent storage
        self._persist_usage(usage, metadata)

        return usage

    def _persist_usage(self, usage: TokenUsage, metadata: Optional[Dict] = None):
        """Persist usage data to JSON file"""
        date_str = datetime.now().strftime("%Y-%m-%d")
        usage_file = self.storage_path / f"usage_{date_str}.jsonl"

        record = asdict(usage)
        if metadata:
            record["metadata"] = metadata

        with open(usage_file, "a") as f:
            f.write(json.dumps(record) + "\n")

    def get_daily_metrics(self, date: Optional[str] = None) -> Dict[str, ModelMetrics]:
        """
        Get aggregated metrics for a specific day

        Args:
            date: Date string in YYYY-MM-DD format (defaults to today)

        Returns:
            Dictionary mapping model names to aggregated metrics
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        usage_file = self.storage_path / f"usage_{date}.jsonl"
        if not usage_file.exists():
            return {}

        # Aggregate by model
        model_data = defaultdict(lambda: {
            "requests": [],
            "successful": 0,
            "failed": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "cost": 0.0,
            "latencies": []
        })

        with open(usage_file) as f:
            for line in f:
                record = json.loads(line)
                model = record["model"]

                model_data[model]["requests"].append(record)
                if record["success"]:
                    model_data[model]["successful"] += 1
                else:
                    model_data[model]["failed"] += 1

                model_data[model]["input_tokens"] += record["input_tokens"]
                model_data[model]["output_tokens"] += record["output_tokens"]
                model_data[model]["cost"] += record["cost_usd"]
                model_data[model]["latencies"].append(record["latency_ms"])

        # Calculate metrics
        metrics = {}
        for model, data in model_data.items():
            latencies = sorted(data["latencies"])
            n = len(latencies)

            metrics[model] = ModelMetrics(
                model=model,
                total_requests=len(data["requests"]),
                successful_requests=data["successful"],
                failed_requests=data["failed"],
                total_input_tokens=data["input_tokens"],
                total_output_tokens=data["output_tokens"],
                total_cost_usd=data["cost"],
                avg_latency_ms=sum(latencies) / n if n > 0 else 0.0,
                p95_latency_ms=latencies[int(n * 0.95)] if n > 0 else 0.0,
                p99_latency_ms=latencies[int(n * 0.99)] if n > 0 else 0.0
            )

        return metrics

    def get_cost_summary(self, days: int = 30) -> Dict[str, float]:
        """
        Get cost summary for the last N days

        Args:
            days: Number of days to aggregate (default 30)

        Returns:
            Dictionary with cost breakdown by model and totals
        """
        from datetime import timedelta

        model_costs = defaultdict(float)
        total_cost = 0.0

        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            metrics = self.get_daily_metrics(date)

            for model, metric in metrics.items():
                model_costs[model] += metric.total_cost_usd
                total_cost += metric.total_cost_usd

        return {
            "total_cost_usd": total_cost,
            "period_days": days,
            "cost_per_day": total_cost / days if days > 0 else 0.0,
            "by_model": dict(model_costs)
        }

    def get_usage_distribution(self, days: int = 7) -> Dict[str, Any]:
        """
        Get usage distribution by task type and model

        Args:
            days: Number of days to analyze (default 7)

        Returns:
            Dictionary with usage distribution statistics
        """
        from datetime import timedelta

        task_distribution = defaultdict(int)
        model_distribution = defaultdict(int)
        total_tokens = 0

        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            usage_file = self.storage_path / f"usage_{date}.jsonl"

            if not usage_file.exists():
                continue

            with open(usage_file) as f:
                for line in f:
                    record = json.loads(line)
                    task_distribution[record["task_type"]] += record["total_tokens"]
                    model_distribution[record["model"]] += record["total_tokens"]
                    total_tokens += record["total_tokens"]

        # Calculate percentages
        task_pct = {
            task: (tokens / total_tokens * 100 if total_tokens > 0 else 0.0)
            for task, tokens in task_distribution.items()
        }
        model_pct = {
            model: (tokens / total_tokens * 100 if total_tokens > 0 else 0.0)
            for model, tokens in model_distribution.items()
        }

        return {
            "total_tokens": total_tokens,
            "period_days": days,
            "by_task_type": dict(task_pct),
            "by_model": dict(model_pct)
        }


# Global singleton instance
_collector = None


def get_collector() -> MeasurementCollector:
    """Get the global measurement collector instance"""
    global _collector
    if _collector is None:
        _collector = MeasurementCollector()
    return _collector
