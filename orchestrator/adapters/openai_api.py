import os
from openai import OpenAI

from orchestrator.services.budget import Budget

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


def ask(prompt: str, budget: Budget) -> str:
    budget.ensure_not_exceeded()
    r = client.chat.completions.create(
        model=os.environ.get("OPENAI_API_MODEL", "gpt-4o"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    # Update budget with a conservative estimate if usage not returned
    budget.account_for_tokens(estimated_input=1024, estimated_output=1024, usd_per_million=1.0)
    return r.choices[0].message.content

