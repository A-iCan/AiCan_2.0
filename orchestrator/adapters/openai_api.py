import os
from typing import Optional
from openai import OpenAI

from orchestrator.services.budget import Budget

# Lazy client initialization to avoid import-time errors
_client = None


def _get_client():
    """Get or create OpenAI client."""
    global _client
    if _client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set in environment")
        _client = OpenAI(api_key=api_key)
    return _client


def ask(prompt: str, budget: Optional[Budget] = None, model: Optional[str] = None) -> str:
    """
    Ask OpenAI a question.
    
    Args:
        prompt: The question or prompt
        budget: Optional budget tracker (legacy)
        model: Model to use (defaults to OPENAI_API_MODEL env var or gpt-4o)
    
    Returns:
        Response text
    """
    if budget:
        budget.ensure_not_exceeded()
    
    client = _get_client()
    model = model or os.environ.get("OPENAI_API_MODEL", "gpt-4o-mini")
    
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    
    # Update budget with a conservative estimate if usage not returned
    if budget:
        budget.account_for_tokens(estimated_input=1024, estimated_output=1024, usd_per_million=1.0)
    
    return r.choices[0].message.content

