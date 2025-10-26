#!/usr/bin/env python3
"""
Auto-merge dry-run helper
- Lists open PRs, inspects changed files and PR body, and emits auto_merge_results.json
- Decision heuristic:
    * If PR body contains "AGENT_META" (case-insensitive) => PASS
    * Otherwise => REJECT (dry-run conservative default)
- Writes auto_merge_results.json in the current working directory for Actions to upload.
Requires:
- GITHUB_REPOSITORY environment variable (owner/repo) or --repo argument
- GITHUB_TOKEN env in workflow (Actions provides one)
"""
import os
import sys
import requests
import json
import argparse
import time

def get_headers(token):
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"token {token}"
    }

def list_open_prs(repo, token, include_closed=False):
    prs = []
    # If no open PRs, get recent closed ones for SVC computation
    state = "open"
    url = f"https://api.github.com/repos/{repo}/pulls?state={state}&per_page=100"
    while url:
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        batch = r.json()
        prs.extend(batch)
        # pagination
        url = None
        if "next" in r.links:
            url = r.links["next"]["url"]
    
    # If no open PRs found and include_closed, get recent closed PRs
    if len(prs) == 0 and include_closed:
        print("No open PRs found. Fetching recent closed PRs for SVC validation...")
        url = f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=30&sort=updated&direction=desc"
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        prs = r.json()[:20]  # Limit to last 20 closed PRs
    
    return prs

def list_pr_files(repo, pr_number, token):
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files?per_page=100"
    files = []
    while url:
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        files.extend(r.json())
        url = None
        if "next" in r.links:
            url = r.links["next"]["url"]
    return [f["filename"] for f in files]

def evaluate_pr(pr, files):
    body = (pr.get("body") or "") or ""
    agent_meta = "agent_meta" in body.lower() or "AGENT_META" in body
    decision = "PASS" if agent_meta else "REJECT"
    reason = "AGENT_META present" if agent_meta else "Missing AGENT_META; conservative reject in dry-run"
    return {
        "pr_number": pr["number"],
        "title": pr.get("title",""),
        "author": pr.get("user",{}).get("login"),
        "files_changed": files,
        "agent_meta": agent_meta,
        "decision": decision,
        "reason": reason
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="owner/repo")
    p.add_argument("--out", default="auto_merge_results.json", help="output filename")
    p.add_argument("--include-closed", action="store_true", default=True, help="Include closed PRs if no open ones")
    args = p.parse_args()
    repo = args.repo
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not repo or not token:
        print("ERROR: GITHUB_REPOSITORY (or --repo) and GITHUB_TOKEN must be set", file=sys.stderr)
        sys.exit(2)

    print(f"Listing PRs for {repo} ...")
    prs = list_open_prs(repo, token, include_closed=args.include_closed)
    print(f"Found {len(prs)} PR(s) to evaluate")

    results = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "evaluated_count": 0, "results": []}
    for pr in prs:
        num = pr["number"]
        try:
            files = list_pr_files(repo, num, token)
        except Exception as e:
            print(f"Warning: failed to list files for PR #{num}: {e}", file=sys.stderr)
            files = []
        res = evaluate_pr(pr, files)
        results["results"].append(res)
        results["evaluated_count"] += 1

    # compute summary
    passed = sum(1 for r in results["results"] if r["decision"] == "PASS")
    results["summary"] = {"passed_count": passed, "evaluated_count": results["evaluated_count"]}

    # write output
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"Wrote {args.out}: evaluated={results['evaluated_count']} passed={passed}")
    # exit 0 for workflow step success; workflow will upload the file after
    sys.exit(0)

if __name__ == "__main__":
    main()
