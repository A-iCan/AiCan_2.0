#!/usr/bin/env python3
"""
Scientific Pruner (Optimizer) - Backlog Convergence Tool

Automatically processes open PRs based on scientific pass/fail criteria:
- Auto-merge PRs that pass Scientific Gate
- Auto-close PRs that fail or are obsolete
- Enforces single validated workflow (MergeProof P0 focus)

Usage:
    python scripts/scientific_pruner.py --auto-merge --auto-close --limit 50
"""

import argparse
import os
import sys
import subprocess
from typing import List, Dict, Any, Optional

# GitHub API helpers
GITHUB_API = "https://api.github.com"
REPO = os.environ.get("GITHUB_REPOSITORY", "A-iCan/AiCan_2.0")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def get_open_prs(limit: int = 50) -> List[Dict[str, Any]]:
    """Get list of open PRs from GitHub."""
    if not GITHUB_TOKEN:
        # Fallback to gh CLI
        try:
            result = subprocess.run(
                ["gh", "pr", "list", "--state", "open", "--limit", str(limit), "--json", "number,title,headRefName,state"],
                capture_output=True,
                text=True,
                check=True,
            )
            import json
            return json.loads(result.stdout)
        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
            print("[WARNING] Cannot fetch PRs: GITHUB_TOKEN not set and gh CLI not available")
            return []
    
    # Use GitHub API if token available
    import requests
    headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"}
    url = f"{GITHUB_API}/repos/{REPO}/pulls?state=open&per_page={limit}"
    try:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[ERROR] Failed to fetch PRs: {e}")
        return []


def check_pr_ci_status(pr_number: int) -> Optional[str]:
    """Check CI status for a PR. Returns 'pass', 'fail', or 'pending'."""
    try:
        result = subprocess.run(
            ["gh", "pr", "checks", str(pr_number)],
            capture_output=True,
            text=True,
            check=True,
        )
        output = result.stdout.lower()
        
        # Check for Scientific Gate
        if "aican scientific gate" in output or "scientific gate" in output:
            if "pass" in output or "success" in output:
                return "pass"
            elif "fail" in output or "error" in output:
                return "fail"
        
        # Fallback: check general CI status
        if "success" in output or "pass" in output:
            return "pass"
        elif "failure" in output or "error" in output:
            return "fail"
        else:
            return "pending"
    except subprocess.CalledProcessError:
        return "pending"


def is_mergeproof_related(pr: Dict[str, Any]) -> bool:
    """Check if PR is related to MergeProof monetization (P0 focus)."""
    title = pr.get("title", "").lower()
    body = pr.get("body", "").lower()
    branch = pr.get("headRefName", "").lower()
    
    keywords = ["mergeproof", "monetization", "p0", "revenue", "rent", "ultra audit"]
    text = f"{title} {body} {branch}"
    
    return any(keyword in text for keyword in keywords)


def auto_merge_pr(pr_number: int, dry_run: bool = False) -> bool:
    """Auto-merge a PR that passes Scientific Gate."""
    if dry_run:
        print(f"[DRY RUN] Would auto-merge PR #{pr_number}")
        return True
    
    try:
        subprocess.run(
            ["gh", "pr", "merge", str(pr_number), "--auto", "--squash"],
            check=True,
            capture_output=True,
        )
        print(f"✅ Auto-merged PR #{pr_number}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to auto-merge PR #{pr_number}: {e}")
        return False


def auto_close_pr(pr_number: int, reason: str, dry_run: bool = False) -> bool:
    """Auto-close a PR that fails or is obsolete."""
    if dry_run:
        print(f"[DRY RUN] Would close PR #{pr_number}: {reason}")
        return True
    
    try:
        subprocess.run(
            ["gh", "pr", "close", str(pr_number), "--comment", f"Closed by Scientific Pruner: {reason}"],
            check=True,
            capture_output=True,
        )
        print(f"✅ Closed PR #{pr_number}: {reason}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to close PR #{pr_number}: {e}")
        return False


def process_prs(auto_merge: bool, auto_close: bool, limit: int, dry_run: bool = False) -> Dict[str, int]:
    """Process open PRs based on scientific criteria."""
    prs = get_open_prs(limit)
    
    if not prs:
        print("[INFO] No open PRs found")
        return {"merged": 0, "closed": 0, "pending": 0, "skipped": 0}
    
    stats = {"merged": 0, "closed": 0, "pending": 0, "skipped": 0}
    
    print(f"\n🔍 Processing {len(prs)} open PR(s)...\n")
    
    for pr in prs:
        pr_number = pr.get("number")
        title = pr.get("title", "Untitled")
        
        print(f"PR #{pr_number}: {title}")
        
        # Check if MergeProof related (P0 priority)
        is_p0 = is_mergeproof_related(pr)
        
        # Check CI status
        ci_status = check_pr_ci_status(pr_number)
        
        print(f"  CI Status: {ci_status}")
        print(f"  P0 Related: {is_p0}")
        
        # Decision logic
        if ci_status == "pass":
            if auto_merge:
                if auto_merge_pr(pr_number, dry_run):
                    stats["merged"] += 1
            else:
                print(f"  ⏸️  Would merge (--auto-merge not set)")
                stats["skipped"] += 1
        elif ci_status == "fail":
            if auto_close:
                reason = "CI failed Scientific Gate"
                if auto_close_pr(pr_number, reason, dry_run):
                    stats["closed"] += 1
            else:
                print(f"  ⏸️  Would close (--auto-close not set)")
                stats["skipped"] += 1
        elif ci_status == "pending":
            print(f"  ⏳ CI still pending, skipping")
            stats["pending"] += 1
        else:
            # Unknown status - close if not P0 related
            if not is_p0 and auto_close:
                reason = "Not MergeProof P0 related and CI status unknown"
                if auto_close_pr(pr_number, reason, dry_run):
                    stats["closed"] += 1
            else:
                stats["skipped"] += 1
        
        print()
    
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scientific Pruner - Auto-merge passing PRs, close failing ones"
    )
    parser.add_argument("--auto-merge", action="store_true", help="Auto-merge PRs that pass CI")
    parser.add_argument("--auto-close", action="store_true", help="Auto-close PRs that fail CI")
    parser.add_argument("--limit", type=int, default=50, help="Maximum number of PRs to process")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (no actual changes)")
    
    args = parser.parse_args()
    
    if not args.auto_merge and not args.auto_close:
        print("[ERROR] Must specify --auto-merge and/or --auto-close")
        return 1
    
    print("=" * 80)
    print("SCIENTIFIC PRUNER (OPTIMIZER) - BACKLOG CONVERGENCE")
    print("=" * 80)
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print(f"Auto-merge: {args.auto_merge}")
    print(f"Auto-close: {args.auto_close}")
    print(f"Limit: {args.limit}")
    print()
    
    stats = process_prs(args.auto_merge, args.auto_close, args.limit, args.dry_run)
    
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print(f"Merged: {stats['merged']}")
    print(f"Closed: {stats['closed']}")
    print(f"Pending: {stats['pending']}")
    print(f"Skipped: {stats['skipped']}")
    print()
    
    if stats["merged"] > 0 or stats["closed"] > 0:
        print("✅ Backlog processed successfully")
        return 0
    else:
        print("ℹ️  No actions taken")
        return 0


if __name__ == "__main__":
    sys.exit(main())
