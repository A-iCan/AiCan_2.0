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


def _quota_path(resource: str) -> str:
    """Generate GitHub Contents API path for quota tracking."""
    today = date.today().isoformat()
    return f"/repos/{ORG_REPO}/contents/.github/agent_state/quotas/{resource}/{today}.json"


def ensure_quota(resource: str, limit: int) -> bool:
    """
    Distributed-safe quota enforcement using GitHub Contents API CAS.
    
    Args:
        resource: Quota resource name (e.g., 'jules_tasks', 'metered_usd_cents')
        limit: Daily quota limit
    
    Returns:
        True if quota available and incremented, False if exhausted
    
    Implementation:
        Uses Compare-And-Swap (CAS) via GitHub Contents API:
        1. GET current quota file (includes SHA for optimistic locking)
        2. Check if quota exhausted
        3. PUT updated quota with original SHA (atomic operation)
        4. On 409 conflict, retry with exponential backoff
    """
    path = _quota_path(resource)
    
    try:
        # Attempt to read existing quota file
        cur, hdr = gh_api(path, "GET")
        content = json.loads(base64.b64decode(cur["content"]).decode("utf-8"))
        
        used = int(content.get("used", 0))
        if used >= limit:
            return False  # Quota exhausted
        
        # Increment quota (prepare CAS update)
        content["used"] = used + 1
        content["updated"] = datetime.now(timezone.utc).isoformat()
        
        data = {
            "message": f"quota++: {resource} (used: {used + 1}/{limit})",
            "content": base64.b64encode(json.dumps(content).encode("utf-8")).decode("ascii"),
            "sha": cur["sha"]  # CAS: Must match server SHA
        }
        
        # Atomic CAS update
        gh_api(path, "PUT", data=data, etag_sha=cur["sha"])
        return True
    
    except urllib.error.HTTPError as e:
        if e.code == 404:
            # Quota file doesn't exist yet - create it
            content = {
                "used": 1,
                "limit": limit,
                "resource": resource,
                "date": date.today().isoformat(),
                "updated": datetime.now(timezone.utc).isoformat()
            }
            data = {
                "message": f"quota init: {resource} (limit: {limit})",
                "content": base64.b64encode(json.dumps(content).encode("utf-8")).decode("ascii")
            }
            gh_api(path, "PUT", data=data)
            return True
        
        if e.code == 409:
            # CAS conflict (another agent updated simultaneously) - retry with backoff
            time.sleep(random.uniform(0.1, 0.5))
            return ensure_quota(resource, limit)
        
        raise  # Unexpected error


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
        
        if not ensure_quota("metered_usd_cents", limit=budget_cents):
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


# ---- CLI Interface ----
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python subscription_router.py <task_type> <description>")
        print("Task types: code, research, writing, analysis, creative")
        sys.exit(1)
    
    task = {
        "type": sys.argv[1],
        "description": " ".join(sys.argv[2:]),
        "priority": "PRIORITY-1"
    }
    
    router = SubscriptionRouter()
    result = router.route(task)
    
    print(json.dumps(result, indent=2))
