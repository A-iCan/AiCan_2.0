#!/usr/bin/env python3
"""
GitHub Issue Deduplication Script
Cleans up duplicate issues from the Jules task queue.

Usage:
    export GITHUB_TOKEN="ghp_YOUR_TOKEN"
    python3 cleanup_duplicates.py
"""

import os
import sys
from collections import defaultdict
from datetime import datetime
from typing import List, Dict

try:
    from github import Github, GithubException
except ImportError:
    print("ERROR: PyGithub not installed. Run: pip install PyGithub")
    sys.exit(1)


def get_github_client() -> Github:
    """Initialize GitHub client with token from environment."""
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("ERROR: GITHUB_TOKEN environment variable not set")
        print("Set it with: export GITHUB_TOKEN='ghp_YOUR_TOKEN'")
        sys.exit(1)
    return Github(token)


def fetch_jules_issues(repo_name: str = "A-iCan/AiCan_2.0"):
    """Fetch all open Jules task issues from the repository."""
    print(f"🔍 Fetching issues from {repo_name}...")

    gh = get_github_client()
    repo = gh.get_repo(repo_name)

    # Fetch open issues with jules-task label
    # If the label doesn't exist, fetch all open issues and filter by title pattern
    try:
        issues = repo.get_issues(state='open', labels=['jules-task'])
        issues_list = list(issues)
    except GithubException:
        # Fallback: fetch all open issues and filter by title pattern
        print("⚠️  'jules-task' label not found, filtering by title pattern...")
        all_issues = repo.get_issues(state='open')
        issues_list = [
            issue for issue in all_issues
            if 'jules' in issue.title.lower() or 'hypothesis' in issue.title.lower()
        ]

    print(f"✅ Found {len(issues_list)} Jules-related issues")
    return issues_list


def group_by_title(issues: List) -> Dict[str, List]:
    """Group issues by title to identify duplicates."""
    issues_by_title = defaultdict(list)

    for issue in issues:
        # Normalize title (strip whitespace, lowercase for comparison)
        normalized_title = issue.title.strip()
        issues_by_title[normalized_title].append(issue)

    return issues_by_title


def close_duplicates(issues_by_title: Dict[str, List], dry_run: bool = False):
    """Close duplicate issues, keeping the oldest one."""
    total_duplicates = 0
    total_unique = 0

    for title, issues in issues_by_title.items():
        if len(issues) == 1:
            total_unique += 1
            continue

        # Sort by creation date (oldest first)
        issues.sort(key=lambda x: x.created_at)

        original = issues[0]
        duplicates = issues[1:]

        print(f"\n📋 Title: {title}")
        print(f"   ✅ Keeping original: #{original.number} (created {original.created_at})")

        for duplicate in duplicates:
            total_duplicates += 1
            print(f"   ❌ Closing duplicate: #{duplicate.number} (created {duplicate.created_at})")

            if not dry_run:
                try:
                    # Add comment linking to original
                    comment = f"Closing as a duplicate of #{original.number}."
                    duplicate.create_comment(comment)

                    # Close the duplicate
                    duplicate.edit(state='closed')
                    print(f"      ✅ Successfully closed #{duplicate.number}")
                except GithubException as e:
                    print(f"      ⚠️  Failed to close #{duplicate.number}: {e}")
            else:
                print(f"      🔍 [DRY RUN] Would close #{duplicate.number}")

    print(f"\n{'='*60}")
    print(f"📊 Summary:")
    print(f"   Unique issues: {total_unique}")
    print(f"   Duplicate issues {'found' if dry_run else 'closed'}: {total_duplicates}")
    print(f"{'='*60}\n")


def main():
    """Main execution function."""
    print("="*60)
    print("GitHub Issue Deduplication Script")
    print("="*60 + "\n")

    # Check for dry-run mode
    dry_run = '--dry-run' in sys.argv
    if dry_run:
        print("🔍 DRY RUN MODE: No changes will be made\n")

    # Fetch issues
    issues = fetch_jules_issues()

    if not issues:
        print("✅ No Jules issues found. Queue is clean!")
        return

    # Group by title
    issues_by_title = group_by_title(issues)

    # Close duplicates
    close_duplicates(issues_by_title, dry_run=dry_run)

    if dry_run:
        print("\n💡 Run without --dry-run to execute cleanup:")
        print("   python3 cleanup_duplicates.py")
    else:
        print("\n✅ Cleanup complete! Factory queue is now clean.")


if __name__ == "__main__":
    main()
