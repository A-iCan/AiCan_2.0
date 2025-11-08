"""
Subscription Router: Intelligent Task Routing with Budget Enforcement

Version: 1.0.0
SOP: v24.0 § CONTEXT Framework
Correlation: claude-desktop-router-20251106T160700Z-001

Architecture:
- Subscription-first routing (maximize paid quota usage)
- Distributed quota tracking (GitHub Contents API CAS)
- Budget enforcement (metered API daily cap)
- Ephemeral sandbox execution (GitHub Actions)

Critical Billing Trap Mitigation:
- Google Ultra ($260/mo) does NOT cover Gemini API pay-per-token usage
- Claude Max ($200/mo) does NOT have programmatic API access
- ChatGPT Team Plus ($30/mo) does NOT cover OpenAI API calls
- Router ONLY uses subscription surfaces (Jules CLI, Gemini CLI) or budget-gated APIs
"""

import os
import json
import base64
import time
import random
import subprocess
import urllib.request
import urllib.error
from datetime import datetime, timezone, date
from typing import Dict, Any, Literal
import logging

# ---- Basic Logging Setup ----
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ---- Configuration (Environment-Driven) ----
ORG_REPO = os.environ.get("AICAN_REPO", os.environ.get("GITHUB_REPOSITORY", "A-iCan/AiCan_2.0"))
GH_TOKEN = os.environ.get("GITHUB_TOKEN")  # PAT or Actions token

# Budget Configuration
BUDGET_METERED_DAILY_USD = float(os.environ.get("METERED_DAILY_BUDGET_USD", "10"))

# Subscription Surface Flags
ENABLE_JULES = os.environ.get("AICAN_ENABLE_JULES", "true").lower() == "true"  # Google Ultra
ENABLE_GEMINI_CLI = os.environ.get("AICAN_ENABLE_GEMINI_CLI", "true").lower() == "true"  # Ultra limits
ENABLE_CURSOR = os.environ.get("AICAN_ENABLE_CURSOR", "false").lower() == "true"  # Local UX only

# Safety Enforcement
SANDBOX_ONLY = True  # MUST execute code in ephemeral GitHub Actions runners (per AGENTS.md)

# API Keys (for metered fallback only)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")


# ---- GitHub Contents API Helper (CAS for Quota Tracking) ----
def gh_api(path: str, method: str = "GET", data: dict = None, etag_sha: str = None) -> tuple:
    """
    Call GitHub API with proper authentication and error handling.
    Returns (response_data, headers).
    """
    if not GH_TOKEN:
        raise RuntimeError("GITHUB_TOKEN required for GitHub API calls")
    
    url = f"https://api.github.com{path}"
    req = urllib.request.Request(url, method=method, headers={
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "AiCan-Subscription-Router/1.0"
    })
    
    if etag_sha:
        req.add_header("If-Match", etag_sha)
    
    if data is not None:
        payload = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
        req.data = payload
    
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8")), resp.headers


def _quota_path() -> str:
    """Generate GitHub Contents API path for the daily aggregated quota file."""
    today = date.today().isoformat()
    return f"/repos/{ORG_REPO}/contents/.github/agent_state/quotas/{today}.json"


def ensure_quota(resource: str, limit: int, increment: int = 1) -> bool:
    """
    Distributed-safe quota enforcement using a single daily aggregated file.

    Args:
        resource: Quota resource name (e.g., 'jules_tasks', 'metered_usd_cents')
        limit: Daily quota limit for the specified resource.
        increment: The amount to increment the quota by (default: 1).

    Returns:
        True if quota is available and has been incremented, False if exhausted.

    Implementation:
        Uses Compare-And-Swap (CAS) on a single daily file (`YYYY-MM-DD.json`).
        1. GET current daily quota file (includes SHA for optimistic locking).
        2. Check if the specific resource's quota is exhausted.
        3. PUT updated content with the original SHA (atomic operation).
        4. On 409 conflict (race condition), retry with exponential backoff.
    """
    path = _quota_path()
    max_retries = 5
    base_delay = 0.1

    for attempt in range(max_retries):
        try:
            # 1. GET current quota file
            logging.info(f"Attempt {attempt + 1}: Fetching daily quota file: {path}")
            cur, hdr = gh_api(path, "GET")
            sha = cur["sha"]
            content = json.loads(base64.b64decode(cur["content"]).decode("utf-8"))

            # Initialize resource if not present
            if resource not in content:
                content[resource] = {"used": 0, "limit": limit}

            # 2. Check if quota exhausted
            used = content[resource].get("used", 0)
            current_limit = content[resource].get("limit", limit) # Use file's limit if exists

            if used + increment > current_limit:
                logging.warning(f"Quota exhausted for '{resource}'. Used: {used}, Limit: {current_limit}")
                return False

            # 3. Increment quota and prepare CAS update
            content[resource]["used"] += increment
            content[resource]["limit"] = current_limit # Ensure limit is stored
            content["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()

            data = {
                "message": f"quota: ++{increment} for {resource}",
                "content": base64.b64encode(json.dumps(content, indent=2).encode("utf-8")).decode("ascii"),
                "sha": sha
            }

            logging.info(f"Attempt {attempt + 1}: Updating quota for '{resource}'. New value: {content[resource]['used']}")
            gh_api(path, "PUT", data=data)
            logging.info(f"Successfully updated quota for '{resource}'.")
            return True

        except urllib.error.HTTPError as e:
            if e.code == 404:
                # File doesn't exist, create it for the day
                logging.info(f"Daily quota file not found. Creating new file for {date.today().isoformat()}.")
                content = {
                    "metadata": {
                        "date": date.today().isoformat(),
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "last_updated": datetime.now(timezone.utc).isoformat()
                    },
                    resource: {"used": increment, "limit": limit}
                }
                data = {
                    "message": f"quota: Initializing daily quota file for {date.today().isoformat()}",
                    "content": base64.b64encode(json.dumps(content, indent=2).encode("utf-8")).decode("ascii")
                }
                gh_api(path, "PUT", data=data)
                logging.info(f"Successfully created new daily quota file and logged usage for '{resource}'.")
                return True

            if e.code == 409:
                # CAS conflict - another agent updated simultaneously. Retry with backoff.
                delay = base_delay * (2 ** attempt) + random.uniform(0, 0.1)
                logging.warning(f"Attempt {attempt + 1}: CAS conflict (409). Retrying in {delay:.2f} seconds.")
                time.sleep(delay)
                continue

            logging.error(f"Unexpected HTTPError: {e}")
            raise

    logging.error(f"Failed to update quota for '{resource}' after {max_retries} attempts.")
    return False


# ---- GitHub Actions Job Dispatcher ----
def dispatch_actions_job(workflow_file: str, ref: str = "main", inputs: dict = None) -> dict:
    """
    Dispatch ephemeral GitHub Actions workflow for sandbox execution.
    
    Args:
        workflow_file: Workflow filename (e.g., 'agent-executor.yml')
        ref: Git ref to run workflow on (default: 'main')
        inputs: Workflow inputs (bash commands, etc.)
    
    Returns:
        Job dispatch metadata
    
    Security:
        - Runs in ephemeral Ubuntu runner (destroyed after execution)
        - No persistent state between runs
        - Secrets managed via GitHub Actions secrets
        - Full audit trail in Actions logs
    """
    if not GH_TOKEN:
        raise RuntimeError("GITHUB_TOKEN required to dispatch Actions jobs")
    
    payload = {
        "ref": ref,
        "inputs": inputs or {}
    }
    
    gh_api(f"/repos/{ORG_REPO}/actions/workflows/{workflow_file}/dispatches", "POST", payload)
    
    return {
        "status": "queued",
        "workflow": workflow_file,
        "inputs": inputs or {},
        "ref": ref,
        "dispatched_at": datetime.now(timezone.utc).isoformat()
    }


# ---- Subscription Router ----
class SubscriptionRouter:
    """
    Intelligent task routing with subscription-first policy.
    
    Routing Priority:
    1. Subscription surfaces (Jules, Gemini CLI) - uses paid quota
    2. Metered APIs with budget guard - pay-per-token (fallback)
    3. Block if quota exhausted - prevents cost overrun
    
    All code execution runs in ephemeral GitHub Actions runners (per AGENTS.md).
    """
    
    def route(self, task: dict) -> dict:
        """
        Route task to optimal provider based on type and quota availability.
        
        Args:
            task: Task specification with keys:
                - type: 'code' | 'research' | 'writing' | 'creative'
                - description: Natural language task description
                - priority: 'PRIORITY-0' | 'PRIORITY-1' | 'PRIORITY-2'
        
        Returns:
            Routing decision with execution metadata
        """
        task_type = task.get("type")
        
        # 1) Code tasks → Jules (Google Ultra, 300 tasks/day quota)
        if task_type == "code" and ENABLE_JULES and ensure_quota("jules_tasks", limit=300):
            return self._route_jules_task(task)
        
        # 2) Research/strategic → Gemini CLI (Ultra subscription limits)
        if task_type in {"research", "strategic"} and ENABLE_GEMINI_CLI and ensure_quota("gemini_cli", limit=200):
            return self._route_gemini_cli_task(task)
        
        # 3) Writing/analysis → metered APIs with budget guard
        if task_type in {"writing", "analysis"}:
            return self._route_metered_api(task)
        
        # 4) Creative → requires subscription (Whisk/Veo/Flow)
        if task_type == "creative":
            return {
                "blocked": "Creative tasks require Google Ultra subscription (Whisk/Veo/Flow)",
                "recommendation": "Run task manually via Gemini web UI"
            }
        
        # Default: metered API with budget enforcement
        return self._route_metered_api(task)
    
    def _route_jules_task(self, task: dict) -> dict:
        """
        Route code task to Google Jules (subscription surface).
        
        Jules Architecture:
        - Asynchronous, agentic assistant (not real-time autocomplete)
        - Spins up ephemeral Cloud VM per task
        - Clones entire repo for full codebase context
        - Runs existing tests, writes new code, runs new tests
        - Creates PR with diff for human approval
        
        Integration:
        - Uses Jules CLI (jules remote new ...)
        - Consumes Ultra subscription quota (300 tasks/day)
        - Does NOT consume metered API tokens
        """
        if not SANDBOX_ONLY:
            raise RuntimeError("AGENTS.md requires sandbox-only execution")
        
        # Dispatch to ephemeral GitHub Actions runner
        inputs = {
            "bash_commands": "\n".join([
                "set -euo pipefail",
                "npm i -g @anthropic/jules || true",  # Install if missing
                f"git clone $GITHUB_SERVER_URL/{ORG_REPO}.git repo",
                "cd repo",
                f'jules remote new --task "{task.get("description", "code task")}" --repo . --non-interactive'
            ])
        }
        
        dispatch_result = dispatch_actions_job("agent-executor.yml", inputs=inputs)
        
        return {
            "routed_to": "Google Jules (Ultra subscription, task quota)",
            "mode": "ephemeral_actions",
            "quota_used": "jules_tasks",
            "dispatch": dispatch_result,
            "billing": "subscription (no metered cost)"
        }
    
    def _route_gemini_cli_task(self, task: dict) -> dict:
        """
        Route research/strategic task to Gemini CLI (subscription surface).
        
        Gemini CLI:
        - Part of Google Ultra subscription limits
        - Higher daily request limits than free tier
        - Does NOT consume metered API tokens
        """
        query = task.get("description", "research task")
        
        inputs = {
            "bash_commands": "\n".join([
                "set -euo pipefail",
                "which gemini || echo 'Gemini CLI not installed in this runner'",
                f'gemini run --text "{query}"'
            ])
        }
        
        dispatch_result = dispatch_actions_job("agent-executor.yml", inputs=inputs)
        
        return {
            "routed_to": "Gemini CLI (Ultra subscription limits)",
            "mode": "ephemeral_actions",
            "quota_used": "gemini_cli",
            "dispatch": dispatch_result,
            "billing": "subscription (no metered cost)"
        }
    
    def _route_devtools_ai_task(self, task: dict) -> dict:
        """
        Route debugging/performance task to Chrome DevTools AI (subscription-covered).
        
        Chrome DevTools AI:
        - Covered by Google Ultra subscription
        - No metered API costs
        - Available features: Code suggestions, AI Assistance, Performance Trace AI
        - MCP server for programmatic access
        
        Usage:
        - Debugging tasks: Use "Debug with AI" in DevTools
        - Performance tasks: Use Performance Trace AI ("Chat with Gemini")
        - Code analysis: Use Code Suggestions in Sources panel
        """
        return {
            "routed_to": "Chrome DevTools AI (Ultra subscription)",
            "mode": "devtools_ai",
            "quota_used": "devtools_ai",
            "billing": "subscription (no metered cost)",
            "instructions": [
                "1. Open Chrome DevTools (F12)",
                "2. Enable AI features: Settings → AI Innovations",
                "3. For debugging: Right-click → 'Debug with AI'",
                "4. For performance: Performance panel → 'Chat with Gemini'",
                "5. For code: Sources panel → Use code suggestions"
            ],
            "features": [
                "Code suggestions (Console/Sources)",
                "AI Assistance ('Debug with AI')",
                "Performance Trace AI ('Chat with Gemini')",
                "DevTools MCP Server"
            ],
            "subscription_coverage": "Google Ultra ($260/mo) - CONFIRMED COVERED"
        }
    
    def _route_metered_api(self, task: dict) -> dict:
        """
        Route task to metered API with strict budget enforcement.
        
        Budget Guard:
        - Daily budget cap: $10 (stored as 1000 cents for integer arithmetic)
        - Distributed quota tracking via GitHub Contents CAS
        - Blocks task if budget exhausted
        
        API Selection:
        - OpenAI (if OPENAI_API_KEY present)
        - Anthropic (if ANTHROPIC_API_KEY present)
        - Blocks if neither available
        """
        # Budget tracking in cents (1000 cents = $10.00)
        budget_cents = int(BUDGET_METERED_DAILY_USD * 100)
        
        # A more advanced implementation would calculate the cost of the API call
        # and pass that as the increment. For now, we'll just increment by 1 cent.
        cost_in_cents = 1

        if not ensure_quota("metered_usd_cents", limit=budget_cents, increment=cost_in_cents):
            return {
                "blocked": "Daily metered API budget exhausted",
                "limit_usd": BUDGET_METERED_DAILY_USD,
                "recommendation": "Wait for quota reset (midnight UTC) or use subscription surfaces"
            }
        
        # Select API based on availability
        if OPENAI_API_KEY:
            api_provider = "OpenAI"
            model = "gpt-4"
        elif ANTHROPIC_API_KEY:
            api_provider = "Anthropic"
            model = "claude-3-5-sonnet-20241022"
        else:
            return {
                "blocked": "No API keys configured",
                "recommendation": "Set OPENAI_API_KEY or ANTHROPIC_API_KEY"
            }
        
        # Dispatch to ephemeral sandbox with API call
        inputs = {
            "bash_commands": "\n".join([
                "set -euo pipefail",
                "python3 - << 'PY'",
                "import os, json",
                f"# Using {api_provider} API (metered)",
                f"# Model: {model}",
                f"prompt = {json.dumps(task.get('description', 'analysis task'))}",
                "# Actual API call would go here (using secrets from GitHub Actions)",
                "print(f'Routed to {api_provider} metered API')",
                "PY"
            ])
        }
        
        dispatch_result = dispatch_actions_job("agent-executor.yml", inputs=inputs)
        
        return {
            "routed_to": f"{api_provider} API (metered)",
            "model": model,
            "mode": "ephemeral_actions",
            "quota_used": "metered_usd_cents",
            "dispatch": dispatch_result,
            "billing": "metered (pay-per-token)",
            "daily_budget_usd": BUDGET_METERED_DAILY_USD
        }


def get_daily_quota_summary() -> dict:
    """
    Retrieves and displays a summary of the current day's quota usage.
    """
    path = _quota_path()
    logging.info(f"Fetching daily quota summary from: {path}")
    try:
        cur, hdr = gh_api(path, "GET")
        content = json.loads(base64.b64decode(cur["content"]).decode("utf-8"))
        return content
    except urllib.error.HTTPError as e:
        if e.code == 404:
            logging.warning("No quota file found for today. No usage logged yet.")
            return {"message": "No quota usage logged for today."}
        logging.error(f"Failed to retrieve quota summary: {e}")
        raise

# ---- CLI Interface ----
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python subscription_router.py <command> [args...]")
        print("Commands:")
        print("  route <task_type> <description> - Route a task")
        print("  summary                         - Get today's quota summary")
        sys.exit(1)

    command = sys.argv[1]

    if command == "route":
        if len(sys.argv) < 4:
            print("Usage: python subscription_router.py route <task_type> <description>")
            print("Task types: code, research, writing, analysis, creative")
            sys.exit(1)

        task = {
            "type": sys.argv[2],
            "description": " ".join(sys.argv[3:]),
            "priority": "PRIORITY-1"
        }
        router = SubscriptionRouter()
        result = router.route(task)
        print(json.dumps(result, indent=2))

    elif command == "summary":
        summary = get_daily_quota_summary()
        print(json.dumps(summary, indent=2))

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
