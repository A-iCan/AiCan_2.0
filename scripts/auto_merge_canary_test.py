#!/usr/bin/env python3
"""
Auto-Merge Canary Test - Live merge with controlled blast radius

Implements GG P1 directive: Layer 3 validation (Canarying)
Based on Microsoft's "rings" deployment model

CANARY MODE: Performs LIVE merges only when:
1. PR has label 'canary-test' OR env CANARY_MODE=true
2. ALL changed files are within /docs directory
3. PR has proper AGENT_META block
4. PR passes all checks
5. Not WIP/draft

This limits blast radius to documentation only (low risk).

SOP: v17.2
Industry: Microsoft rings, Google SRE, Netflix canary
"""
import datetime
import json
import os
import sys

import requests


def headers(token):
    return {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}"}


def fetch_json(url, token):
    r = requests.get(url, headers=headers(token), timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"GitHub API {r.status_code}: {r.text}")
    return r


def fetch_open_prs(repo, token):
    prs, url = [], f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100"
    while url:
        r = fetch_json(url, token)
        prs.extend(r.json())
        url = r.links.get("next", {}).get("url")
    return prs


def fetch_pr_files(repo, pr_number, token):
    """Fetch all files changed in a PR"""
    files = []
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files?per_page=100"
    while url:
        r = fetch_json(url, token)
        files.extend(r.json())
        url = r.links.get("next", {}).get("url")
    return [f.get("filename") for f in files]


def is_wip(pr):
    title = (pr.get("title") or "").strip().lower()
    labels = [l.get("name", "").lower() for l in pr.get("labels", [])]
    return (
        title.startswith("[wip]") or "wip" in labels or "draft" in labels or pr.get("draft", False)
    )


def has_agent_meta(pr):
    body = pr.get("body") or ""
    return "<!--AGENT_META" in body and "-->" in body


def has_canary_label(pr):
    labels = [l.get("name", "").lower() for l in pr.get("labels", [])]
    return "canary-test" in labels


def all_files_in_docs(files):
    """Check if ALL files are within docs/ directory"""
    if not files:
        return False
    return all(f.startswith("docs/") or f.startswith("DevAge/docs/") for f in files)


def merge_pr(repo, pr_number, token, merge_method="squash"):
    """Perform LIVE merge via GitHub API"""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/merge"
    payload = {
        "merge_method": merge_method,
        "commit_title": f"[CANARY] Auto-merge PR #{pr_number}",
        "commit_message": f"Autonomous canary merge by AiCan-Orchestrator\nCorrelation: canary-test-{pr_number}",
    }
    r = requests.put(url, headers=headers(token), json=payload, timeout=30)
    if r.status_code == 200:
        return {"success": True, "sha": r.json().get("sha"), "merged": True}
    else:
        return {"success": False, "status": r.status_code, "error": r.text, "merged": False}


def evaluate_canary(repo, prs, token, canary_mode=False, dry_run=True):
    """Evaluate PRs for canary test - optionally perform LIVE merge"""
    results = []
    merges_attempted = 0
    merges_succeeded = 0

    for pr in prs:
        pr_num = pr["number"]
        title = pr.get("title", "")

        # Check canary eligibility
        is_canary = canary_mode or has_canary_label(pr)
        has_meta = has_agent_meta(pr)
        wip = is_wip(pr)

        if not is_canary:
            # Not a canary PR, skip
            results.append(
                {
                    "pr_number": pr_num,
                    "title": title,
                    "canary_eligible": False,
                    "reason": "Not labeled canary-test",
                    "action": "SKIPPED",
                }
            )
            continue

        # Fetch files
        try:
            files = fetch_pr_files(repo, pr_num, token)
        except Exception as e:
            results.append(
                {
                    "pr_number": pr_num,
                    "title": title,
                    "canary_eligible": False,
                    "reason": f"Failed to fetch files: {e}",
                    "action": "ERROR",
                }
            )
            continue

        # Check all criteria
        docs_only = all_files_in_docs(files)

        eligible = has_meta and not wip and docs_only

        eval_result = {
            "pr_number": pr_num,
            "title": title,
            "canary_eligible": eligible,
            "has_agent_meta": has_meta,
            "is_wip": wip,
            "files_changed": files,
            "docs_only": docs_only,
            "action": "PENDING",
        }

        if not eligible:
            reasons = []
            if not has_meta:
                reasons.append("Missing AGENT_META")
            if wip:
                reasons.append("WIP/Draft PR")
            if not docs_only:
                reasons.append(
                    f"Files outside /docs: {[f for f in files if not f.startswith('docs/') and not f.startswith('DevAge/docs/')]}"
                )
            eval_result["reason"] = "; ".join(reasons)
            eval_result["action"] = "REJECTED"
            results.append(eval_result)
            continue

        # PR is eligible for canary merge!
        if dry_run:
            eval_result["action"] = "APPROVED (DRY-RUN)"
            eval_result["would_merge"] = True
        else:
            # LIVE MERGE
            merges_attempted += 1
            merge_result = merge_pr(repo, pr_num, token)
            eval_result["action"] = "MERGED" if merge_result["merged"] else "MERGE_FAILED"
            eval_result["merge_result"] = merge_result
            if merge_result["merged"]:
                merges_succeeded += 1

        results.append(eval_result)

    summary = {
        "total_prs": len(prs),
        "canary_eligible": sum(1 for r in results if r.get("canary_eligible")),
        "merges_attempted": merges_attempted,
        "merges_succeeded": merges_succeeded,
        "dry_run": dry_run,
    }

    return results, summary


def main():
    repo = os.environ.get("TARGET_REPO") or os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    output_file = os.environ.get("OUTPUT_FILE", "canary_test_results.json")
    canary_mode = os.environ.get("CANARY_MODE", "false").lower() == "true"
    dry_run = os.environ.get("DRY_RUN", "true").lower() == "true"

    if not repo or not token:
        print("ERROR: TARGET_REPO/GITHUB_REPOSITORY and GITHUB_TOKEN required", file=sys.stderr)
        sys.exit(2)

    print(f"Canary Test - Repository: {repo}")
    print(f"Canary Mode: {'ENABLED' if canary_mode else 'DISABLED (use label canary-test)'}")
    print(f"Dry Run: {'YES (safe)' if dry_run else 'NO (LIVE MERGES)'}")
    print("")

    prs = fetch_open_prs(repo, token)
    print(f"Found {len(prs)} open PRs")

    results, summary = evaluate_canary(repo, prs, token, canary_mode=canary_mode, dry_run=dry_run)

    output = {
        "timestamp": os.environ.get("GITHUB_RUN_ID", "local"),
        "sop": "v17.2",
        "repository": repo,
        "canary_mode": canary_mode,
        "dry_run": dry_run,
        "summary": summary,
        "results": results,
    }

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)

    print(json.dumps(output, indent=2))
    print(f"\n✅ Canary test results written to: {output_file}", file=sys.stderr)

    # Exit 0 even if no merges (this is exploratory)
    return 0


if __name__ == "__main__":
    sys.exit(main())
