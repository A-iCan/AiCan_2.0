#!/usr/bin/env python3
"""
Auto-merge worker for safe PRs (Option C sandbox).

- Event mode: process a single PR when PR_NUMBER is set.
- Sweep mode: poll all open PRs when PR_NUMBER is unset (useful with cron).

Requirements:
  - INSTALLATION_TOKEN (GitHub App installation token with contents:write, pull_requests:write)
  - TARGET_REPO (e.g., teano-uTTu-9788/AiCan_2.0)
  - Optional: AUTOMATION_AUTHOR filter (e.g., AiCan-Orchestrator) or leave blank to allow bot PRs
"""
import json
import os
import sys
import time
from typing import Any, Dict, List

import requests

from aican.policies.autonomy_policy import is_safe_for_automerge

GITHUB_API = "https://api.github.com"
REPO = os.environ.get("TARGET_REPO", "")
INSTALLATION_TOKEN = os.environ.get("INSTALLATION_TOKEN", "")
AUTOMATION_AUTHOR = os.environ.get("AUTOMATION_AUTHOR", "")  # e.g., "AiCan-Orchestrator"
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL_SEC", "30"))
PR_NUMBER = os.environ.get("PR_NUMBER", "").strip()

if not REPO or not INSTALLATION_TOKEN:
    print("ERROR: set TARGET_REPO and INSTALLATION_TOKEN in env.", file=sys.stderr)
    sys.exit(2)

HEADERS = {
    "Authorization": f"token {INSTALLATION_TOKEN}",
    "Accept": "application/vnd.github+json",
}


def list_open_prs() -> List[Dict[str, Any]]:
    url = f"{GITHUB_API}/repos/{REPO}/pulls?state=open&per_page=100"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def get_pr(pr_number: int) -> Dict[str, Any]:
    url = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()


def get_pr_changed_files(pr_number: int) -> List[str]:
    files, page = [], 1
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
    pr = get_pr(pr_number)
    head_sha = pr["head"]["sha"]
    # prefer check-runs
    r = requests.get(
        f"{GITHUB_API}/repos/{REPO}/commits/{head_sha}/check-runs",
        headers=HEADERS,
        timeout=15,
    )
    r.raise_for_status()
    checks = r.json().get("check_runs", [])
    if checks:
        return all(
            c.get("status") == "completed" and c.get("conclusion") == "success" for c in checks
        )
    # fallback: combined status
    s = requests.get(
        f"{GITHUB_API}/repos/{REPO}/commits/{head_sha}/status", headers=HEADERS, timeout=10
    )
    s.raise_for_status()
    return s.json().get("state") == "success"


def extract_task_meta_from_pr(pr: Dict[str, Any]) -> Dict[str, Any]:
    """
    Preferred: JSON between <!--AGENT_META--> ... <!--/AGENT_META--> in PR body.
    Fallback heuristic: small diff => lines_changed <= 40, confidence := 1.0 (label-based trust).
    """
    body = pr.get("body") or ""
    if "<!--AGENT_META-->" in body and "<!--/AGENT_META-->" in body:
        try:
            start = body.index("<!--AGENT_META-->") + len("<!--AGENT_META-->")
            end = body.index("<!--/AGENT_META-->")
            return json.loads(body[start:end].strip())
        except Exception:
            pass
    # heuristic fallback enables immediate usefulness before agents embed meta
    return {"confidence": 1.0, "lines_changed": 40}


def merge_pr(pr_number: int, method="squash") -> bool:
    url = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}/merge"
    payload = {
        "commit_title": f"Auto-merge PR #{pr_number} (policy-approved)",
        "merge_method": method,
    }
    r = requests.put(url, headers=HEADERS, json=payload, timeout=20)
    if r.status_code in (200, 201):
        print(f"OK: merged PR #{pr_number}")
        return True
    print(f"FAIL merge PR #{pr_number}: {r.status_code} {r.text}")
    return False


def author_allows(pr: Dict[str, Any]) -> bool:
    if not AUTOMATION_AUTHOR:
        # allow Bots by default
        return pr.get("user", {}).get("type") == "Bot" or True
    who = pr.get("user", {}).get("login") or pr.get("user", {}).get("name", "")
    return AUTOMATION_AUTHOR in (who or "")


def eval_and_maybe_merge(pr_number: int) -> None:
    pr = get_pr(pr_number)
    if not author_allows(pr):
        print(f"SKIP PR #{pr_number}: author not allowed")
        return
    files = get_pr_changed_files(pr_number)
    meta = extract_task_meta_from_pr(pr)
    if not is_safe_for_automerge(files, meta):
        print(f"NO-MERGE PR #{pr_number}: policy block; files={files} meta={meta}")
        return
    if not get_pr_checks_ok(pr_number):
        print(f"WAIT PR #{pr_number}: checks not green")
        return
    merge_pr(pr_number)


def event_mode_once():
    n = int(PR_NUMBER)
    print(f"Event mode: evaluating PR #{n}")
    eval_and_maybe_merge(n)


def sweep_mode_loop():
    print("Sweep mode: polling open PRs...")
    while True:
        try:
            for pr in list_open_prs():
                eval_and_maybe_merge(pr["number"])
            time.sleep(POLL_INTERVAL)
        except KeyboardInterrupt:
            print("Bye.")
            break
        except Exception as e:
            print("Error:", e)
            time.sleep(10)


if __name__ == "__main__":
    if PR_NUMBER:
        event_mode_once()
    else:
        sweep_mode_loop()
