"""Simple cost tracking for LLM API calls.

Logs each API call to costs.jsonl with:
- Timestamp
- Model name
- Input/output tokens
- Estimated cost in USD (optional)

Usage:
    from track_costs import log_api_call

    log_api_call(
        model="claude-3-haiku-20240307",
        tokens_in=100,
        tokens_out=200,
        cost_usd=0.0015
    )
"""

import json
from datetime import datetime
from pathlib import Path

LOG_PATH = Path(__file__).parent / "costs.jsonl"


def log_api_call(model: str, tokens_in: int, tokens_out: int, cost_usd: float | None = None):
    """Log an API call to the cost tracking file.

    Args:
        model: Model identifier (e.g., "claude-3-haiku-20240307")
        tokens_in: Number of input tokens
        tokens_out: Number of output tokens
        cost_usd: Optional estimated cost in USD
    """
    record = {
        "ts": datetime.now().isoformat(),
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": cost_usd,
    }

    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def get_total_cost() -> dict:
    """Get summary of total costs.

    Returns:
        Dictionary with total tokens and estimated cost
    """
    if not LOG_PATH.exists():
        return {"total_tokens_in": 0, "total_tokens_out": 0, "total_cost_usd": 0.0}

    total_in = 0
    total_out = 0
    total_cost = 0.0

    with LOG_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            total_in += record.get("tokens_in", 0)
            total_out += record.get("tokens_out", 0)
            if record.get("cost_usd") is not None:
                total_cost += record["cost_usd"]

    return {
        "total_tokens_in": total_in,
        "total_tokens_out": total_out,
        "total_cost_usd": round(total_cost, 4)
    }


if __name__ == "__main__":
    # Example usage
    log_api_call("claude-3-haiku-20240307", 100, 200, 0.0015)
    print("Logged example API call")
    print("Summary:", get_total_cost())
