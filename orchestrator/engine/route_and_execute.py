import os
from pathlib import Path

from orchestrator.adapters import google_jules_cli, google_gemini_cli, anthropic_tooling, openai_api
from orchestrator.services.budget import Budget
from orchestrator.services.bus import append_task

SUBSCRIPTION_CONFIG = Path("orchestrator/config/subscription_policy.yaml")


def coding_task(repo_url: str, title: str, description: str) -> dict:
    # Subscription‑first
    if google_jules_cli.available() and os.environ.get("ULTRA_ACTIVE") == "true":
        return google_jules_cli.plan_and_execute(repo_url, title, description)
    if google_gemini_cli.available() and os.environ.get("ULTRA_ACTIVE") == "true":
        ans = google_gemini_cli.ask(f"Plan code changes: {title}\n{description}")
        return {"ok": True, "stdout": ans, "report_path": ""}
    if anthropic_tooling.available():
        ans = anthropic_tooling.ask(f"Plan code changes: {title}\n{description}")
        return {"ok": True, "stdout": ans, "report_path": ""}
    # Fallback to pay‑per‑token with budget
    budget = Budget(float(os.environ.get("DAILY_API_BUDGET_USD", "10.0")))
    out = openai_api.ask(f"Plan code changes: {title}\n{description}", budget)
    return {"ok": True, "stdout": out, "report_path": ""}

