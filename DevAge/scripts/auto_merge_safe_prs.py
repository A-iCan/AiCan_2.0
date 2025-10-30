#!/usr/bin/env python3
"""
scripts/auto_merge_safe_prs.py

Auto-merge worker for safe PRs (sandbox mode).
- Polls GitHub for open PRs created by the AiCan automation (App or specific bot user)
- Evaluates changed file paths and agent metadata (via PR body JSON block)
- Ensures CI/checks are green
- Merges via installation token only when policy allows
- Use INSTALLATION_TOKEN env var (installation token) or mint one in a wrapper
"""
import json
import os
import sys
import time
from typing import Any, Dict, List

import requests

from aican.policies.autonomy_policy import is_safe_for_automerge

GITHUB_API = "https://api.github.com"
REPO = os.environ.get("TARGET_REPO", "teano-uTTu-9788/AiCan_2.0")
INSTALLATION_TOKEN = os.environ.get("INSTALLATION_TOKEN", "")
AUTOMATION_AUTHOR = os.environ.get("AUTOMATION_AUTHOR", "AiCan-Orchestrator")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL_SEC", "30"))

if not INSTALLATION_TOKEN:
    print("Set INSTALLATION_TOKEN environment variable (installation token). Exiting.")
    sys.exit(2)

HEADERS = {"Authorization": f"token {INSTALLATION_TOKEN}", "Accept": "application/vnd.github+json"}


def list_open_prs() -> List[Dict[str, Any]]:
    url = f"{GITHUB_API}/repos/{REPO}/pulls?state=open&per_page=100"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def get_pr_changed_files(pr_number: int) -> List[str]:
    files = []
    page = 1
    while True:
        url = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}/files?page={page}&per_page=100"
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        j = r.json()
        if not j:
            break
        files.extend([f["filename"] for f in j])
        if len(j) < 100:
            break
        page += 1
    return files


def get_pr_checks_ok(pr_number: int) -> bool:
    # check runs for head sha
    url_pr = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}"
    r = requests.get(url_pr, headers=HEADERS, timeout=10)
    r.raise_for_status()
    head_sha = r.json()["head"]["sha"]
    check_url = f"{GITHUB_API}/repos/{REPO}/commits/{head_sha}/check-runs"
    r2 = requests.get(check_url, headers=HEADERS, timeout=10)
    r2.raise_for_status()
    checks = r2.json().get("check_runs", [])
    if not checks:
        status_url = f"{GITHUB_API}/repos/{REPO}/commits/{head_sha}/status"
        rs = requests.get(status_url, headers=HEADERS, timeout=10)
        rs.raise_for_status()
        return rs.json().get("state") == "success"
    for c in checks:
        if c.get("status") != "completed" or c.get("conclusion") != "success":
            return False
    return True


def merge_pr(pr_number: int, merge_method="squash") -> bool:
    url = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}/merge"
    payload = {
        "commit_title": f"Auto-merge PR #{pr_number} (policy-approved)",
        "merge_method": merge_method,
    }
    r = requests.put(url, headers=HEADERS, json=payload, timeout=15)
    if r.status_code in (200, 201):
        print(f"PR #{pr_number} merged.")
        return True
    else:
        print(f"Merge failed for PR #{pr_number}: {r.status_code} {r.text}")
        return False


def extract_task_meta_from_pr(pr: Dict[str, Any]) -> Dict[str, Any]:
    body = pr.get("body") or ""
    if "<!--AGENT_META-->" in body and "<!--/AGENT_META-->" in body:
        try:
            start = body.index("<!--AGENT_META-->") + len("<!--AGENT_META-->")
            end = body.index("<!--/AGENT_META-->")
            jstr = body[start:end].strip()
            return json.loads(jstr)
        except Exception:
            pass
    return {"confidence": 0.0, "lines_changed": 0}


def main_loop():
    print("Starting auto-merge worker (sandbox mode)...")
    while True:
        try:
            prs = list_open_prs()
            for pr in prs:
                author = pr.get("user", {}).get("login") or pr.get("user", {}).get("name", "")
                if (
                    AUTOMATION_AUTHOR
                    and AUTOMATION_AUTHOR not in (author or "")
                    and pr.get("user", {}).get("type") != "Bot"
                ):
                    continue
                pr_number = pr["number"]
                print(f"Evaluating PR #{pr_number} by {author}")
                files = get_pr_changed_files(pr_number)
                task_meta = extract_task_meta_from_pr(pr)
                if not is_safe_for_automerge(files, task_meta):
                    print(
                        f"PR #{pr_number} NOT safe for auto-merge (policy). Files: {files}, meta: {task_meta}"
                    )
                    continue
                if not get_pr_checks_ok(pr_number):
                    print(f"PR #{pr_number} checks not green yet.")
                    continue
                merged = merge_pr(pr_number)
                if merged:
                    print(f"Auto-merged PR #{pr_number} successfully.")
            time.sleep(POLL_INTERVAL)
        except KeyboardInterrupt:
            print("Interrupted; exiting.")
            break
        except Exception as e:
            print("Error in auto-merge loop:", e)
            time.sleep(10)


if __name__ == "__main__":
    main_loop()
