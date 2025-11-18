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
#!/usr/bin/env python3
"""
scientific_pruner.py

Neural Pruner for AiCan 2.0 PRs using the [A]iCan Dev Scientific Method:

- Each open PR = hypothesis.
- Run core guardrails (same logic as .github/workflows/aican-scientific-gate.yml):
  1. Linting (flake8)
  2. Unit tests (pytest)
  3. Anti-hallucination (verify_claim.py)
  4. Build integrity (build_check.py)
  5. Repo CI wrapper (ci_verify.sh)
  6. Readiness check (check-readiness.sh)
  7. Workflow validation (validate_workflow.py)
- Comment the result on the PR with detailed markdown report.
- Optional --auto-merge: merge passing PRs (squash, delete branch).
- Optional --auto-close: close failing PRs.

This script is intentionally adversarial but safe by default:
- No auto-merge/close unless flags are passed.
- Rebases onto origin/main to test against latest constraints.
- Detailed logging and error handling.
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
from datetime import datetime
from typing import List, Tuple


def run_cmd(cmd: str) -> Tuple[int, str, str]:
    """Execute command and return (exit_code, stdout, stderr)"""
    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "Command timed out after 300s"
    except Exception as e:
        return 1, "", str(e)


def log(msg: str, level: str = "INFO") -> None:
    """Structured logging with timestamp"""
    timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    prefix = {"INFO": "ℹ️", "SUCCESS": "✅", "LOSS": "❌", "WARN": "⚠️", "OPTIMIZE": "🚀", "PRUNE": "🗑️"}.get(level, "•")
    print(f"{prefix} [{timestamp}] [{level}] {msg}", flush=True)


def assess_hypothesis(branch_name: str, pr_num: int) -> Tuple[bool, str]:
    """
    Check out the branch, rebase onto origin/main, and run all guardrail checks.

    Returns:
        (success: bool, markdown_report: str)
    """
    log(f"🧪 Testing hypothesis branch: {branch_name} (PR #{pr_num})")

    # 1. Checkout branch
    code, out, err = run_cmd(f"git checkout {branch_name}")
    if code != 0:
        msg = f"❌ git checkout {branch_name} failed:\n```bash\n{err[-500:]}\n```"
        log(msg, "LOSS")
        return False, msg

    # 2. Fetch and rebase onto origin/main (adversarial - test against latest constraints)
    log("Fetching origin/main for rebase...")
    code, out, err = run_cmd("git fetch origin main")
    if code == 0:
        log("Rebasing onto origin/main...")
        code, out, err = run_cmd("git rebase origin/main")
        if code != 0:
            msg = f"❌ git rebase origin/main failed (merge conflict):\n```bash\n{err[-500:]}\n```"
            log(msg, "LOSS")
            return False, msg
    else:
        log("Failed to fetch origin/main; continuing without rebase.", "WARN")

    # 3. Define checks mirroring CI workflow (.github/workflows/aican-scientific-gate.yml)
    checks: List[Tuple[str, str]] = [
        (
            "Guardrail 1: Linting (flake8)",
            "flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics"
        ),
        (
            "Guardrail 2: Unit Tests (pytest)",
            "if [ -d tests ]; then pytest tests/ --maxfail=1 --disable-warnings -q; "
            "else echo 'tests/ directory not found; skipping.'; fi"
        ),
        (
            "Guardrail 3: Anti-hallucination (verify_claim.py)",
            "if [ -f scripts/verify_claim.py ]; then python scripts/verify_claim.py --strict; "
            "else echo 'scripts/verify_claim.py not found; skipping.'; fi"
        ),
        (
            "Guardrail 4: Build Integrity (build_check.py)",
            "if [ -f scripts/build_check.py ]; then python scripts/build_check.py --quick; "
            "else echo 'scripts/build_check.py not found; skipping.'; fi"
        ),
        (
            "Guardrail 5: Repo CI Wrapper (ci_verify.sh)",
            "if [ -f scripts/ci_verify.sh ]; then chmod +x scripts/ci_verify.sh && ./scripts/ci_verify.sh; "
            "else echo 'scripts/ci_verify.sh not found; skipping.'; fi"
        ),
        (
            "Guardrail 6: Readiness Check (check-readiness.sh)",
            "if [ -f scripts/check-readiness.sh ]; then chmod +x scripts/check-readiness.sh && ./scripts/check-readiness.sh; "
            "else echo 'scripts/check-readiness.sh not found; skipping.'; fi"
        ),
        (
            "Guardrail 7: Workflow Validation (validate_workflow.py)",
            "if [ -f workflows/validate_workflow.py ]; then python workflows/validate_workflow.py; "
            "else echo 'workflows/validate_workflow.py not found; skipping.'; fi"
        ),
    ]

    failures: List[str] = []
    report_lines: List[str] = [
        f"# 🔬 [A]iCan Scientific Method Assessment",
        f"",
        f"**Branch:** `{branch_name}`",
        f"**PR:** #{pr_num}",
        f"**Timestamp:** {datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"",
        f"## Guardrail Results",
        f""
    ]

    for check_name, cmd in checks:
        log(f"Running: {check_name}")
        code, out, err = run_cmd(cmd)

        # Append check result to report
        if code == 0:
            report_lines.append(f"✅ **{check_name}** — PASSED")
        else:
            report_lines.append(f"❌ **{check_name}** — FAILED (exit code {code})")
            failures.append(check_name)

        # Include truncated logs
        if out.strip():
            report_lines.append(f"<details><summary>stdout</summary>\n\n```bash\n{out[-1000:]}\n```\n</details>")
        if err.strip():
            report_lines.append(f"<details><summary>stderr</summary>\n\n```bash\n{err[-1000:]}\n```\n</details>")

        report_lines.append("")  # Blank line between checks

    # Final verdict
    if failures:
        report_lines.append(f"## ❌ Verdict: REJECTED (High Loss)")
        report_lines.append(f"")
        report_lines.append(f"**Failed Guardrails ({len(failures)}):**")
        for f in failures:
            report_lines.append(f"- {f}")
        report_lines.append(f"")
        report_lines.append(f"**Recommendation:** Fix failures before merge.")

        log(f"❌ Hypothesis REJECTED: {len(failures)} guardrail(s) failed", "LOSS")
        return False, "\n".join(report_lines)

    report_lines.append(f"## ✅ Verdict: ACCEPTED (Low Loss)")
    report_lines.append(f"")
    report_lines.append(f"All 7 guardrails passed. Ready for merge.")
    report_lines.append(f"")
    report_lines.append(f"---")
    report_lines.append(f"*Automated by [A]iCan Scientific Pruner*")

    log("✅ Hypothesis ACCEPTED: All guardrails passed", "SUCCESS")
    return True, "\n".join(report_lines)


def shell_safe(s: str) -> str:
    """Escape single quotes for shell safety in gh CLI commands"""
    return s.replace("'", "'\\''")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Neural Pruner for AiCan 2.0 PRs using [A]iCan Dev Scientific Method"
    )
    parser.add_argument(
        "--auto-merge",
        action="store_true",
        help="Auto-merge PRs that pass all guardrails (squash, delete branch)."
    )
    parser.add_argument(
        "--auto-close",
        action="store_true",
        help="If set, auto-close PRs that fail guardrails. By default, they are only commented on."
        help="Auto-close PRs that fail guardrails."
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
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run assessments but do not comment, merge, or close PRs."
    )

    args = parser.parse_args()

    log("🔄 Fetching open PRs via gh CLI...")
    code, out, err = run_cmd(
        f"gh pr list --state open --json number,headRefName,title,url --limit {args.limit}"
    )

    if code != 0:
        log(f"Failed to list PRs via gh CLI:\n{err}", "LOSS")
        log("Ensure gh is installed and authenticated (gh auth login)", "WARN")
        sys.exit(1)

    try:
        prs = json.loads(out)
    except json.JSONDecodeError as e:
        log(f"Failed to parse JSON from gh pr list: {e}", "ERROR")
        sys.exit(1)

    if not prs:
        log("No open PRs to process. Exiting.", "IDLE")
        return

        log(f"Failed to parse JSON from gh pr list: {e}", "LOSS")
        sys.exit(1)

    if not prs:
        log("No open PRs to process. Exiting.", "INFO")
        return

    log(f"Found {len(prs)} open PR(s) to assess.")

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

        log(f"{'='*80}")
        log(f"🔍 Analyzing PR #{num}: {title}")
        log(f"   Branch: {branch}")
        log(f"   URL: {url}")
        log(f"{'='*80}")

        success, report = assess_hypothesis(branch, num)

        # Post comment on PR (unless dry-run)
        if not args.dry_run:
            log(f"💬 Commenting scientific assessment on PR #{num}", "INFO")
            body = shell_safe(report)
            comment_cmd = f"gh pr comment {num} --body '{body}'"
            c_code, c_out, c_err = run_cmd(comment_cmd)
            if c_code != 0:
                log(f"Failed to comment on PR #{num}:\n{c_err[-500:]}", "LOSS")
        else:
            log(f"DRY-RUN: Would comment on PR #{num}", "INFO")

        # Auto-merge if passed and flag is set
        if success and args.auto_merge:
            if not args.dry_run:
                log(f"🚀 Auto-merging PR #{num} (squash, delete branch)...", "OPTIMIZE")
                m_code, m_out, m_err = run_cmd(
                    f"gh pr merge {num} --squash --auto --delete-branch"
                )
                if m_code != 0:
                    log(f"Failed to merge PR #{num}:\n{m_err[-500:]}", "LOSS")
                else:
                    log(f"Successfully merged PR #{num}", "SUCCESS")
            else:
                log(f"DRY-RUN: Would auto-merge PR #{num}", "INFO")

        # Auto-close if failed and flag is set
        elif not success and args.auto_close:
            if not args.dry_run:
                log(f"📉 Auto-closing PR #{num} due to high loss...", "PRUNE")
                cl_code, cl_out, cl_err = run_cmd(f"gh pr close {num}")
                if cl_code != 0:
                    log(f"Failed to close PR #{num}:\n{cl_err[-500:]}", "LOSS")
                else:
                    log(f"Successfully closed PR #{num}", "SUCCESS")
            else:
                log(f"DRY-RUN: Would auto-close PR #{num}", "INFO")

    log(f"{'='*80}")
    log("🎯 Scientific Pruner completed.", "SUCCESS")


if __name__ == "__main__":
    main()
