#!/usr/bin/env python3
"""
Auto-merge worker for safe PRs
Evaluates PRs against autonomy policy and auto-merges when safe
"""
import json
import os
import re
import sys
from typing import Any, Dict, List

import requests

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.policies.autonomy_policy import (
    CONFIG,
    compute_autonomy_score,
    is_safe_for_automerge,
)


class AutoMergeWorker:
    """Worker that evaluates and merges safe PRs"""

    def __init__(self, repo: str, token: str, dry_run: bool = False):
        self.repo = repo
        self.token = token
        self.dry_run = dry_run
        self.api_base = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def get_open_prs(self) -> List[Dict[str, Any]]:
        """Get all open PRs for the repository"""
        url = f"{self.api_base}/repos/{self.repo}/pulls"
        params = {"state": "open", "per_page": 100}
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    def get_pr_files(self, pr_number: int) -> List[str]:
        """Get list of changed file paths in a PR"""
        url = f"{self.api_base}/repos/{self.repo}/pulls/{pr_number}/files"
        params = {"per_page": 100}
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        files = response.json()
        return [f["filename"] for f in files]

    def extract_agent_meta_from_pr(self, pr: Dict[str, Any]) -> Dict[str, Any]:
        """Extract AGENT_META from PR body"""
        body = pr.get("body", "") or ""
        # Look for <!--AGENT_META-->...<!--/AGENT_META-->
        pattern = r"<!--AGENT_META-->(.*?)<!--/AGENT_META-->"
        match = re.search(pattern, body, re.DOTALL)
        if match:
            try:
                meta_json = match.group(1).strip()
                return json.loads(meta_json)
            except json.JSONDecodeError:
                print(f"PR #{pr['number']}: Failed to parse AGENT_META JSON")
                return {}
        return {}

    def get_pr_checks(self, pr_number: int, sha: str) -> List[Dict[str, Any]]:
        """Get check runs for a PR's head SHA"""
        url = f"{self.api_base}/repos/{self.repo}/commits/{sha}/check-runs"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json().get("check_runs", [])

    def compute_check_run_quality(self, pr_number: int, sha: str) -> float:
        """Compute check run quality as ratio of successful runs"""
        checks = self.get_pr_checks(pr_number, sha)
        if not checks:
            # No checks configured, assume pass
            return 1.0

        total = len(checks)
        successful = sum(1 for c in checks if c.get("conclusion") == "success")
        return successful / total if total > 0 else 1.0

    def are_checks_green(self, pr_number: int, sha: str) -> bool:
        """Check if all required checks are passing"""
        checks = self.get_pr_checks(pr_number, sha)
        if not checks:
            # No checks configured
            return True

        for check in checks:
            conclusion = check.get("conclusion")
            if conclusion not in ["success", "skipped", "neutral"]:
                return False
        return True

    def merge_pr(self, pr_number: int, merge_method: str = "squash") -> Dict[str, Any]:
        """Merge a PR"""
        url = f"{self.api_base}/repos/{self.repo}/pulls/{pr_number}/merge"
        data = {
            "merge_method": merge_method,
            "commit_title": f"Auto-merge PR #{pr_number}",
        }

        if self.dry_run:
            print(f"[DRY-RUN] Would merge PR #{pr_number} using {merge_method}")
            return {"success": True, "dry_run": True}

        response = requests.put(url, headers=self.headers, json=data)
        response.raise_for_status()
        return response.json()

    def evaluate_pr(self, pr: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate a PR for auto-merge eligibility"""
        pr_number = pr["number"]
        head_sha = pr["head"]["sha"]

        print(f"\n=== Evaluating PR #{pr_number}: {pr['title']}")

        # Get changed files
        changed_paths = self.get_pr_files(pr_number)
        print(f"  Changed paths: {changed_paths}")

        # Extract task metadata
        task_meta = self.extract_agent_meta_from_pr(pr)
        if not task_meta:
            # Fallback: count lines changed
            additions = pr.get("additions", 0)
            deletions = pr.get("deletions", 0)
            task_meta = {"lines_changed": additions + deletions}

        print(f"  Task meta: {task_meta}")

        # Compute check run quality
        check_quality = self.compute_check_run_quality(pr_number, head_sha)
        print(f"  Check run quality: {check_quality:.3f}")

        # Compute autonomy score
        score = compute_autonomy_score(changed_paths, task_meta, check_quality)
        print(f"  Autonomy score: {score:.3f}")
        print(f"  Auto-approve threshold: {CONFIG['auto_approve_threshold']}")

        # Check if safe for automerge
        is_safe = is_safe_for_automerge(changed_paths, task_meta, check_quality)
        print(f"  Safe for automerge: {is_safe}")

        # Check if checks are green
        checks_green = self.are_checks_green(pr_number, head_sha)
        print(f"  Checks green: {checks_green}")

        return {
            "pr_number": pr_number,
            "score": score,
            "is_safe": is_safe,
            "checks_green": checks_green,
            "should_merge": is_safe and checks_green,
            "changed_paths": changed_paths,
            "task_meta": task_meta,
        }

    def process_prs(self):
        """Process all open PRs"""
        print(f"Auto-merge worker starting (dry_run={self.dry_run})")
        print(f"Repository: {self.repo}")
        print(f"Config: {CONFIG}")

        prs = self.get_open_prs()
        print(f"\nFound {len(prs)} open PRs")

        results = []
        for pr in prs:
            evaluation = self.evaluate_pr(pr)
            results.append(evaluation)

            if evaluation["should_merge"]:
                print(f"\n✅ PR #{evaluation['pr_number']} approved for auto-merge")
                try:
                    merge_result = self.merge_pr(evaluation["pr_number"])
                    print(f"  Merge result: {merge_result}")
                except Exception as e:
                    print(f"  ❌ Merge failed: {e}")
            else:
                reasons = []
                if not evaluation["is_safe"]:
                    reasons.append("does not meet safety policy")
                if not evaluation["checks_green"]:
                    reasons.append("checks not green")
                print(f"\n⏸️  PR #{evaluation['pr_number']} not merged: {', '.join(reasons)}")

        # Summary
        print(f"\n{'='*60}")
        print("Summary:")
        print(f"  Total PRs evaluated: {len(results)}")
        print(f"  PRs merged: {sum(1 for r in results if r['should_merge'])}")
        print(f"  PRs pending: {sum(1 for r in results if not r['should_merge'])}")

        return results


def main():
    # Get configuration from environment
    repo = os.getenv("TARGET_REPO")
    token = os.getenv("INSTALLATION_TOKEN") or os.getenv("GITHUB_TOKEN")
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    if not repo:
        print("ERROR: TARGET_REPO environment variable not set")
        sys.exit(1)

    if not token:
        print("ERROR: INSTALLATION_TOKEN or GITHUB_TOKEN environment variable not set")
        sys.exit(1)

    worker = AutoMergeWorker(repo, token, dry_run)
    worker.process_prs()


if __name__ == "__main__":
    main()
