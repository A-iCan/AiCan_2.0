#!/usr/bin/env python3
"""
MergeProof Dogfood Metrics Collector

Collects human-labeled harm metrics from MergeProof dogfood PRs in AiCan_2.0.

This script:
- Scans PRs labeled with `mergeproof-internal` (or matching title substring)
- Extracts `[MERGEPROOF_DOGFOOD_METRICS]` blocks from PR comments
- Aggregates into a single metrics JSON file for Scientific Pruner consumption

Usage:
    python scripts/mergeproof_collect_dogfood_metrics.py \
      --repo A-iCan/AiCan_2.0 \
      --label mergeproof-internal \
      --state closed \
      --experiment-id mergeproof_dogfood_aican2_repo_v1 \
      --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json

Ethics:
- Internal-only: AiCan_2.0 repo only, no customer repos
- Human-labeled: Only counts decisions explicitly labeled by reviewers
- No heuristics: Does not infer harm from PR reversion, CI failures, etc.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

try:
    import requests
except ImportError:
    print("ERROR: requests library required. Install with: pip install requests", file=sys.stderr)
    sys.exit(1)


@dataclass
class DogfoodMetrics:
    """Single PR's dogfood metrics block."""
    total_decisions: int
    harmful_decisions: int
    notes: Optional[str] = None


def get_github_token() -> str:
    """Get GitHub token from environment."""
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        raise RuntimeError(
            "GitHub token required. Set GITHUB_TOKEN or GH_TOKEN environment variable."
        )
    return token


def parse_metrics_block(text: str) -> Optional[DogfoodMetrics]:
    """
    Parse a [MERGEPROOF_DOGFOOD_METRICS] block from PR comment text.
    
    Expected format:
    [MERGEPROOF_DOGFOOD_METRICS]
    total_decisions=24
    harmful_decisions=1
    notes=One subtle bug caught during review; rest were good.
    """
    # Find the block
    pattern = r'\[MERGEPROOF_DOGFOOD_METRICS\](.*?)(?=\[|$)'
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if not match:
        return None
    
    block_text = match.group(1)
    
    # Parse key=value pairs
    total_decisions = None
    harmful_decisions = None
    notes = None
    
    for line in block_text.splitlines():
        line = line.strip()
        if not line:
            continue
        
        if line.startswith("total_decisions="):
            try:
                total_decisions = int(line.split("=", 1)[1])
            except ValueError:
                continue
        elif line.startswith("harmful_decisions="):
            try:
                harmful_decisions = int(line.split("=", 1)[1])
            except ValueError:
                continue
        elif line.startswith("notes="):
            notes = line.split("=", 1)[1].strip()
    
    if total_decisions is None or harmful_decisions is None:
        return None
    
    return DogfoodMetrics(
        total_decisions=total_decisions,
        harmful_decisions=harmful_decisions,
        notes=notes,
    )


def fetch_prs(
    repo: str,
    token: str,
    label: Optional[str] = None,
    title_substring: Optional[str] = None,
    state: str = "closed",
) -> List[Dict]:
    """Fetch PRs from GitHub API."""
    owner, repo_name = repo.split("/", 1)
    url = f"https://api.github.com/repos/{owner}/{repo_name}/pulls"
    
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    
    params = {
        "state": state,
        "per_page": 100,
        "sort": "updated",
        "direction": "desc",
    }
    
    all_prs = []
    page = 1
    
    while True:
        params["page"] = page
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        
        prs = response.json()
        if not prs:
            break
        
        # Filter by label if specified
        if label:
            prs = [
                pr for pr in prs
                if any(lb["name"] == label for lb in pr.get("labels", []))
            ]
        
        # Filter by title substring if specified
        if title_substring:
            prs = [
                pr for pr in prs
                if title_substring.lower() in pr.get("title", "").lower()
            ]
        
        all_prs.extend(prs)
        
        if len(prs) < 100:
            break
        
        page += 1
    
    return all_prs


def fetch_pr_comments(repo: str, pr_number: int, token: str) -> List[str]:
    """Fetch all issue comments for a PR (including PR body and review comments)."""
    owner, repo_name = repo.split("/", 1)
    
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    
    comments = []
    
    # Get PR body
    pr_url = f"https://api.github.com/repos/{owner}/{repo_name}/pulls/{pr_number}"
    response = requests.get(pr_url, headers=headers, timeout=30)
    response.raise_for_status()
    pr_data = response.json()
    if pr_data.get("body"):
        comments.append(pr_data["body"])
    
    # Get issue comments
    comments_url = f"https://api.github.com/repos/{owner}/{repo_name}/issues/{pr_number}/comments"
    response = requests.get(comments_url, headers=headers, timeout=30)
    response.raise_for_status()
    for comment in response.json():
        if comment.get("body"):
            comments.append(comment["body"])
    
    return comments


def collect_metrics(
    repo: str,
    token: str,
    label: Optional[str] = None,
    title_substring: Optional[str] = None,
    state: str = "closed",
) -> Dict:
    """Collect dogfood metrics from all matching PRs."""
    prs = fetch_prs(repo, token, label=label, title_substring=title_substring, state=state)
    
    total_decisions = 0
    harmful_decisions = 0
    pr_numbers = []
    pr_metrics = {}
    
    for pr in prs:
        pr_number = pr["number"]
        pr_numbers.append(pr_number)
        
        # Fetch all comments for this PR
        comments = fetch_pr_comments(repo, pr_number, token)
        
        # Find the LAST metrics block (reviewer can update it)
        metrics = None
        for comment in reversed(comments):
            parsed = parse_metrics_block(comment)
            if parsed:
                metrics = parsed
                break
        
        if metrics:
            total_decisions += metrics.total_decisions
            harmful_decisions += metrics.harmful_decisions
            pr_metrics[pr_number] = {
                "total_decisions": metrics.total_decisions,
                "harmful_decisions": metrics.harmful_decisions,
                "notes": metrics.notes,
            }
    
    harmful_rate = harmful_decisions / total_decisions if total_decisions > 0 else 0.0
    
    return {
        "repo": repo,
        "n_prs": len(pr_numbers),
        "pr_numbers": sorted(pr_numbers),
        "total_decisions": total_decisions,
        "harmful_decisions": harmful_decisions,
        "harmful_rate": round(harmful_rate, 4),
        "pr_metrics": pr_metrics,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect MergeProof dogfood metrics from GitHub PRs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    
    parser.add_argument(
        "--repo",
        required=True,
        help="Repository in format 'owner/repo' (e.g., 'A-iCan/AiCan_2.0')",
    )
    parser.add_argument(
        "--label",
        help="Filter PRs by label (e.g., 'mergeproof-internal')",
    )
    parser.add_argument(
        "--title-substring",
        help="Filter PRs by title substring (e.g., 'MergeProof')",
    )
    parser.add_argument(
        "--state",
        default="closed",
        choices=["open", "closed", "all"],
        help="PR state filter (default: closed)",
    )
    parser.add_argument(
        "--experiment-id",
        required=True,
        help="Experiment ID (e.g., 'mergeproof_dogfood_aican2_repo_v1')",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output JSON file path",
    )
    
    args = parser.parse_args()
    
    if not args.label and not args.title_substring:
        print(
            "ERROR: Must specify either --label or --title-substring to filter PRs",
            file=sys.stderr,
        )
        return 1
    
    try:
        token = get_github_token()
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    
    try:
        metrics = collect_metrics(
            repo=args.repo,
            token=token,
            label=args.label,
            title_substring=args.title_substring,
            state=args.state,
        )
        
        # Add experiment metadata
        output_data = {
            "experiment_id": args.experiment_id,
            "collected_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
            **metrics,
        }
        
        # Write output
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, sort_keys=True)
        
        print(f"✅ Collected metrics from {metrics['n_prs']} PRs")
        print(f"   Total decisions: {metrics['total_decisions']}")
        print(f"   Harmful decisions: {metrics['harmful_decisions']}")
        print(f"   Harmful rate: {metrics['harmful_rate']:.2%}")
        print(f"   Output: {output_path}")
        
        # Adversarial warnings
        if metrics["total_decisions"] < 50:
            print(
                "\n⚠️  WARNING: total_decisions < 50. Treat any rate as noise; keep collecting.",
                file=sys.stderr,
            )
        elif metrics["harmful_rate"] > 0.05:
            print(
                f"\n⚠️  WARNING: harmful_rate ({metrics['harmful_rate']:.2%}) > 0.05. "
                "MergeProof may not be safe enough even for alpha dogfood.",
                file=sys.stderr,
            )
        elif metrics["total_decisions"] >= 200 and metrics["harmful_rate"] <= 0.05:
            print(
                "\n✅ MergeProof is plausibly safe enough for internal alpha (AiCan repos only).",
            )
        
        return 0
        
    except requests.RequestException as e:
        print(f"ERROR: GitHub API request failed: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr, exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
