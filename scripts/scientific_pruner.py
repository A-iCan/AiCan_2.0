#!/usr/bin/env python
"""
scientific_pruner.py

Neural-style pruning for AiCan 2.0 PRs:

- Treat each open PR as a hypothesis.
- Run the same core guardrails used by CI:
  - Dev dependencies (optional)
  - flake8 (strict error checks)
  - pytest tests/
  - scripts/verify_claim.py --strict (if present)
  - scripts/ci_verify.sh (if present)
- Comment the result onto the PR.
- Optional: auto-merge passing PRs and/or auto-close failing PRs via flags.

This script does NOT change bus schema, orchestrator, or any infra.
It only uses git + gh CLI + your codebase.
"""

import argparse
import json
import subprocess
import sys
from typing import Tuple, List


def run_cmd(cmd: str) -> Tuple[int, str, str]:
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def log(msg: str, level: str = "INFO") -> None:
    print(f"[{level}] {msg}", flush=True)


def assess_hypothesis(branch_name: str) -> Tuple[bool, str]:
    """
    Check out the branch, rebase onto main, and run the guardrail checks.

    Returns:
        (success, report_markdown)
    """
    log(f"🧪 Testing hypothesis branch: {branch_name}")

    # Switch to branch (best effort)
    code, out, err = run_cmd(f"git checkout {branch_name}")
    if code != 0:
        msg = f"git checkout {branch_name} failed:\n```bash\n{err[-500:]}\n```"
        log(msg, "ERROR")
        return False, msg

    # Rebase onto main for adversarial validation
    code, out, err = run_cmd("git fetch origin main")
    if code == 0:
        code, out, err = run_cmd("git rebase origin/main")
        if code != 0:
            msg = f"git rebase origin/main failed:\n```bash\n{err[-500:]}\n```"
            log(msg, "LOSS")
            # Rebase conflicts = fail the hypothesis for now
            return False, msg
    else:
        log("Failed to fetch origin main; continuing without rebase.", "WARN")

    # Define checks – each command is written to SKIP gracefully if file/dir missing.
    checks: List[Tuple[str, str]] = [
        (
            "Dependency Check (DevAge/iaf)",
            "if [ -f DevAge/iaf/requirements.txt ]; then "
            "pip install -r DevAge/iaf/requirements.txt; "
            "else echo 'DevAge/iaf/requirements.txt not found; skipping.'; fi"
        ),
        (
            "Linting (flake8)",
            "flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics"
        ),
        (
            "Unit Tests (pytest)",
            "if [ -d tests ]; then pytest tests/; "
            "else echo 'tests/ directory not found; skipping.'; fi"
        ),
        (
            "Anti-hallucination (verify_claim.py)",
            "if [ -f scripts/verify_claim.py ]; then "
            "python scripts/verify_claim.py --strict; "
            "else echo 'scripts/verify_claim.py not found; skipping.'; fi"
        ),
        (
            "Repo CI wrapper (ci_verify.sh)",
            "if [ -f scripts/ci_verify.sh ]; then chmod +x scripts/ci_verify.sh && ./scripts/ci_verify.sh; "
            "else echo 'scripts/ci_verify.sh not found; skipping.'; fi"
        ),
    ]

    failure_reasons: List[str] = []
    report_lines: List[str] = []
    report_lines.append(f"### [A]iCan Scientific Method – Branch `{branch_name}`\n")

    for check_name, cmd in checks:
        log(f"Running check: {check_name}")
        code, out, err = run_cmd(cmd)

        report_lines.append(f"**{check_name}**")
        if out.strip():
            report_lines.append(f"<details><summary>stdout</summary>\n\n```bash\n{out[-2000:]}\n```\n</details>")
        if err.strip():
            report_lines.append(f"<details><summary>stderr</summary>\n\n```bash\n{err[-2000:]}\n```\n</details>")

        # If command is structured to skip, it should still exit 0.
        # Non-zero exit means actual failure.
        if code != 0:
            msg = f"{check_name} failed with exit code {code}."
            log(f"❌ {msg}", "LOSS")
            failure_reasons.append(msg)

    if failure_reasons:
        report_lines.append("\n❌ **Result: REJECTED (High Loss)**")
        report_lines.append("\nReasons:\n" + "\n".join(f"- {r}" for r in failure_reasons))
        return False, "\n".join(report_lines)

    report_lines.append("\n✅ **Result: PASSED (All guardrails)**")
    return True, "\n".join(report_lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prune/assess open PRs via [A]iCan Scientific Method.")
    parser.add_argument(
        "--auto-merge",
        action="store_true",
        help="If set, auto-merge PRs that pass all guardrails (squash, delete branch)."
    )
    parser.add_argument(
        "--auto-close",
        action="store_true",
        help="If set, auto-close PRs that fail guardrails. By default, they are only commented on."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Max number of open PRs to process (default: 50)."
    )
    args = parser.parse_args()

    # Get list of open PRs as JSON (requires gh CLI)
    log("🔄 Fetching open PRs via gh CLI...")
    code, out, err = run_cmd(f"gh pr list --state open --json number,headRefName,title,url --limit {args.limit}")
    if code != 0:
        log(f"Failed to list PRs via gh:\n{err}", "ERROR")
        sys.exit(1)

    try:
        prs = json.loads(out)
    except json.JSONDecodeError as e:
        log(f"Failed to parse JSON from gh pr list: {e}", "ERROR")
        sys.exit(1)

    if not prs:
        log("No open PRs to process. Exiting.", "IDLE")
        return

    for pr in prs:
        num = pr["number"]
        branch = pr["headRefName"]
        title = pr["title"]
        url = pr["url"]
        log(f"🔍 Analyzing PR #{num}: {title} ({url})")

        success, report = assess_hypothesis(branch)

        # Post a comment with the scientific assessment
        log(f"💬 Commenting scientific result on PR #{num}", "INFO")
        escaped_report = report.replace("'", "'\\''")
        comment_cmd = f"gh pr comment {num} --body '{escaped_report}'"
        c_code, c_out, c_err = run_cmd(comment_cmd)
        if c_code != 0:
            log(f"Failed to comment on PR #{num}:\n{c_err[-500:]}", "ERROR")

        if success and args.auto_merge:
            log(f"🚀 Auto-merging PR #{num} (squash, delete branch)...", "OPTIMIZE")
            m_code, m_out, m_err = run_cmd(f"gh pr merge {num} --squash --auto --delete-branch")
            if m_code != 0:
                log(f"Failed to merge PR #{num}:\n{m_err[-500:]}", "ERROR")
        elif not success and args.auto_close:
            log(f"📉 Auto-closing PR #{num} due to high loss...", "PRUNE")
            cl_code, cl_out, cl_err = run_cmd(f"gh pr close {num}")
            if cl_code != 0:
                log(f"Failed to close PR #{num}:\n{cl_err[-500:]}", "ERROR")


if __name__ == "__main__":
    main()
