#!/usr/bin/env python3
"""
GitHub Issue De-duplication Script
P0 Factory Cleanup: Remove duplicate issues to unblock Jules Bot

This script finds all open issues with the 'jules:auto' label,
groups them by title, and closes duplicates, keeping only the oldest (original) issue.

Usage:
    python3 cleanup_duplicates.py --repo A-iCan/AiCan_2.0 [--run]
    
    --dry-run (default): Log actions without executing
    --run: Actually close duplicate issues
"""
import os
import sys
import argparse
from datetime import datetime
from typing import List, Dict
from github import Github
from github.Issue import Issue


def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description="Clean up duplicate GitHub issues with 'jules:auto' label",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Dry run (default - safe, only logs)
    python3 cleanup_duplicates.py --repo A-iCan/AiCan_2.0
    
    # Actually close duplicates (use with caution)
    python3 cleanup_duplicates.py --repo A-iCan/AiCan_2.0 --run
        """
    )
    
    parser.add_argument(
        '--repo',
        type=str,
        default='A-iCan/AiCan_2.0',
        help='GitHub repository in format OWNER/REPO (default: A-iCan/AiCan_2.0)'
    )
    
    parser.add_argument(
        '--run',
        action='store_true',
        help='Actually close duplicate issues (default: dry-run mode)'
    )
    
    args = parser.parse_args()
    
    # Get GitHub token from environment
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not token:
        print("ERROR: GITHUB_TOKEN or GH_TOKEN environment variable not set", file=sys.stderr)
        print("Please set it before running this script:", file=sys.stderr)
        print("  export GITHUB_TOKEN='your_token_here'", file=sys.stderr)
        sys.exit(1)
    
    # Determine mode
    is_dry_run = not args.run
    mode_str = "DRY RUN" if is_dry_run else "LIVE RUN"
    
    print("=" * 80)
    print(f"GitHub Issue De-duplication Script")
    print(f"Mode: {mode_str}")
    print(f"Repository: {args.repo}")
    print("=" * 80)
    print()
    
    try:
        # Authenticate
        print(f"Authenticating to GitHub...")
        g = Github(token)
        
        # Get repository
        print(f"Accessing repository: {args.repo}")
        repo = g.get_repo(args.repo)
        print(f"✓ Repository found: {repo.full_name}")
        print()
        
        # Fetch issues
        print(f"Fetching all open issues with label 'jules:auto' from {args.repo}...")
        issues = repo.get_issues(state='open', labels=['jules:auto'])
        
        # Convert to list and count
        issues_list = list(issues)
        print(f"✓ Found {len(issues_list)} open issues with 'jules:auto' label")
        print()
        
        # Group issues by title
        print("Grouping issues by title...")
        issues_by_title: Dict[str, List[Issue]] = {}
        
        for issue in issues_list:
            title = issue.title.strip()
            if title not in issues_by_title:
                issues_by_title[title] = []
            issues_by_title[title].append(issue)
        
        print(f"✓ Found {len(issues_by_title)} unique issue titles")
        print()
        
        # Process duplicates
        total_kept = 0
        total_closed = 0
        
        print("=" * 80)
        print("Processing duplicate groups...")
        print("=" * 80)
        print()
        
        for title, group in sorted(issues_by_title.items()):
            if len(group) == 1:
                # Single issue, no duplicates
                total_kept += 1
                continue
            
            # Found duplicates
            print(f"Found duplicate group for: \"{title}\" ({len(group)} issues)")
            
            # Sort by creation date (oldest first)
            group_sorted = sorted(group, key=lambda i: i.created_at)
            original = group_sorted[0]
            duplicates = group_sorted[1:]
            
            print(f"  -> Keeping original: #{original.number} (created {original.created_at.strftime('%Y-%m-%d %H:%M:%S')})")
            total_kept += 1
            
            # Process duplicates
            for duplicate in duplicates:
                if is_dry_run:
                    print(f"  -> [DRY RUN] Would close duplicate: #{duplicate.number} (created {duplicate.created_at.strftime('%Y-%m-%d %H:%M:%S')})")
                else:
                    print(f"  -> Closing duplicate: #{duplicate.number} (created {duplicate.created_at.strftime('%Y-%m-%d %H:%M:%S')})")
                    
                    try:
                        # Add comment referencing original
                        comment_body = f"Closing as a duplicate of #{original.number}.\n\nOriginal issue: {original.html_url}"
                        duplicate.create_comment(comment_body)
                        
                        # Close the issue
                        duplicate.edit(state='closed')
                        total_closed += 1
                        print(f"     ✓ Closed successfully")
                    except Exception as e:
                        print(f"     ✗ Error closing issue #{duplicate.number}: {e}", file=sys.stderr)
            
            print()
        
        # Final summary
        print("=" * 80)
        print("--- Cleanup Complete ---")
        print("=" * 80)
        print(f"Total issues kept: {total_kept}")
        print(f"Total duplicates closed: {total_closed}")
        print(f"Mode: {mode_str}")
        print()
        
        if is_dry_run:
            print("NOTE: This was a DRY RUN. No issues were actually closed.")
            print("To actually close duplicates, run with --run flag:")
            print(f"  python3 cleanup_duplicates.py --repo {args.repo} --run")
        else:
            print("✓ Duplicate issues have been closed.")
        
        return 0
        
    except Exception as e:
        print(f"\nERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

