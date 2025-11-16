"""
P1 Gmail Draft Agent: First Working Product Pilot

Minimal viable agent following 2025 MLOps best practices:
- Simple, single-purpose functionality (SRP)
- Integrated cost tracking (H61-lite)
- Real execution testing (anti-hallucination)
- Measurement-first approach

Architecture pattern: Google Cloud Agent Engine / Meta AI Infrastructure
- Stateless design
- Observable (structured logging)
- Cost-aware from day one
"""

import os
import time
from typing import Optional

from anthropic import Anthropic, APIError, APIConnectionError, RateLimitError
from track_costs import log_api_call, get_cost_summary


# Model selection following 3-tier strategy:
# - Brain: claude-3-opus (complex reasoning, not needed for drafts)
# - Standard: claude-3-sonnet (balanced, could use for complex emails)
# - Bulk: claude-3-haiku (fast, cheap, excellent for email drafts)
DEFAULT_MODEL = "claude-3-haiku-20240307"

# Anthropic pricing (as of 2025-01, verify at https://anthropic.com/pricing)
PRICING = {
    "claude-3-haiku-20240307": {
        "input": 0.25 / 1_000_000,  # $0.25 per MTok
        "output": 1.25 / 1_000_000,  # $1.25 per MTok
    },
    "claude-3-sonnet-20240229": {
        "input": 3.00 / 1_000_000,
        "output": 15.00 / 1_000_000,
    },
    "claude-3-5-sonnet-20241022": {
        "input": 3.00 / 1_000_000,
        "output": 15.00 / 1_000_000,
    },
}


def calculate_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    """Calculate actual cost based on pricing table."""
    if model not in PRICING:
        return 0.0

    pricing = PRICING[model]
    cost = (tokens_in * pricing["input"]) + (tokens_out * pricing["output"])
    return cost


def generate_email(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 500,
    temperature: float = 0.7,
) -> dict:
    """
    Generate an email draft using Claude with integrated cost tracking.

    Args:
        prompt: User's request describing the email to draft
        model: Claude model to use (default: Haiku for cost efficiency)
        max_tokens: Maximum tokens in response
        temperature: Creativity parameter (0.0-1.0)

    Returns:
        Dictionary with:
            - success: bool
            - draft: str (email content)
            - stats: dict (tokens, cost, latency)
            - error: str (if failed)
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return {
            "success": False,
            "error": "ANTHROPIC_API_KEY environment variable not set",
            "draft": None,
            "stats": None,
        }

    client = Anthropic(api_key=api_key)
    start_time = time.time()

    try:
        # Call Claude API
        resp = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        latency_ms = int((time.time() - start_time) * 1000)

        # Extract text from response
        draft_text = "".join(
            getattr(block, "text", "") for block in resp.content
        ).strip()

        # Get usage statistics
        usage = getattr(resp, "usage", None)
        if usage:
            tokens_in = getattr(usage, "input_tokens", 0) or 0
            tokens_out = getattr(usage, "output_tokens", 0) or 0
        else:
            tokens_in = tokens_out = 0

        # Calculate actual cost
        cost_usd = calculate_cost(model, tokens_in, tokens_out)

        # Log to H61-lite Cost Guardrail
        log_api_call(
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost_usd,
            task_id="gmail_draft_pilot",
            latency_ms=latency_ms,
            metadata={"temperature": temperature, "max_tokens": max_tokens},
        )

        stats = {
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "total_tokens": tokens_in + tokens_out,
            "cost_usd": round(cost_usd, 6),
            "latency_ms": latency_ms,
            "model": model,
        }

        return {
            "success": True,
            "draft": draft_text,
            "stats": stats,
            "error": None,
        }

    except RateLimitError as e:
        return {
            "success": False,
            "error": f"Rate limit exceeded: {e}",
            "draft": None,
            "stats": None,
        }
    except APIConnectionError as e:
        return {
            "success": False,
            "error": f"Connection error: {e}",
            "draft": None,
            "stats": None,
        }
    except APIError as e:
        return {
            "success": False,
            "error": f"API error: {e}",
            "draft": None,
            "stats": None,
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {e}",
            "draft": None,
            "stats": None,
        }


def main():
    """Demo: Generate sample email drafts with different use cases."""

    # Check for API key first
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ERROR: ANTHROPIC_API_KEY environment variable not set")
        print("\nTo use this agent:")
        print('  export ANTHROPIC_API_KEY="sk-ant-..."')
        print("  python3 gmail_agent.py")
        return

    print("=== P1 Gmail Draft Agent Pilot ===\n")

    # Test case 1: Sales follow-up
    test_cases = [
        {
            "name": "Sales Follow-up",
            "prompt": (
                "Draft a warm, concise follow-up email after a sales call about our AI workflow product. "
                "Mention that I'll send a proposed next step and ask if they prefer email or a short call."
            ),
        },
        {
            "name": "Customer Support",
            "prompt": (
                "Draft a professional apology email for a service outage that lasted 2 hours. "
                "Explain we've identified the issue (database connection pool exhaustion) and "
                "implemented monitoring to prevent recurrence."
            ),
        },
        {
            "name": "Partnership Inquiry",
            "prompt": (
                "Draft a brief introduction email to a potential integration partner. "
                "We build AI agents for enterprise workflows and noticed their API could complement our platform. "
                "Ask if they have a partnerships team we could connect with."
            ),
        },
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"[{i}/{len(test_cases)}] Generating: {test_case['name']}")
        result = generate_email(test_case["prompt"])

        if result["success"]:
            print(f"✅ SUCCESS")
            print(f"   Tokens: {result['stats']['tokens_in']} in / {result['stats']['tokens_out']} out")
            print(f"   Cost: ${result['stats']['cost_usd']:.6f}")
            print(f"   Latency: {result['stats']['latency_ms']}ms")
            print(f"\n--- Draft ---\n{result['draft']}\n")
        else:
            print(f"❌ FAILED: {result['error']}\n")

    # Display cost summary
    print("\n=== H61-lite Cost Summary (gmail_draft_pilot) ===")
    summary = get_cost_summary(task_id="gmail_draft_pilot")

    if summary.get("error"):
        print(f"No data: {summary['error']}")
    else:
        print(f"Total calls: {summary['total_calls']}")
        print(f"Total tokens: {summary['total_tokens']:,}")
        print(f"Total cost: ${summary['total_cost_usd']:.6f}")
        print(f"Avg tokens/call: {summary['avg_tokens_per_call']}")
        if summary.get("latency_stats"):
            print(f"Latency P95: {summary['latency_stats'].get('p95_ms')}ms")


if __name__ == "__main__":
    main()
