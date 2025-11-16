#!/usr/bin/env python3
"""
Post Bus v3 STATUS to GitHub Issue
===================================

Reads bus v3 STATUS message from stdin and posts it as a comment to GitHub issue.

Usage (in GitHub Actions):
    python post_status_to_issue.py << 'EOF'
    {"schema": "v3", "kind": "STATUS", ...}
    EOF

Environment Variables:
    GH_TOKEN: GitHub token for API access
    GITHUB_REPOSITORY: Repo in format "owner/repo"
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import requests
except ImportError:
    print("ERROR: requests module not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(2)


GITHUB_API = "https://api.github.com"
REPO_OWNER = os.getenv("GITHUB_REPOSITORY", "A-iCan/AiCan_2.0").split("/")[0]
REPO_NAME = os.getenv("GITHUB_REPOSITORY", "A-iCan/AiCan_2.0").split("/")[1]
REPO_FULL = f"{REPO_OWNER}/{REPO_NAME}"
GITHUB_TOKEN = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")


def extract_issue_number_from_pointers(pointers: Dict[str, str]) -> Optional[int]:
    """
    Extract issue number from pointers.

    Looks for:
    - pointers.issue: "https://github.com/{owner}/{repo}/issues/{number}"
    - Any pointer with /issues/ in URL
    """
    # Check 'issue' pointer first
    issue_url = pointers.get("issue", "")
    if issue_url:
        match = re.search(r'/issues/(\d+)', issue_url)
        if match:
            return int(match.group(1))

    # Check all pointers for issue URLs
    for key, url in pointers.items():
        if "/issues/" in url:
            match = re.search(r'/issues/(\d+)', url)
            if match:
                return int(match.group(1))

    return None


def build_status_comment(payload: Dict[str, Any]) -> str:
    """
    Build markdown comment from STATUS payload.

    Format:
    ```jsonc
    {
      "schema": "v3",
      ...full payload...
    }
    ```
    """
    kind = payload.get("kind", "STATUS")
    from_agent = payload.get("from", "UNKNOWN")
    summary = payload.get("summary", "No summary provided")
    body = payload.get("body", "")
    priority = payload.get("priority", "P2")
    correlation_id = payload.get("correlation_id", "unknown")
    ts = payload.get("ts", "")

    # Build human-readable section
    comment = f"## {kind} from {from_agent}\n\n"
    comment += f"**Priority:** {priority}  \n"
    comment += f"**Correlation ID:** `{correlation_id}`  \n"
    comment += f"**Timestamp:** {ts}\n\n"
    comment += f"### Summary\n\n{summary}\n\n"

    if body:
        comment += f"### Details\n\n{body}\n\n"

    # Add status info if present
    status = payload.get("status", {})
    if status:
        comment += "### Status\n\n"
        comment += f"- **State:** {status.get('state', 'unknown')}\n"

        directives_processed = status.get("directives_processed", [])
        if directives_processed:
            comment += f"- **Directives Processed:** {len(directives_processed)}\n"
            for d in directives_processed[:5]:  # Show first 5
                comment += f"  - `{d}`\n"

        errors = status.get("errors", [])
        if errors:
            comment += f"- **Errors:** {len(errors)}\n"
            for e in errors[:5]:
                comment += f"  - ❌ {e}\n"

        warnings = status.get("warnings", [])
        if warnings:
            comment += f"- **Warnings:** {len(warnings)}\n"
            for w in warnings[:3]:
                comment += f"  - ⚠️ {w}\n"

        comment += "\n"

    # Add fenced JSON block (machine-readable)
    comment += "### Machine-Readable Payload\n\n"
    comment += "```jsonc\n"
    comment += json.dumps(payload, indent=2)
    comment += "\n```\n"

    # Add footer
    comment += "\n---\n"
    comment += "*Posted by coordination-dispatch workflow*\n"

    return comment


def post_comment_to_issue(issue_number: int, comment_body: str) -> bool:
    """
    Post comment to GitHub issue using GitHub API.

    Returns:
        True if successful, False otherwise
    """
    if not GITHUB_TOKEN:
        print("ERROR: GH_TOKEN or GITHUB_TOKEN environment variable required", file=sys.stderr)
        return False

    url = f"{GITHUB_API}/repos/{REPO_FULL}/issues/{issue_number}/comments"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    payload = {"body": comment_body}

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()

        print(f"POSTED_TO_ISSUE: #{issue_number}", file=sys.stderr)
        print(f"  Comment URL: {resp.json().get('html_url')}", file=sys.stderr)
        return True

    except requests.RequestException as e:
        print(f"ERROR: Failed to post comment: {e}", file=sys.stderr)
        if hasattr(e, 'response') and e.response:
            print(f"  Response: {e.response.text}", file=sys.stderr)
        return False


def main():
    """Main entry point."""
    # Read payload from stdin
    try:
        payload_str = sys.stdin.read().strip()
        if not payload_str:
            print("ERROR: No input received on stdin", file=sys.stderr)
            sys.exit(2)

        payload = json.loads(payload_str)
    except json.JSONDecodeError as e:
        print(f"JSON_DECODE_ERROR: {e}", file=sys.stderr)
        sys.exit(2)

    # Extract issue number from pointers
    pointers = payload.get("pointers", {})
    issue_number = extract_issue_number_from_pointers(pointers)

    if not issue_number:
        print("WARNING: No issue number found in pointers, skipping GitHub comment", file=sys.stderr)
        print(f"  Pointers: {list(pointers.keys())}", file=sys.stderr)
        # Not an error - some messages may not target an issue
        sys.exit(0)

    # Build comment
    comment_body = build_status_comment(payload)

    # Post to issue
    success = post_comment_to_issue(issue_number, comment_body)

    if success:
        print(f"result=success")
        print(f"issue_number={issue_number}")
        sys.exit(0)
    else:
        print(f"result=failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
