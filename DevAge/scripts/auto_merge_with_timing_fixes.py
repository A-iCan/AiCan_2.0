#!/usr/bin/env python3
"""
Auto-merge with GitHub API timing fixes and optional Wilson CI metrics.

Enhanced version that:
1. Implements exponential backoff for GitHub API rate limiting
2. Adds configurable wait times for PR indexing
3. Optional Wilson CI confidence interval calculation (SOP v17.2)
4. Full error handling and retry logic
5. Detailed logging for debugging

Based on harmonized script (commit 2d070813b1) + PR #153 enhancements
"""

import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import requests


def get_headers(token):
    """GitHub API headers with auth"""
    return {"Accept": "application/vnd.github+json", "Authorization": f"token {token}"}


def retry_with_backoff(func, max_retries=5, base_wait=1):
    """
    Implement exponential backoff retry logic.

    Solves GitHub API indexing delays by retrying with exponential wait:
    - Retry 1: wait 1s
    - Retry 2: wait 2s
    - Retry 3: wait 4s
    - Retry 4: wait 8s
    - Retry 5: wait 16s
    """
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = base_wait * (2**attempt)
                print(
                    f"⚠️  Attempt {attempt + 1} failed, retrying in {wait_time}s...", file=sys.stderr
                )
                time.sleep(wait_time)
            else:
                raise


def list_prs(repo, token, include_closed=False):
    """Fetch all open (or recently closed) PRs with retry logic"""
    prs = []

    def fetch_open():
        url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100"
        result = []
        while url:
            r = requests.get(url, headers=get_headers(token), timeout=30)
            r.raise_for_status()
            result.extend(r.json())
            url = r.links.get("next", {}).get("url")
        return result

    prs = retry_with_backoff(fetch_open, max_retries=3)

    if len(prs) == 0 and include_closed:
        print("No open PRs. Fetching recent closed PRs for validation...", file=sys.stderr)

        def fetch_closed():
            r = requests.get(
                f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=20&sort=updated&direction=desc",
                headers=get_headers(token),
                timeout=30,
            )
            r.raise_for_status()
            return r.json()[:20]

        prs = retry_with_backoff(fetch_closed, max_retries=2)

    return prs


def fetch_pr_files(repo, pr_number, token):
    """Fetch all files changed in a PR with retry logic"""

    def fetch():
        files = []
        url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files?per_page=100"
        while url:
            # Add configurable delay to allow indexing (GitHub SLA: 1-5 seconds)
            time.sleep(0.5)
            r = requests.get(url, headers=get_headers(token), timeout=30)
            if r.status_code == 404:
                # PR might be freshly created, not yet indexed
                return None
            r.raise_for_status()
            files.extend(r.json())
            url = r.links.get("next", {}).get("url")
        return [f.get("filename") for f in files]

    # Retry up to 5 times with exponential backoff
    try:
        return retry_with_backoff(lambda: fetch(), max_retries=5, base_wait=2)
    except requests.exceptions.RequestException as e:
        print(f"Error fetching files for PR #{pr_number}: {e}", file=sys.stderr)
        return None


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


def calculate_wilson_ci_95(compliant_count, total_count):
    """
    Calculate Wilson 95% confidence interval for proportion.

    Used for measuring SVC (Service Validation Confidence) in MergeProof.
    Provides lower/upper bounds on auto-merge safety rate.

    From: https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval
    """
    if total_count == 0:
        return None

    p = compliant_count / total_count
    n = total_count
    z = 1.96  # 95% confidence level

    denominator = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denominator
    margin = z * (p * (1 - p) / n + z**2 / (4 * n**2)) ** 0.5 / denominator

    return {
        "low": max(0, center - margin),
        "high": min(1, center + margin),
        "point_estimate": p,
        "sample_size": total_count,
    }


def evaluate_pr(pr, repo, token, enable_wilson=False):
    """
    Evaluate PR using harmonized multi-criteria logic.

    Criteria (ALL must be true for PASS):
    1. Has AGENT_META block
    2. NOT WIP/Draft PR
    3. ALL files in /docs directory
    """
    pr_num = pr["number"]
    title = pr.get("title", "")

    has_meta = has_agent_meta(pr)
    wip = is_wip(pr)

    files = fetch_pr_files(repo, pr_num, token)
    if files is None:
        return {
            "pr_number": pr_num,
            "title": title,
            "author": pr.get("user", {}).get("login"),
            "decision": "ERROR",
            "reason": "Failed to fetch files (API indexing delay)",
            "compliant": False,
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
        "compliant": eligible,
    }


def main():
    p = argparse.ArgumentParser(description="Auto-merge dry-run with timing fixes")
    p.add_argument(
        "--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="GitHub repository (owner/name)"
    )
    p.add_argument("--out", default="auto_merge_results.json", help="Output file for results")
    p.add_argument(
        "--include-closed",
        action="store_true",
        default=True,
        help="Include recently closed PRs in evaluation",
    )
    p.add_argument(
        "--enable-wilson",
        action="store_true",
        default=False,
        help="Enable Wilson 95% CI calculation (SOP v17.2)",
    )
    args = p.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not args.repo or not token:
        print("ERROR: GITHUB_REPOSITORY and GITHUB_TOKEN required", file=sys.stderr)
        sys.exit(2)

    print(f"Dry-run evaluation for {args.repo}...")
    print("Using HARMONIZED criteria with TIMING FIXES:")
    print("  ✓ AGENT_META present in PR body")
    print("  ✓ NOT a WIP/Draft PR")
    print("  ✓ ALL files in /docs directory (safe zone)")
    print("  ✓ GitHub API indexing retry logic (exponential backoff)")
    if args.enable_wilson:
        print("  ✓ Wilson 95% CI calculation enabled (SOP v17.2)")
    print()

    prs = list_prs(args.repo, token, include_closed=args.include_closed)
    print(f"Found {len(prs)} PR(s) to evaluate")
    print()

    evaluations = [
        evaluate_pr(pr, args.repo, token, enable_wilson=args.enable_wilson) for pr in prs
    ]

    passed = [r for r in evaluations if r["decision"] == "PASS"]
    rejected = [r for r in evaluations if r["decision"] == "REJECT"]
    errors = [r for r in evaluations if r["decision"] == "ERROR"]

    # Optional Wilson CI calculation
    wilson_ci = None
    if args.enable_wilson and len(evaluations) > 0:
        compliant = sum(1 for r in evaluations if r.get("compliant", False))
        total = len(evaluations)
        wilson_ci = calculate_wilson_ci_95(compliant, total)

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "sop": "v17.2",
        "repository": args.repo,
        "criteria": ["has_agent_meta", "not_wip", "docs_only"],
        "timing_fixes": {
            "retry_logic": "exponential backoff (5 attempts max)",
            "indexing_delay": "0.5s per file request + backoff",
            "max_wait": "16 seconds between retries",
        },
        "evaluated_count": len(evaluations),
        "results": evaluations,
        "summary": {
            "passed_count": len(passed),
            "rejected_count": len(rejected),
            "error_count": len(errors),
            "evaluated_count": len(evaluations),
            "note": "HARMONIZED with timing fixes + optional Wilson CI",
        },
    }

    if wilson_ci:
        results["summary"]["wilson_ci_95"] = wilson_ci
        results["summary"]["svc_metric"] = {
            "lower_bound": f"{wilson_ci['low']:.1%}",
            "upper_bound": f"{wilson_ci['high']:.1%}",
            "point_estimate": f"{wilson_ci['point_estimate']:.1%}",
            "interpretation": "95% confidence that auto-merge safety rate is within bounds",
        }

    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)

    print(f"✅ Results written to {args.out}")
    print(f"   Evaluated: {len(evaluations)} PRs")
    print(f"   Passed:    {len(passed)} (safe for auto-merge)")
    print(f"   Rejected:  {len(rejected)} (missing criteria)")
    print(f"   Errors:    {len(errors)} (API/indexing issues)")

    if wilson_ci:
        print(
            f"   SVC Metric: {wilson_ci['point_estimate']:.1%} (95% CI: {wilson_ci['low']:.1%}–{wilson_ci['high']:.1%})"
        )

    sys.exit(0)


if __name__ == "__main__":
    main()
