#!/usr/bin/env python3
"""
Auto-merge dry-run helper - HARMONIZED with canary_test.py
- Lists PRs and evaluates them using SAME criteria as canary
- Canary criteria: AGENT_META + non-WIP + docs-only paths + labels
- Writes auto_merge_results.json for artifact upload
- SOP: v17.2
"""
import argparse
import json
import os
import sys
import time

import requests


def get_headers(token):
    return {"Accept": "application/vnd.github+json", "Authorization": f"token {token}"}


def list_prs(repo, token, include_closed=False):
    prs = []
    url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100"
    while url:
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        prs.extend(r.json())
        url = r.links.get("next", {}).get("url")

    if len(prs) == 0 and include_closed:
        print("No open PRs. Fetching recent closed PRs for SVC validation...")
        r = requests.get(
            f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=20&sort=updated&direction=desc",
            headers=get_headers(token),
        )
        r.raise_for_status()
        prs = r.json()[:20]
    return prs


def fetch_pr_files(repo, pr_number, token):
    """Fetch all files changed in a PR"""
    files = []
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files?per_page=100"
    while url:
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        files.extend(r.json())
        url = r.links.get("next", {}).get("url")
    return [f.get("filename") for f in files]


def has_agent_meta(pr):
    """Check for AGENT_META block in PR body"""
    body = pr.get("body") or ""
    return "<!--AGENT_META" in body and "-->" in body


def is_wip(pr):
    """Check if PR is WIP or draft"""
    title = (pr.get("title") or "").strip().lower()
    labels = [l.get("name", "").lower() for l in pr.get("labels", [])]
    return (
        title.startswith("[wip]") or "wip" in labels or "draft" in labels or pr.get("draft", False)
    )


def all_files_in_docs(files):
    """Check if ALL files are within docs/ directory (canary safe zone)"""
    if not files:
        return False
    return all(f.startswith("docs/") or f.startswith("DevAge/docs/") for f in files)


def evaluate_pr(pr, repo, token):
    """Evaluate PR using SAME criteria as canary_test.py"""
    pr_num = pr["number"]
    title = pr.get("title", "")

    # Check all criteria (matching canary_test.py)
    has_meta = has_agent_meta(pr)
    wip = is_wip(pr)

    try:
        files = fetch_pr_files(repo, pr_num, token)
    except Exception as e:
        return {
            "pr_number": pr_num,
            "title": title,
            "author": pr.get("user", {}).get("login"),
            "decision": "ERROR",
            "reason": f"Failed to fetch files: {str(e)[:60]}",
        }

    docs_only = all_files_in_docs(files)

    # Decision: eligible only if ALL criteria met
    eligible = has_meta and not wip and docs_only

    reasons = []
    if not has_meta:
        reasons.append("Missing AGENT_META")
    if wip:
        reasons.append("WIP/Draft PR")
    if not docs_only:
        unsafe_files = [
            f for f in files if not f.startswith("docs/") and not f.startswith("DevAge/docs/")
        ]
        reasons.append(f"Non-docs files: {unsafe_files[:3]}")

    return {
        "pr_number": pr_num,
        "title": title,
        "author": pr.get("user", {}).get("login"),
        "decision": "PASS" if eligible else "REJECT",
        "reason": " | ".join(reasons) if reasons else "All criteria met",
        "has_agent_meta": has_meta,
        "is_wip": wip,
        "docs_only": docs_only,
        "files_count": len(files),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    p.add_argument("--out", default="auto_merge_results.json")
    p.add_argument("--include-closed", action="store_true", default=True)
    args = p.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not args.repo or not token:
        print("ERROR: GITHUB_REPOSITORY and GITHUB_TOKEN required", file=sys.stderr)
        sys.exit(2)

    print(f"Dry-run evaluation for {args.repo}...")
    print("Using HARMONIZED criteria (matching canary_test.py):")
    print("  ✓ AGENT_META present in PR body")
    print("  ✓ NOT a WIP/Draft PR")
    print("  ✓ ALL files in /docs directory (safe zone)")
    print("")

    prs = list_prs(args.repo, token, include_closed=args.include_closed)
    print(f"Found {len(prs)} PR(s) to evaluate")

    results = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sop": "v17.2",
        "criteria": ["has_agent_meta", "not_wip", "docs_only"],
        "evaluated_count": len(prs),
        "results": [evaluate_pr(pr, args.repo, token) for pr in prs],
    }

    passed = sum(1 for r in results["results"] if r["decision"] == "PASS")
    failed = sum(1 for r in results["results"] if r["decision"] == "REJECT")
    errors = sum(1 for r in results["results"] if r["decision"] == "ERROR")

    results["summary"] = {
        "passed_count": passed,
        "rejected_count": failed,
        "error_count": errors,
        "evaluated_count": len(prs),
        "note": "HARMONIZED - now matches canary_test.py logic",
    }

    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)

    print(
        f"Wrote {args.out}: evaluated={len(prs)} passed={passed} rejected={failed} errors={errors}"
    )
    print("✅ Dry-run now uses same criteria as canary_test.py (harmonized)")
    sys.exit(0)


if __name__ == "__main__":
    main()
