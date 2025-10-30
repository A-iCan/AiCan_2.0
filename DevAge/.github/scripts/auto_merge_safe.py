#!/usr/bin/env python3
"""
auto_merge_safe.py

Purpose:
- Enumerate candidate PRs in a repository, apply strict safety checks and produce an auditable auto_merge_results.json
- Dry-run mode (default) prints and records what WOULD be merged without performing merges
- When not in dry-run mode (NOT recommended without review), this script can call the merge endpoint

Usage:
  # dry-run (recommended)
  GITHUB_TOKEN=<token> python3 .github/scripts/auto_merge_safe.py --repo teano-uTTu-9788/AiCan_2.0 --dry-run

  # real run (requires careful review & appropriate token)
  GITHUB_TOKEN=<token> python3 .github/scripts/auto_merge_safe.py --repo teano-uTTu-9788/AiCan_2.0

Notes:
- Requires Python 3.8+
- No external libraries required (uses requests + stdlib)
- This script is conservative: default allowed path regexes are only .github/workflows/ and DevAge/bus/outbox/
"""

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

try:
    import requests
except Exception as e:
    print("Missing dependency 'requests'. Install with: pip install requests", file=sys.stderr)
    raise

# ---------- Configuration (tune as needed) ----------
ALLOWED_PATH_RE = [
    re.compile(r"^\.github\/workflows\/.+"),
    re.compile(r"^DevAge\/bus\/outbox\/.+"),
]
SAFE_TITLE_TOKENS = ["workflow", "chore(workflow)"]
AUTO_MERGE_LABEL = "auto-merge-safe"
NO_AUTO_MERGE_LABEL = "no-auto-merge"
DEFAULT_MERGE_METHOD = "squash"  # or "merge", "rebase"
PAGINATION_PER_PAGE = 50
API_BASE = "https://api.github.com"

# ---------- Logging ----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("auto_merge_safe")


# ---------- Helpers ----------
def gh_headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "auto-merge-safe-script/1.0",
    }


def api_get(url: str, token: str, params: dict = None, retries: int = 3, backoff: int = 1):
    for attempt in range(retries):
        r = requests.get(url, headers=gh_headers(token), params=params or {})
        if r.status_code == 200:
            return r.json(), r.headers
        else:
            logger.warning("GET %s returned %s: %s", url, r.status_code, r.text)
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"GET {url} failed after {retries} attempts")


def api_post(url: str, token: str, data: dict, retries: int = 3, backoff: int = 1):
    for attempt in range(retries):
        r = requests.post(url, headers=gh_headers(token), json=data)
        if r.status_code in (200, 201):
            return r.json()
        else:
            logger.warning("POST %s returned %s: %s", url, r.status_code, r.text)
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"POST {url} failed after {retries} attempts")


def api_patch(url: str, token: str, data: dict, retries: int = 3, backoff: int = 1):
    for attempt in range(retries):
        r = requests.patch(url, headers=gh_headers(token), json=data)
        if r.status_code in (200, 201):
            return r.json()
        else:
            logger.warning("PATCH %s returned %s: %s", url, r.status_code, r.text)
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"PATCH {url} failed after {retries} attempts")


# ---------- Core logic ----------
class AutoMergeSafe:
    def __init__(self, repo: str, token: str, dry_run: bool = True, verbose: bool = True):
        self.repo = repo
        self.token = token
        self.dry_run = dry_run
        self.verbose = verbose
        self.owner, self.name = repo.split("/", 1)
        self.run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.run_id = f"dry-{self.run_ts}" if dry_run else f"run-{self.run_ts}"
        self.results = {"run_id": self.run_id, "repo": repo, "ts": self.run_ts, "candidates": []}
        self.log_dir = ".github/workflow-logs"
        os.makedirs(self.log_dir, exist_ok=True)

    def list_open_prs(self) -> List[Dict[str, Any]]:
        prs = []
        page = 1
        while True:
            url = f"{API_BASE}/repos/{self.owner}/{self.name}/pulls"
            params = {"state": "open", "per_page": PAGINATION_PER_PAGE, "page": page}
            data, headers = api_get(url, self.token, params=params)
            if not data:
                break
            prs.extend(data)
            if "link" in headers and 'rel="next"' in headers["link"]:
                page += 1
                continue
            break
        logger.info("Found %d open PRs", len(prs))
        return prs

    def pr_files(self, pr_number: int) -> List[str]:
        files = []
        page = 1
        while True:
            url = f"{API_BASE}/repos/{self.owner}/{self.name}/pulls/{pr_number}/files"
            params = {"per_page": PAGINATION_PER_PAGE, "page": page}
            data, headers = api_get(url, self.token, params=params)
            if not data:
                break
            for f in data:
                files.append(f.get("filename"))
            if "link" in headers and 'rel="next"' in headers["link"]:
                page += 1
                continue
            break
        return files

    def checks_passing_for_sha(self, sha: str) -> bool:
        url = f"{API_BASE}/repos/{self.owner}/{self.name}/commits/{sha}/check-runs"
        data, _ = api_get(url, self.token)
        check_runs = data.get("check_runs", [])
        if not check_runs:
            logger.info(
                "No check runs for %s — treat as passing only if no required checks configured", sha
            )
            # conservative: return False so human review required if no checks are present
            return False
        for cr in check_runs:
            if (
                cr["conclusion"] not in ("success", "skipped", None)
                and cr["status"] == "completed"
                and cr["conclusion"] != "success"
            ):
                logger.info("Check-run %s concluded %s — failing", cr["name"], cr["conclusion"])
                return False
            # if still in_progress, treat as not passing
            if cr["status"] != "completed":
                logger.info("Check-run %s status %s — not completed", cr["name"], cr["status"])
                return False
        return True

    def pr_requested_reviewers(self, pr: Dict[str, Any]) -> bool:
        # returns True if there are requested reviewers outstanding
        req_rev = pr.get("requested_reviewers", [])
        if req_rev:
            logger.info(
                "PR #%s has requested reviewers: %s", pr["number"], [r["login"] for r in req_rev]
            )
            return True
        return False

    def matches_allowed_paths(self, filenames: List[str]) -> bool:
        if not filenames:
            return False
        for f in filenames:
            allowed = any(r.match(f) for r in ALLOWED_PATH_RE)
            if not allowed:
                logger.info("File %s is not in allowed paths", f)
                return False
        return True

    def matches_title_or_label(self, pr: Dict[str, Any]) -> bool:
        title = pr.get("title", "").lower()
        labels = [lbl["name"] for lbl in pr.get("labels", [])]
        if AUTO_MERGE_LABEL in labels:
            return True
        for tok in SAFE_TITLE_TOKENS:
            if tok in title:
                return True
        return False

    def pr_is_draft(self, pr: Dict[str, Any]) -> bool:
        return pr.get("draft", False)

    def pr_mergeable_state_clean(self, pr_number: int) -> bool:
        # fetch PR detail
        url = f"{API_BASE}/repos/{self.owner}/{self.name}/pulls/{pr_number}"
        pr_full, _ = api_get(url, self.token)
        state = pr_full.get("mergeable_state")
        logger.info("PR #%s mergeable_state=%s", pr_number, state)
        return state in (
            "clean",
            "unstable",
        )  # 'unstable' may indicate checks not required but no conflicts

    def label_has_no_auto_merge(self, pr: Dict[str, Any]) -> bool:
        labels = [lbl["name"] for lbl in pr.get("labels", [])]
        return NO_AUTO_MERGE_LABEL in labels

    def evaluate_candidates(self):
        prs = self.list_open_prs()
        for pr in prs:
            pr_num = pr["number"]
            candidate = {
                "number": pr_num,
                "title": pr.get("title"),
                "user": pr.get("user", {}).get("login"),
                "url": pr.get("html_url"),
                "evaluations": {},
            }
            # 1) quick title/label filter
            if not self.matches_title_or_label(pr):
                candidate["evaluations"]["reason"] = "title_or_label_mismatch"
                candidate["eligible"] = False
                logger.debug("PR #%s skipped: title/label mismatch", pr_num)
                self.results["candidates"].append(candidate)
                continue

            # 2) draft check
            if self.pr_is_draft(pr):
                candidate["evaluations"]["reason"] = "draft"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # 3) no-auto-merge label opt-out
            if self.label_has_no_auto_merge(pr):
                candidate["evaluations"]["reason"] = "opted_out_no_auto_merge"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # 4) requested reviewers outstanding
            if self.pr_requested_reviewers(pr):
                candidate["evaluations"]["reason"] = "requested_reviewers_present"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # 5) mergeable_state
            if not self.pr_mergeable_state_clean(pr_num):
                candidate["evaluations"]["reason"] = "mergeable_state_not_clean"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # 6) collect files and ensure allowed paths only
            files = self.pr_files(pr_num)
            candidate["evaluations"]["files"] = files
            if not self.matches_allowed_paths(files):
                candidate["evaluations"]["reason"] = "files_outside_allowed_paths"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # 7) required checks
            head_sha = pr.get("head", {}).get("sha")
            if not head_sha:
                candidate["evaluations"]["reason"] = "no_head_sha"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue
            checks_ok = self.checks_passing_for_sha(head_sha)
            candidate["evaluations"]["checks_passing"] = checks_ok
            if not checks_ok:
                candidate["evaluations"]["reason"] = "checks_not_passing"
                candidate["eligible"] = False
                self.results["candidates"].append(candidate)
                continue

            # All checks passed
            candidate["eligible"] = True
            candidate["evaluations"]["reason"] = "all_checks_passed"
            self.results["candidates"].append(candidate)
            logger.info("PR #%s eligible for auto-merge (dry_run=%s)", pr_num, self.dry_run)

    def record_results(self):
        # write JSON and human readable log
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        json_path = os.path.join(self.log_dir, f"auto_merge_results_{self.run_id}.json")
        log_path = os.path.join(self.log_dir, f"auto_merge_{self.run_id}.log")
        with open(json_path, "w", encoding="utf-8") as jh:
            json.dump(self.results, jh, indent=2)
        with open(log_path, "w", encoding="utf-8") as lh:
            lh.write(f"Auto-merge safe run {self.run_id} for {self.repo} at {ts}\n\n")
            for c in self.results["candidates"]:
                lh.write(json.dumps(c, indent=2))
                lh.write("\n\n")
        logger.info("Results written to %s and %s", json_path, log_path)
        return json_path, log_path

    def post_comment(self, pr_number: int, body: str):
        if self.dry_run:
            logger.info("[dry-run] Would post comment to PR #%s: %s", pr_number, body)
            return {"dry_run": True}
        url = f"{API_BASE}/repos/{self.owner}/{self.name}/issues/{pr_number}/comments"
        return api_post(url, self.token, {"body": body})

    def perform_merge(self, pr_number: int, method: str = DEFAULT_MERGE_METHOD):
        if self.dry_run:
            logger.info("[dry-run] Would merge PR #%s with method %s", pr_number, method)
            return {"dry_run": True}
        url = f"{API_BASE}/repos/{self.owner}/{self.name}/pulls/{pr_number}/merge"
        data = {
            "merge_method": method,
            "commit_title": f"Auto-merge PR #{pr_number} by auto-merge-safe",
            "commit_message": f"Auto-merged by auto-merge-safe run {self.run_id}",
        }
        return api_put_or_post_merge(url, self.token, data)

    def run(self):
        logger.info(
            "Starting auto-merge-safe run=%s repo=%s dry_run=%s",
            self.run_id,
            self.repo,
            self.dry_run,
        )
        self.evaluate_candidates()
        # For each eligible PR, record an intended action and (in non-dry-run) perform it
        for c in self.results["candidates"]:
            if c.get("eligible"):
                prn = c["number"]
                comment = f"AUTOMERGE: Verified safe by auto-merge workflow run {self.run_id} — merging now. (dry_run={self.dry_run})"
                c["action"] = "merge_attempted" if not self.dry_run else "merge_intended"
                c["comment_result"] = self.post_comment(prn, comment)
                if not self.dry_run:
                    try:
                        merge_res = self.perform_merge(prn)
                        c["merge_result"] = merge_res
                    except Exception as ex:
                        c["merge_result"] = {"error": str(ex)}
                else:
                    c["merge_result"] = {"dry_run": True}
        json_path, log_path = self.record_results()
        print("Dry-run results JSON:", json_path)
        print("Dry-run log file:", log_path)


# Use put/post to merge to handle different API responses
def api_put_or_post_merge(url: str, token: str, data: dict):
    # try PUT (some APIs accept PUT), fallback to POST
    r = requests.put(url, headers=gh_headers(token), json=data)
    if r.status_code in (200, 201):
        return r.json()
    r2 = requests.post(url, headers=gh_headers(token), json=data)
    if r2.status_code in (200, 201):
        return r2.json()
    raise RuntimeError(f"Merge API failed: {r.status_code} {r.text} / {r2.status_code} {r2.text}")


# CLI
def parse_args():
    p = argparse.ArgumentParser(description="Auto-merge safe PRs (dry-run by default).")
    p.add_argument("--repo", required=True, help="owner/repo")
    p.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Do not perform merges; just record what would be done.",
    )
    p.add_argument(
        "--no-dry-run", dest="dry_run", action="store_false", help="Perform merges (dangerous)."
    )
    p.add_argument("--token", default=None, help="GitHub token (or set GITHUB_TOKEN env var)")
    p.add_argument("--verbose", action="store_true", default=False)
    return p.parse_args()


def main():
    args = parse_args()
    token = args.token or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN env var or --token required", file=sys.stderr)
        sys.exit(2)
    runner = AutoMergeSafe(repo=args.repo, token=token, dry_run=args.dry_run, verbose=args.verbose)
    runner.run()


if __name__ == "__main__":
    main()
