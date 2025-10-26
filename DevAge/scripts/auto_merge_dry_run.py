#!/usr/bin/env python3
"""
Safe dry-run helper for auto-merge: lists open PRs and evaluates whether
they would be auto-merged according to aican/policies/autonomy_policy.
This helper does NOT perform merges. It uses the repository's default token
(context) for read-only listing (actions runner exposes GITHUB_TOKEN).
"""
import os, sys, requests, json
from typing import List, Dict, Any

GITHUB_API = "https://api.github.com"
REPO = os.environ.get("TARGET_REPO") or os.environ.get("GITHUB_REPOSITORY")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GITHUB_APP_TOKEN") or ""

HEADERS = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github+json"}

try:
    from aican.policies.autonomy_policy import is_safe_for_automerge
except Exception:
    is_safe_for_automerge = None

def list_open_prs() -> List[Dict[str, Any]]:
    url = f"{GITHUB_API}/repos/{REPO}/pulls?state=open&per_page=100"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()

def get_pr_files(pr_number: int) -> List[str]:
    files = []
    page = 1
    while True:
        url = f"{GITHUB_API}/repos/{REPO}/pulls/{pr_number}/files?page={page}&per_page=100"
        r = requests.get(url, headers=HEADERS, timeout=20); r.raise_for_status()
        j = r.json()
        if not j:
            break
        files.extend([f["filename"] for f in j])
        if len(j) < 100:
            break
        page += 1
    return files

def extract_agent_meta(pr: Dict[str, Any]) -> Dict[str, Any]:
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

def main():
    prs = list_open_prs()
    if not prs:
        print("No open PRs.")
        return
    print(f"Found {len(prs)} open PR(s). Evaluating (dry-run):\n")
    for pr in prs:
        pr_num = pr["number"]
        author = pr.get("user", {}).get("login")
        print(f"- PR #{pr_num} by {author}: {pr.get('title')}")
        files = get_pr_files(pr_num)
        meta = extract_agent_meta(pr)
        print(f"  changed files: {files}")
        print(f"  agent_meta: {meta}")
        if is_safe_for_automerge:
            ok = is_safe_for_automerge(files, meta)
            print(f"  policy: is_safe_for_automerge -> {ok}")
        else:
            print("  policy module not available in runtime; skipping policy check.")
        print()

if __name__ == '__main__':
    main()
