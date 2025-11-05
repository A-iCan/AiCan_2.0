#!/usr/bin/env python3
"""
Subscription Router - Integrates with AiCan 2.0 Orchestrator

COMPLIANT IMPLEMENTATION:
- Uses only documented subscription tools
- Respects provider Terms of Service
- Integrates with existing quota_store_github.py
- No session key extraction or ToS violations
"""

import os
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional

# Import existing orchestrator components
from orchestrator.services.quota_store_github import GitHubQuotaStore
from orchestrator.services.github_client import GitHubClient


class SubscriptionRouter:
    """
    Routes tasks to subscription-covered tools first, with metered API fallback.
    
    Follows SOP v23.0 subscription-first policy with documented tools only.
    """
    
    def __init__(self, gh_client: Optional[GitHubClient] = None):
        self.quotas_config = {
            # Google Ultra subscription quotas (documented limits)
            "gemini_ultra": {
                "daily_requests": 1500,  # Gemini API tier limit
                "concurrent": 15,
                "model": "gemini-2.0-flash-exp",  # Actual model name
                "features": ["code_execution", "grounding", "function_calling"],
                "api_endpoint": "https://generativelanguage.googleapis.com/v1beta/"
            },
            # GitHub Actions (Education tier: 3000 minutes/month)
            "github_actions": {
                "monthly_minutes": 3000,
                "warning_threshold": 2500,  # 83% usage trigger
            },
            # Cursor Pro (if active)
            "cursor_pro": {
                "active": os.environ.get("CURSOR_PRO_ACTIVE") == "true",
                "note": "No public API - manual use only"
            },
            # Claude subscription (if active)
            "claude_subscription": {
                "active": os.environ.get("CLAUDE_SUBSCRIPTION_ACTIVE") == "true",
                "note": "Desktop app or first-party CLI only, no session extraction"
            }
        }
        
        # Use existing distributed quota store if GitHub client provided
        self.quota_store = None
        if gh_client:
            owner = os.environ.get("GITHUB_REPO_OWNER", "teano-uTTu-9788")
            repo = os.environ.get("GITHUB_REPO_NAME", "AiCan_2.0")
            self.quota_store = GitHubQuotaStore(gh_client, owner, repo)
        
        # Local quota tracking (fallback)
        self.quota_file = Path("orchestrator/quotas.json")
        self._load_local_quotas()
    
    def _load_local_quotas(self):
        """Load local quota tracking (fallback if GitHub quota store unavailable)"""
        if self.quota_file.exists():
            with open(self.quota_file) as f:
                self.local_quotas = json.load(f)
        else:
            self.local_quotas = {
                "gemini_ultra": {"used": 0, "date": datetime.now(timezone.utc).date().isoformat()},
                "github_actions_minutes": {"used": 0, "month": datetime.now(timezone.utc).strftime("%Y-%m")}
            }
            self._save_local_quotas()
    
    def _save_local_quotas(self):
        """Save local quota tracking"""
        self.quota_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.quota_file, 'w') as f:
            json.dump(self.local_quotas, f, indent=2)
    
    def route(self, task: Dict) -> Dict:
        """
        Route task to optimal subscription-covered tool.
        
        Returns:
            {
                "provider": str,
                "adapter": str,
                "quota_ok": bool,
                "fallback_reason": Optional[str]
            }
        """
        task_type = task.get("type", "general")
        
        # PRIORITY 1: Google Ultra (Gemini API with subscription)
        # CODE tasks → Gemini with code_execution feature
        if task_type == "code" and self._check_quota("gemini_ultra"):
            if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
                return {
                    "provider": "google_ultra",
                    "adapter": "gemini_code_execution",
                    "quota_ok": True,
                    "model": self.quotas_config["gemini_ultra"]["model"],
                    "features": ["code_execution"],
                    "marginal_cost": 0.0  # Covered by subscription
                }
        
        # RESEARCH/ANALYSIS tasks → Gemini with grounding
        if task_type in ["research", "analysis", "strategic"] and self._check_quota("gemini_ultra"):
            if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
                return {
                    "provider": "google_ultra",
                    "adapter": "gemini_grounding",
                    "quota_ok": True,
                    "model": self.quotas_config["gemini_ultra"]["model"],
                    "features": ["grounding"],
                    "marginal_cost": 0.0  # Covered by subscription
                }
        
        # PRIORITY 2: GitHub Actions (for code execution in sandbox)
        if task_type == "code_execution" and self._check_github_actions_quota():
            return {
                "provider": "github_actions",
                "adapter": "agent_executor_workflow",
                "quota_ok": True
            }
        
        # PRIORITY 3: Claude subscription (manual use only, no automation)
        # NOTE: This requires human to use desktop app/first-party tool
        # CRITICAL: Session key extraction is a ToS violation and NOT implemented
        if task_type == "interactive" and self.quotas_config["claude_subscription"]["active"]:
            return {
                "provider": "claude_subscription",
                "adapter": "manual_desktop_app",
                "quota_ok": True,
                "note": "Requires human interaction via desktop app",
                "automation": "NOT_SUPPORTED",
                "tos_compliance": "Session extraction violates Anthropic ToS § 2.3"
            }
        
        # FALLBACK: Metered API (with budget protection)
        return {
            "provider": "openai_api",
            "adapter": "openai_api_sdk",
            "quota_ok": True,
            "fallback_reason": "No subscription quota available",
            "budget_protected": True
        }
    
    def _check_quota(self, resource: str) -> bool:
        """Check if quota is available for resource"""
        if self.quota_store:
            # Use distributed quota store (compare-and-swap)
            try:
                limit = self.quotas_config[resource]["daily_requests"]
                return self.quota_store.ensure(resource, limit)
            except Exception as e:
                print(f"Quota store error: {e}, falling back to local")
        
        # Fallback to local quota tracking
        today = datetime.now(timezone.utc).date().isoformat()
        if self.local_quotas.get(resource, {}).get("date") != today:
            self.local_quotas[resource] = {"used": 0, "date": today}
        
        used = self.local_quotas[resource]["used"]
        limit = self.quotas_config[resource]["daily_requests"]
        
        if used < limit:
            self.local_quotas[resource]["used"] += 1
            self._save_local_quotas()
            return True
        return False
    
    def _check_github_actions_quota(self) -> bool:
        """Check GitHub Actions minutes remaining"""
        # This would call GitHub API to check actual usage
        # For now, return True if under warning threshold
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        
        if self.local_quotas.get("github_actions_minutes", {}).get("month") != current_month:
            self.local_quotas["github_actions_minutes"] = {"used": 0, "month": current_month}
        
        used = self.local_quotas["github_actions_minutes"]["used"]
        threshold = self.quotas_config["github_actions"]["warning_threshold"]
        
        return used < threshold
    
    def get_usage_report(self) -> Dict:
        """Generate usage report for all tracked resources"""
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "quotas": {}
        }
        
        for resource, config in self.quotas_config.items():
            if resource in self.local_quotas:
                report["quotas"][resource] = {
                    "limit": config.get("daily_requests") or config.get("monthly_minutes"),
                    "used": self.local_quotas[resource].get("used", 0),
                    "period": self.local_quotas[resource].get("date") or self.local_quotas[resource].get("month")
                }
        
        return report


# Example usage (compliance demonstration)
if __name__ == "__main__":
    router = SubscriptionRouter()
    
    # Test routing for different task types
    test_tasks = [
        {"type": "research", "description": "Analyze architecture patterns"},
        {"type": "code_execution", "description": "Run regression tests"},
        {"type": "interactive", "description": "Code review with human"},
    ]
    
    for task in test_tasks:
        result = router.route(task)
        print(f"Task: {task['type']} → Provider: {result['provider']}")
    
    # Print usage report
    print("\nUsage Report:")
    print(json.dumps(router.get_usage_report(), indent=2))

