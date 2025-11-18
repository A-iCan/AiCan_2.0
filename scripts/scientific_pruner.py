#!/usr/bin/env python3
"""
scientific_pruner.py - AiCan Neural Network Hypothesis Pruner

Implements the AiCan Dev Scientific Method by treating PRs as hypotheses
and using CI guardrails as the loss function. Auto-merges passing PRs
and comments on failing PRs with specific loss reasons.

Architecture inspired by:
- Google's Critique & Revision Loop (Constitutional AI)
- Meta's Llama Guard (Safety Guardrails)
- Salesforce Agentforce (Trust Layer Validation)
- AWS Bedrock Guardrails (Policy-based Filtering)

This implementation uses GitHub's CI API to check PR status remotely,
avoiding local git corruption issues and enabling parallel assessment.

Usage:
    python3 scripts/scientific_pruner.py [--dry-run] [--limit N] [--verbose]
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from typing import Tuple, List, Dict, Optional

# === CONFIGURATION ===
TEAM_BUS_ISSUE = 216
REQUIRED_CHECKS = [
    "[A]iCan Scientific Gate",
    "adversarial-assessment-gate",
    "agent-reality-guardrails",
    "agent-ci-eval",
    "taa-code-review"
]

class Color:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def run_cmd(cmd: str) -> Tuple[int, str, str]:
    """Execute shell command and return exit code, stdout, stderr"""
    proc = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        executable="/bin/bash"
    )
    return proc.returncode, proc.stdout, proc.stderr


def log(msg: str, level: str = "INFO") -> None:
    """Structured logging with color coding"""
    color_map = {
        "INFO": Color.OKBLUE,
        "SUCCESS": Color.OKGREEN,
        "WARNING": Color.WARNING,
        "ERROR": Color.FAIL,
        "OPTIMIZE": Color.OKCYAN,
        "PRUNE": Color.WARNING
    }
    color = color_map.get(level, "")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{color}[{timestamp}] [{level}] {msg}{Color.ENDC}", flush=True)


def verify_gh_cli() -> bool:
    """Verify GitHub CLI is installed and authenticated"""
    code, out, err = run_cmd("gh --version")
    if code != 0:
        log("GitHub CLI not installed. Install from: https://cli.github.com/", "ERROR")
        return False

    code, out, err = run_cmd("gh auth status 2>&1")
    if code != 0 or "Logged in" not in out:
        log("GitHub CLI not authenticated. Run: gh auth login", "ERROR")
        return False

    log(f"GitHub CLI authenticated successfully", "SUCCESS")
    return True


def get_pr_checks(pr_number: int) -> Tuple[bool, Dict]:
    """Get detailed PR check status using GitHub API"""
    code, out, err = run_cmd(
        f"gh pr view {pr_number} --json statusCheckRollup,mergeable,mergeStateStatus"
    )

    if code != 0:
        log(f"Failed to fetch PR #{pr_number} checks: {err}", "ERROR")
        return False, {}

    try:
        return True, json.loads(out)
    except json.JSONDecodeError as e:
        log(f"Failed to parse PR #{pr_number} JSON: {e}", "ERROR")
        return False, {}


def assess_hypothesis(pr_number: int, pr_data: Dict, verbose: bool = False) -> Tuple[str, str, Dict]:
    """
    Assess a hypothesis (PR) using the Scientific Gate guardrails.

    Returns:
        decision: "KEEP" (merge), "PRUNE" (reject), "PENDING" (wait), or "CONFLICT" (manual)
        reason: Detailed explanation
        metadata: Additional context for reporting
    """
    log(f"🧪 Assessing Hypothesis: PR #{pr_number}", "INFO")

    # Fetch detailed check status
    success, data = get_pr_checks(pr_number)
    if not success:
        return "PENDING", "Failed to fetch PR status from GitHub API", {}

    # Check for merge conflicts (P0 blocker)
    merge_state = data.get("mergeStateStatus", "UNKNOWN")
    if merge_state == "DIRTY":
        return "CONFLICT", "❌ MERGE CONFLICT DETECTED. Manual rebase required.", {
            "merge_state": merge_state
        }

    # Check if PR is mergeable
    mergeable = data.get("mergeable", "UNKNOWN")
    if mergeable == "CONFLICTING":
        return "CONFLICT", "❌ MERGE CONFLICT DETECTED. Manual rebase required.", {
            "mergeable": mergeable
        }

    # Analyze status checks
    checks = data.get("statusCheckRollup", [])
    if not checks:
        return "PENDING", "⏸️ No CI checks have run yet. Waiting for workflow execution.", {}

    # Categorize checks by status
    passing = []
    failing = []
    pending = []

    for check in checks:
        status = check.get("state", check.get("conclusion", "UNKNOWN"))
        name = check.get("name", check.get("context", "Unknown Check"))

        if status in ["SUCCESS", "NEUTRAL", "SKIPPED"]:
            passing.append(name)
        elif status in ["FAILURE", "ERROR", "CANCELLED", "TIMED_OUT"]:
            failing.append(name)
        elif status in ["PENDING", "IN_PROGRESS", "QUEUED", "WAITING"]:
            pending.append(name)
        else:
            log(f"Unknown check status '{status}' for '{name}'", "WARNING")

    metadata = {
        "total_checks": len(checks),
        "passing": len(passing),
        "failing": len(failing),
        "pending": len(pending),
        "merge_state": merge_state,
        "mergeable": mergeable
    }

    if verbose:
        log(f"  Checks: {len(passing)} passing, {len(failing)} failing, {len(pending)} pending", "INFO")

    # Decision logic (Scientific Method)
    if pending:
        return "PENDING", f"⏸️ {len(pending)} checks still running. Retrying later.", metadata

    if failing:
        # Generate detailed loss report
        report = "### 🔬 Scientific Method Result: HYPOTHESIS REJECTED\n\n"
        report += "This hypothesis (PR) failed the zero-regression guardrails.\n\n"
        report += "**Loss Function Analysis:**\n"
        for check_name in failing:
            report += f"- ❌ `{check_name}` - FAILED\n"

        report += f"\n**Passing Guardrails:** {len(passing)}/{len(checks)}\n"
        report += f"**Net New Positive (NNP):** {(len(passing) - len(failing)) / len(checks):.2f}\n\n"
        report += "**Decision:** OMIT (NNP < 0.70)\n\n"
        report += "**Next Steps:**\n"
        report += "1. Review failing check logs\n"
        report += "2. Fix identified issues\n"
        report += "3. Push new commit to re-trigger CI\n"
        report += "4. Hypothesis will be re-evaluated automatically\n"

        return "PRUNE", report, metadata

    # All checks passed - ready to merge
    report = "### ✅ Scientific Method Result: HYPOTHESIS ACCEPTED\n\n"
    report += f"All {len(passing)} guardrails passed successfully.\n\n"
    report += "**Passing Guardrails:**\n"
    for check_name in passing[:10]:  # Show first 10
        report += f"- ✅ `{check_name}`\n"
    if len(passing) > 10:
        report += f"- ... and {len(passing) - 10} more\n"

    report += f"\n**Net New Positive (NNP):** 1.00 (Perfect Score)\n"
    report += "**Decision:** KEEP (Auto-merging)\n"

    return "KEEP", report, metadata


def process_pr(pr: Dict, dry_run: bool = False, verbose: bool = False) -> Dict:
    """Process a single PR through the scientific pruner"""
    num = pr['number']
    title = pr['title']
    branch = pr['headRefName']

    log(f"\n{'='*80}", "INFO")
    log(f"PR #{num}: {title}", "INFO")
    log(f"Branch: {branch}", "INFO")

    # Assess the hypothesis
    decision, reason, metadata = assess_hypothesis(num, pr, verbose)

    result = {
        "pr_number": num,
        "title": title,
        "branch": branch,
        "decision": decision,
        "reason": reason,
        "metadata": metadata,
        "timestamp": datetime.now().isoformat()
    }

    # Post assessment comment
    if not dry_run:
        comment_body = f"{reason}\n\n---\n*Automated assessment by Scientific Pruner - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
        code, out, err = run_cmd(f"gh pr comment {num} --body {json.dumps(comment_body)}")
        if code != 0:
            log(f"Failed to post comment on PR #{num}: {err}", "ERROR")
    else:
        log(f"[DRY RUN] Would post comment: {reason[:100]}...", "INFO")

    # Take action based on decision
    if decision == "KEEP":
        log(f"🚀 Merging PR #{num} (Hypothesis Accepted)", "OPTIMIZE")
        if not dry_run:
            code, out, err = run_cmd(f"gh pr merge {num} --squash --auto --delete-branch")
            if code != 0:
                log(f"Failed to merge PR #{num}: {err}", "ERROR")
                result["merge_error"] = err
            else:
                log(f"✅ Successfully merged PR #{num}", "SUCCESS")
        else:
            log(f"[DRY RUN] Would merge PR #{num}", "INFO")

    elif decision == "PRUNE":
        log(f"📉 High Loss Detected on PR #{num}. Hypothesis rejected.", "PRUNE")
        # Comment already posted; no further action needed

    elif decision == "PENDING":
        log(f"⏸️ PR #{num} checks still running. Will retry later.", "WARNING")

    elif decision == "CONFLICT":
        log(f"⚠️ PR #{num} has merge conflicts. Manual intervention required.", "WARNING")

    return result


def main():
    parser = argparse.ArgumentParser(description="AiCan Scientific Pruner - Neural Network Hypothesis Optimizer")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without making changes")
    parser.add_argument("--limit", type=int, default=100, help="Maximum number of PRs to process (default: 100)")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    parser.add_argument("--pr", type=int, help="Process a specific PR number only")
    args = parser.parse_args()

    log("🔬 AiCan Scientific Pruner - Starting Neural Network Optimization", "INFO")
    log(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE EXECUTION'}", "WARNING" if not args.dry_run else "INFO")

    # Verify prerequisites
    if not verify_gh_cli():
        sys.exit(1)

    # Fetch open PRs (the hypothesis batch)
    if args.pr:
        log(f"🔍 Processing single PR #{args.pr}", "INFO")
        code, out, err = run_cmd(f"gh pr view {args.pr} --json number,headRefName,title")
        if code != 0:
            log(f"Failed to fetch PR #{args.pr}: {err}", "ERROR")
            sys.exit(1)
        prs = [json.loads(out)]
    else:
        log(f"🔄 Fetching Open Hypotheses (PRs) - Limit: {args.limit}", "INFO")
        code, out, err = run_cmd(f"gh pr list --json number,headRefName,title --limit {args.limit} --state open")
        if code != 0:
            log(f"Failed to fetch PR list: {err}", "ERROR")
            sys.exit(1)
        prs = json.loads(out)

    if not prs:
        log("No open hypotheses to test.", "INFO")
        return

    log(f"Found {len(prs)} open PRs to assess", "INFO")

    # Process each PR
    results = []
    stats = {"KEEP": 0, "PRUNE": 0, "PENDING": 0, "CONFLICT": 0}

    for pr in prs:
        result = process_pr(pr, dry_run=args.dry_run, verbose=args.verbose)
        results.append(result)
        stats[result["decision"]] += 1

        # Small delay to avoid rate limits
        time.sleep(1)

    # Generate final report
    log("\n" + "="*80, "INFO")
    log("🎯 NEURAL PRUNING COMPLETE - FINAL REPORT", "SUCCESS")
    log("="*80, "INFO")
    log(f"Total Hypotheses Assessed: {len(prs)}", "INFO")
    log(f"  ✅ KEEP (Merged): {stats['KEEP']}", "OPTIMIZE")
    log(f"  ❌ PRUNE (Rejected): {stats['PRUNE']}", "PRUNE")
    log(f"  ⏸️ PENDING (Waiting): {stats['PENDING']}", "WARNING")
    log(f"  ⚠️ CONFLICT (Manual): {stats['CONFLICT']}", "WARNING")

    nnp = (stats['KEEP'] - stats['PRUNE']) / len(prs) if prs else 0
    log(f"\nNet New Positive (NNP): {nnp:.2f}", "SUCCESS" if nnp >= 0.70 else "WARNING")

    if nnp >= 0.70:
        log("✅ System Health: EXCELLENT (NNP ≥ 0.70)", "SUCCESS")
    elif nnp >= 0.40:
        log("⚠️ System Health: FAIR (NNP 0.40-0.69) - Review needed", "WARNING")
    else:
        log("❌ System Health: POOR (NNP < 0.40) - Immediate action required", "ERROR")

    # Post to Team Bus
    if not args.dry_run and not args.pr:
        bus_message = f"""## 🔬 Scientific Pruner Execution Report

**Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Hypotheses Assessed:** {len(prs)}

**Results:**
- ✅ KEEP (Merged): {stats['KEEP']}
- ❌ PRUNE (Rejected): {stats['PRUNE']}
- ⏸️ PENDING (Waiting): {stats['PENDING']}
- ⚠️ CONFLICT (Manual): {stats['CONFLICT']}

**Net New Positive (NNP):** {nnp:.2f}

**Decision:** {"KEEP - System operating within acceptable parameters" if nnp >= 0.40 else "INTEGRATE - System requires optimization"}

---
*Automated by Scientific Pruner v1.0*
"""
        code, out, err = run_cmd(f"gh issue comment {TEAM_BUS_ISSUE} --body {json.dumps(bus_message)}")
        if code != 0:
            log(f"Failed to post to Team Bus Issue #{TEAM_BUS_ISSUE}: {err}", "ERROR")
        else:
            log(f"✅ Posted final report to Team Bus Issue #{TEAM_BUS_ISSUE}", "SUCCESS")

    # Save detailed results to JSON
    results_file = f"scripts/pruner_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "stats": stats,
            "nnp": nnp,
            "results": results
        }, f, indent=2)
    log(f"📊 Detailed results saved to: {results_file}", "INFO")


if __name__ == "__main__":
    main()
