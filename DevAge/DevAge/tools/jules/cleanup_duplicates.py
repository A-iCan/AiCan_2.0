#!/usr/bin/env python3
"""
Cleanup Duplicate Jules Issues
Removes duplicate issues from the GitHub queue, keeping the oldest issue
and closing all duplicates with a reference to the original.

This is a complex, high-stakes cleanup task requiring careful logic.
"""

import os
import sys
from datetime import datetime
from typing import Dict, List

try:
    import requests
except ImportError:
    print("ERROR: requests library not installed. Install with: pip install requests")
    sys.exit(1)

# Configuration
REPO_OWNER = "A-iCan"
REPO_NAME = "AiCan_2.0"
LABEL_FILTER = "jules:auto"  # Label used for Jules issues

def cleanup_duplicates():
    """Main cleanup function using GitHub REST API"""
    # Authenticate
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("ERROR: GITHUB_TOKEN or GH_TOKEN environment variable not set")
        print("Set it with: export GITHUB_TOKEN='ghp_...'")
        sys.exit(1)
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    
    print("=" * 80)
    print("Jules Issue Duplicate Cleanup")
    print("=" * 80)
    print(f"Repository: {REPO_OWNER}/{REPO_NAME}")
    print(f"Label filter: {LABEL_FILTER}")
    print()
    
    # Fetch all open issues with the Jules label
    print("Fetching open issues with label 'jules:auto'...")
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues"
    params = {"state": "open", "labels": LABEL_FILTER, "per_page": 100}
    
    all_issues = []
    page = 1
    while True:
        params["page"] = page
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        issues = response.json()
        if not issues:
            break
        all_issues.extend(issues)
        if len(issues) < 100:
            break
        page += 1
    
    print(f"Found {len(all_issues)} open issues with label '{LABEL_FILTER}'")
    
    # Group issues by title (normalized)
    issues_by_title: Dict[str, List] = {}
    
    for issue in all_issues:
        # Normalize title for comparison (remove leading/trailing whitespace)
        normalized_title = issue["title"].strip()
        
        if normalized_title not in issues_by_title:
            issues_by_title[normalized_title] = []
        
        issues_by_title[normalized_title].append(issue)
    
    print(f"Found {len(issues_by_title)} unique issue titles")
    print()
    
    # Find duplicates
    duplicates_found = 0
    duplicates_closed = 0
    
    for title, issue_list in issues_by_title.items():
        if len(issue_list) > 1:
            duplicates_found += len(issue_list) - 1
            
            # Sort by creation date (ascending - oldest first)
            issue_list.sort(key=lambda x: x["created_at"])
            
            # Keep the oldest (original)
            original_issue = issue_list[0]
            duplicates = issue_list[1:]
            
            print(f"Duplicate group: '{title}'")
            print(f"  ✓ Keeping original: #{original_issue['number']} (created: {original_issue['created_at']})")
            
            # Close duplicates
            for duplicate in duplicates:
                print(f"  ✗ Closing duplicate: #{duplicate['number']} (created: {duplicate['created_at']})")
                
                # Add comment to duplicate
                comment_body = f"Closing as a duplicate of #{original_issue['number']}.\n\n" \
                              f"Original issue: {original_issue['html_url']}"
                
                try:
                    # Post comment
                    comment_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues/{duplicate['number']}/comments"
                    requests.post(comment_url, headers=headers, json={"body": comment_body})
                    
                    # Close issue
                    patch_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues/{duplicate['number']}"
                    requests.patch(patch_url, headers=headers, json={"state": "closed"})
                    
                    duplicates_closed += 1
                    print(f"    ✓ Closed #{duplicate['number']}")
                except Exception as e:
                    print(f"    ✗ Error closing #{duplicate['number']}: {e}")
            
            print()
    
    print("=" * 80)
    print("Cleanup Summary")
    print("=" * 80)
    print(f"Total unique titles: {len(issues_by_title)}")
    print(f"Duplicate groups found: {sum(1 for issues in issues_by_title.values() if len(issues) > 1)}")
    print(f"Total duplicates found: {duplicates_found}")
    print(f"Duplicates closed: {duplicates_closed}")
    print()
    
    if duplicates_closed == duplicates_found:
        print("✅ Cleanup complete: All duplicates closed")
    else:
        print(f"⚠️ Cleanup incomplete: {duplicates_found - duplicates_closed} duplicates not closed")
    
    return duplicates_closed

if __name__ == "__main__":
    try:
        closed_count = cleanup_duplicates()
        sys.exit(0 if closed_count > 0 else 1)
    except KeyboardInterrupt:
        print("\n\nCleanup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

