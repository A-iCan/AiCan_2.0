#!/usr/bin/env python3
"""
Robust Issue Closer
Wraps gh issue close with API verification
Prevents false-positive exit codes from gh CLI
"""
import os
import sys
import subprocess
import requests
import time

REPO_OWNER = "A-iCan"
REPO_NAME = "AiCan_2.0"

def verify_issue_closed(issue_number, token, max_retries=3, retry_delay=2):
    """Verify issue is closed via GitHub API"""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues/{issue_number}"
    
    for attempt in range(max_retries):
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            state = data.get("state", "unknown")
            if state == "closed":
                return True
            elif state == "open":
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                return False
            else:
                print(f"WARNING: Issue #{issue_number} has unexpected state: {state}", file=sys.stderr)
                return False
        else:
            print(f"ERROR: API request failed with status {response.status_code}", file=sys.stderr)
            return False
    
    return False

def robust_close_issue(issue_number):
    """Close issue and verify via API"""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("ERROR: GITHUB_TOKEN or GH_TOKEN environment variable not set", file=sys.stderr)
        return 1
    
    # Step 1: Execute gh issue close
    print(f"Closing issue #{issue_number}...", file=sys.stderr)
    result = subprocess.run(
        ["gh", "issue", "close", str(issue_number), "--repo", f"{REPO_OWNER}/{REPO_NAME}"],
        capture_output=True,
        text=True
    )
    
    # Step 2: Verify via API (regardless of gh CLI exit code)
    print(f"Verifying issue #{issue_number} is closed via API...", file=sys.stderr)
    is_closed = verify_issue_closed(issue_number, token)
    
    if is_closed:
        print(f"SUCCESS: Issue #{issue_number} confirmed closed via API", file=sys.stderr)
        return 0
    else:
        print(f"FAILURE: Issue #{issue_number} is NOT closed (gh CLI may have reported false success)", file=sys.stderr)
        return 1

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: robust_issue_close.py <issue_number>", file=sys.stderr)
        sys.exit(1)
    
    try:
        issue_number = int(sys.argv[1])
        exit_code = robust_close_issue(issue_number)
        sys.exit(exit_code)
    except ValueError:
        print(f"ERROR: Invalid issue number: {sys.argv[1]}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
