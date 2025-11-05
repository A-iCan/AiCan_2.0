#!/usr/bin/env python3
"""
Auto-PR Dispatcher

Integrates with Agent Proxy to dispatch repository_dispatch events
for automatic PR creation based on agent tasks.

Usage:
    from orchestrator.services.auto_pr_dispatcher import dispatch_auto_pr
    
    dispatch_auto_pr(
        correlation_id="agent-task-123",
        pr_title="Fix: Bug in subscription router",
        pr_body="Detailed description...",
        task_script="echo 'Fix applied' > fix.txt"
    )
"""

import os
import requests
from typing import Optional, Dict, Any
from datetime import datetime, timezone


class AutoPRDispatcher:
    """Dispatches repository_dispatch events for auto-PR creation"""
    
    def __init__(self, github_token: Optional[str] = None, repo: str = "teano-uTTu-9788/AiCan_2.0"):
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN")
        self.repo = repo
        self.base_url = f"https://api.github.com/repos/{repo}/dispatches"
        
        if not self.github_token:
            raise ValueError("GITHUB_TOKEN required for auto-PR dispatch")
    
    def dispatch(
        self,
        correlation_id: str,
        pr_title: str,
        pr_body: str = "",
        source_branch: str = "main",
        task_script: Optional[str] = None,
        automation_mode: str = ""
    ) -> Dict[str, Any]:
        """
        Dispatch a repository_dispatch event to create PR automatically.
        
        Args:
            correlation_id: Unique identifier for tracking
            pr_title: Title for the pull request
            pr_body: Description for the pull request
            source_branch: Base branch (default: main)
            task_script: Optional bash script to execute before creating PR
            automation_mode: 'AUTO_CREATE_PR' to auto-create PR, '' to only push branch (default: '')
        
        Returns:
            Dictionary with dispatch status and details
        
        Raises:
            requests.HTTPError: If GitHub API request fails
        
        Note:
            By default (automation_mode=''), only creates and pushes branch.
            Set automation_mode='AUTO_CREATE_PR' to automatically create pull request.
        """
        
        payload = {
            "event_type": "agent-pr-request",
            "client_payload": {
                "correlation_id": correlation_id,
                "pr_title": pr_title,
                "pr_body": pr_body,
                "source_branch": source_branch,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "automation_mode": automation_mode,  # By default empty string (no auto-PR)
                "sourceContext": {
                    "source": f"sources/github/{self.repo}",
                    "githubRepoContext": {
                        "startingBranch": source_branch
                    }
                }
            }
        }
        
        # Add task script if provided
        if task_script:
            payload["client_payload"]["task_script"] = task_script
        
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.github_token}",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        
        response = requests.post(
            self.base_url,
            json=payload,
            headers=headers,
            timeout=10
        )
        
        response.raise_for_status()
        
        return {
            "status": "dispatched",
            "correlation_id": correlation_id,
            "event_type": "agent-pr-request",
            "timestamp": payload["client_payload"]["timestamp"],
            "pr_title": pr_title
        }


def dispatch_auto_pr(
    correlation_id: str,
    pr_title: str,
    pr_body: str = "",
    source_branch: str = "main",
    task_script: Optional[str] = None,
    automation_mode: str = "",
    github_token: Optional[str] = None
) -> Dict[str, Any]:
    """
    Convenience function to dispatch auto-PR creation.
    
    Args:
        automation_mode: 'AUTO_CREATE_PR' to auto-create PR (default: '' - push branch only)
    
    Example (auto-create PR):
        result = dispatch_auto_pr(
            correlation_id="agent-fix-123",
            pr_title="fix: Correct subscription router logic",
            pr_body="This PR fixes the routing issue identified in CPP #57",
            task_script="sed -i 's/jules/gemini/g' orchestrator/services/subscription_router.py",
            automation_mode="AUTO_CREATE_PR"  # Explicit opt-in
        )
    
    Example (push branch only, no PR):
        result = dispatch_auto_pr(
            correlation_id="agent-fix-123",
            pr_title="fix: Correct subscription router logic",
            # automation_mode not set - only pushes branch, no PR
        )
    """
    dispatcher = AutoPRDispatcher(github_token=github_token)
    return dispatcher.dispatch(
        correlation_id=correlation_id,
        pr_title=pr_title,
        pr_body=pr_body,
        source_branch=source_branch,
        task_script=task_script,
        automation_mode=automation_mode
    )


# Example usage
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python auto_pr_dispatcher.py <correlation_id> <pr_title> [pr_body]")
        sys.exit(1)
    
    correlation_id = sys.argv[1]
    pr_title = sys.argv[2]
    pr_body = sys.argv[3] if len(sys.argv) > 3 else ""
    
    try:
        result = dispatch_auto_pr(
            correlation_id=correlation_id,
            pr_title=pr_title,
            pr_body=pr_body
        )
        print(f"✅ Auto-PR dispatched: {result['correlation_id']}")
        print(f"   Title: {result['pr_title']}")
        print(f"   Timestamp: {result['timestamp']}")
    except Exception as e:
        print(f"❌ Failed to dispatch: {e}")
        sys.exit(1)

