"""Gmail Draft Agent - Simple email draft generator using Claude Haiku.

This is a Phase 1 proof-of-concept agent that:
- Uses Claude Haiku for cost-effective email generation
- Tracks all API usage and costs
- Can be manually operated without complex orchestration

Usage:
    export ANTHROPIC_API_KEY="sk-ant-..."
    python3 gmail_agent.py

    # Or use programmatically:
    from gmail_agent import generate_email
    draft = generate_email("Draft a follow-up email about...")
"""

import os
import sys
from anthropic import Anthropic
from track_costs import log_api_call

# Using Haiku for cost efficiency (~$0.25 per million input tokens, $1.25 per million output tokens)
MODEL = "claude-3-haiku-20240307"

# Approximate pricing (as of 2024)
COST_PER_1K_INPUT = 0.00025
COST_PER_1K_OUTPUT = 0.00125


def generate_email(prompt: str, max_tokens: int = 500) -> str:
    """Generate an email draft using Claude Haiku.

    Args:
        prompt: Description of the email to draft
        max_tokens: Maximum tokens in response (default 500, ~375 words)

    Returns:
        Generated email text

    Raises:
        RuntimeError: If ANTHROPIC_API_KEY is not set
        Exception: On API errors
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set.\n"
            "Set it with: export ANTHROPIC_API_KEY='sk-ant-...'"
        )

    client = Anthropic(api_key=api_key)

    try:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        # Extract text from content blocks
        parts = []
        for block in resp.content:
            # Newer SDK versions use typed objects with .text
            text = getattr(block, "text", None)
            if text:
                parts.append(text)
            elif isinstance(block, dict) and "text" in block:
                parts.append(block["text"])

        email_text = "\n".join(parts).strip()

        # Track usage
        usage = getattr(resp, "usage", None)
        if usage:
            tokens_in = getattr(usage, "input_tokens", 0) or 0
            tokens_out = getattr(usage, "output_tokens", 0) or 0

            # Calculate approximate cost
            cost_usd = (tokens_in / 1000 * COST_PER_1K_INPUT) + \
                       (tokens_out / 1000 * COST_PER_1K_OUTPUT)

            log_api_call(MODEL, tokens_in, tokens_out, cost_usd)

            print(f"\n[Usage] Input: {tokens_in} tokens, Output: {tokens_out} tokens, Cost: ${cost_usd:.4f}", file=sys.stderr)
        else:
            log_api_call(MODEL, 0, 0, None)

        return email_text

    except Exception as e:
        print(f"[ERROR] API call failed: {e}", file=sys.stderr)
        raise


def main():
    """Run example email generation."""
    example_prompts = [
        {
            "name": "Follow-up after sales call",
            "prompt": (
                "Draft a warm, concise follow-up email after a sales call about our AI workflow product. "
                "Mention that you'll send a proposed next step and ask if they prefer email or a short call. "
                "Keep it under 100 words and professional but friendly."
            )
        },
        {
            "name": "Meeting request",
            "prompt": (
                "Draft an email requesting a 30-minute meeting to discuss integration options for our AI agent platform. "
                "Suggest 2-3 time slots next week and emphasize that we'll keep it brief and focused on their specific needs."
            )
        }
    ]

    print("Gmail Draft Agent - Example Usage")
    print("=" * 50)

    for i, example in enumerate(example_prompts, 1):
        print(f"\n[Example {i}] {example['name']}")
        print("-" * 50)
        try:
            draft = generate_email(example["prompt"])
            print(draft)
        except RuntimeError as e:
            print(f"\n[ERROR] {e}")
            return
        except Exception as e:
            print(f"\n[ERROR] Failed to generate draft: {e}")
            return

    print("\n" + "=" * 50)
    print("✓ Examples completed")
    print("\nTo use with your own prompts:")
    print('  from gmail_agent import generate_email')
    print('  draft = generate_email("Your prompt here")')


if __name__ == "__main__":
    main()
