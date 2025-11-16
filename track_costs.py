"""
H61-lite Cost Guardrail: Measurement-First MLOps Foundation

Following Google Cloud & Meta best practices for AI cost tracking:
- Structured logging (OpenTelemetry pattern)
- Centralized collection (Cloud Logging pattern)
- Simple, automation-first approach (MLflow pattern)

References:
- Google Cloud AI/ML Cost Optimization
- Meta AI Infrastructure Evolution 2025
- MLOps Best Practices (Databricks, MLflow)
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

# Centralized log storage (following Cloud Logging pattern)
LOG_PATH = Path("costs.jsonl")


def log_api_call(
    model: str,
    tokens_in: int,
    tokens_out: int,
    cost_usd: Optional[float] = None,
    task_id: Optional[str] = None,
    latency_ms: Optional[int] = None,
    metadata: Optional[dict] = None,
) -> None:
    """
    Logs raw API call data for MLOps H61-lite Cost Guardrail.

    This is the foundation for measurement-first MLOps:
    - Collect real data BEFORE building complex routing
    - Enable statistical analysis (n ≥ 30 samples)
    - Support KIO decisions based on actual usage

    Args:
        model: LLM model identifier (e.g., "claude-3-haiku-20240307")
        tokens_in: Input tokens consumed
        tokens_out: Output tokens generated
        cost_usd: Actual cost in USD (optional, can be computed later)
        task_id: Task/workflow identifier for grouping
        latency_ms: Response latency in milliseconds
        metadata: Additional context (user_id, session_id, etc.)
    """
    record = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": cost_usd,
        "task_id": task_id,
        "latency_ms": latency_ms,
        "metadata": metadata or {},
    }

    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def get_cost_summary(task_id: Optional[str] = None) -> dict:
    """
    Generate cost summary from logged data.

    Returns statistical summary following H0M framework:
    - Total costs
    - Token distribution by model
    - Latency percentiles (P50, P95, P99)
    - Cost per task

    Args:
        task_id: Optional filter by task_id

    Returns:
        Dictionary with cost summary statistics
    """
    if not LOG_PATH.exists():
        return {
            "total_calls": 0,
            "total_cost_usd": 0.0,
            "total_tokens": 0,
            "error": "No cost data logged yet",
        }

    records = []
    with LOG_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                record = json.loads(line.strip())
                if task_id is None or record.get("task_id") == task_id:
                    records.append(record)
            except json.JSONDecodeError:
                continue

    if not records:
        return {
            "total_calls": 0,
            "total_cost_usd": 0.0,
            "total_tokens": 0,
            "error": f"No data for task_id={task_id}",
        }

    total_calls = len(records)
    total_tokens_in = sum(r.get("tokens_in", 0) for r in records)
    total_tokens_out = sum(r.get("tokens_out", 0) for r in records)
    total_cost = sum(r.get("cost_usd", 0.0) or 0.0 for r in records)

    # Latency statistics (if available)
    latencies = [r.get("latency_ms") for r in records if r.get("latency_ms")]
    latencies.sort()

    latency_stats = {}
    if latencies:
        n = len(latencies)
        latency_stats = {
            "p50_ms": latencies[int(n * 0.50)] if n > 0 else None,
            "p95_ms": latencies[int(n * 0.95)] if n > 0 else None,
            "p99_ms": latencies[int(n * 0.99)] if n > 0 else None,
        }

    # Model distribution
    model_counts = {}
    for r in records:
        model = r.get("model", "unknown")
        model_counts[model] = model_counts.get(model, 0) + 1

    return {
        "total_calls": total_calls,
        "total_tokens_in": total_tokens_in,
        "total_tokens_out": total_tokens_out,
        "total_tokens": total_tokens_in + total_tokens_out,
        "total_cost_usd": round(total_cost, 4),
        "avg_tokens_per_call": round((total_tokens_in + total_tokens_out) / total_calls, 2),
        "model_distribution": model_counts,
        "latency_stats": latency_stats,
    }


if __name__ == "__main__":
    # Demo: Log a sample API call
    log_api_call(
        model="claude-3-haiku-20240307",
        tokens_in=100,
        tokens_out=200,
        cost_usd=0.0001,
        task_id="test",
        latency_ms=1500,
        metadata={"test": True},
    )

    # Display summary
    summary = get_cost_summary()
    print("=== H61-lite Cost Summary ===")
    print(json.dumps(summary, indent=2))
