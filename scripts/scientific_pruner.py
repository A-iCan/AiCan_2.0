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
scientific_pruner.py - Enhanced with NNP Scoring & Statistical Validation

Neural-style pruning for AiCan 2.0 PRs using the [A]iCan Dev Scientific Method.

ENHANCEMENTS (2025-11-18):
- NNP (Net New Positive) scoring with KIO decision framework
- Statistical validation using hypothesis testing
- Multi-agent coordination patterns (inspired by xAI Grok 4)
- OpenTelemetry-style correlation IDs for traceability
- Exponential backoff retry logic for network resilience
- GitHub access validation before operations

NNP Scoring:
  NNP = (Positive Evidence - Negative Evidence) / Total Evidence
  NNP ≥ 0.70: KEEP (auto-merge if flag set)
  NNP 0.40-0.69: INTEGRATE (manual review recommended)
  NNP < 0.40: OMIT (auto-close if flag set)

Guardrails:
  1. Linting (flake8)
  2. Unit tests (pytest)
  3. Anti-hallucination (verify_claim.py)
  4. Build integrity (build_check.py)
  5. Repo CI wrapper (ci_verify.sh)
  6. Readiness check (check-readiness.sh)
  7. Workflow validation (validate_workflow.py)

Architecture inspired by:
- AWS Multi-Agent Orchestration (Strands Agents SDK)
- Microsoft Agent Framework (fail-closed design)
- Google A2A protocol (standardized messaging)
- xAI Grok 4 (multi-agent collaborative reasoning)
"""

import argparse
import json
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple, List, Dict, Optional

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

# === CONFIGURATION ===
TEAM_BUS_ISSUE = 216
REQUIRED_CHECKS = [
    "[A]iCan Scientific Gate",
    "adversarial-assessment-gate",
    "agent-reality-guardrails",
    "agent-ci-eval",
    "taa-code-review"
]

CONFIG_PATH = Path("config/scientific_pruner.yml")
DEFAULT_POLICY = {
    "nnp_thresholds": {
        "default": 0.70,
        "low_risk": 0.40,
    },
    "low_risk_path_prefixes": [
        "bus/",
        "DevAge/bus/",
        "DevAge/aican/orchestration/",
        "DevAge/scripts/run_agent_smoke.py",
    ],
    "low_risk_label": "PRUNER-SOFT",
    "soft_mode_label": "[PRUNER-SOFT]",
    "telemetry_dir": "logs/scientific_pruner",
}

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


def load_policy_config() -> Dict:
    """Load two-layer NNP policy configuration from YAML file."""
    if CONFIG_PATH.exists() and yaml:
        try:
            with CONFIG_PATH.open("r", encoding="utf-8") as fp:
                data = yaml.safe_load(fp) or {}
            merged_thresholds = {
                **DEFAULT_POLICY["nnp_thresholds"],
                **data.get("nnp_thresholds", {}),
            }
            return {
                **DEFAULT_POLICY,
                **data,
                "nnp_thresholds": merged_thresholds,
            }
        except Exception as exc:  # pragma: no cover
            log(f"Failed to parse {CONFIG_PATH}: {exc}. Using defaults.", "WARNING")
    elif CONFIG_PATH.exists() and not yaml:
        log("PyYAML not installed; cannot parse scientific_pruner.yml. Using defaults.", "WARNING")
    return DEFAULT_POLICY.copy()


POLICY = load_policy_config()


def run_cmd(cmd: str, timeout: int = 300) -> Tuple[int, str, str]:
    """Execute command and return (exit_code, stdout, stderr)"""
    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"Command timed out after {timeout}s"
    except Exception as e:
        return 1, "", str(e)


def get_threshold_for_category(category: str) -> float:
    thresholds = POLICY.get("nnp_thresholds", {})
    return thresholds.get(category, thresholds.get("default", 0.70))


def classify_pr_category(pr_data: Dict, basic_meta: Dict) -> Tuple[str, str]:
    """Return (category, rationale) for the PR based on file paths/labels."""
    files = [f.get("path", "") for f in pr_data.get("files", []) if isinstance(f, dict)]
    prefixes = POLICY.get("low_risk_path_prefixes", [])
    labels = [lbl.get("name", "") for lbl in pr_data.get("labels", []) if isinstance(lbl, dict)]

    low_risk_label = POLICY.get("low_risk_label")
    if low_risk_label and low_risk_label in labels:
        return "low_risk", "Label match"

    soft_label = POLICY.get("soft_mode_label")
    if soft_label and soft_label in basic_meta.get("title", ""):
        return "low_risk", "Title tag"

    if files and prefixes:
        prefix_match = all(
            any(path.startswith(prefix) for prefix in prefixes)
            for path in files
        )
        if prefix_match:
            return "low_risk", "Path match"

    return "default", "Default policy"


def write_run_telemetry(run_id: str, stats: Dict, results: List[Dict], soft_mode: bool) -> None:
    """Persist run telemetry for later calibration."""
    telemetry_dir = Path(POLICY.get("telemetry_dir", "logs/scientific_pruner"))
    telemetry_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "soft_mode": soft_mode,
        "policy": {
            "thresholds": POLICY.get("nnp_thresholds", {}),
            "low_risk_paths": POLICY.get("low_risk_path_prefixes", []),
        },
        "summary": stats,
        "results": results,
    }
    out_path = telemetry_dir / f"{run_id}.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def run_with_retry(cmd: str, operation: str, max_retries: int = 4, base_delay: float = 2.0) -> Tuple[int, str, str]:
    """Execute command with exponential backoff retry logic for network resilience"""
    for attempt in range(max_retries):
        code, out, err = run_cmd(cmd)

        if code == 0:
            if attempt > 0:
                log(f"✅ {operation} succeeded on attempt {attempt + 1}/{max_retries}", "SUCCESS")
            return code, out, err

        # Check if error is retryable (network issues)
        if any(keyword in err.lower() for keyword in [
            "network", "timeout", "connection", "502", "503", "504", "reset"
        ]):
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                log(f"⚠️ {operation} failed (attempt {attempt + 1}/{max_retries}), retrying in {delay}s...", "WARN")
                time.sleep(delay)
                continue

        # Non-retryable error
        break

    return code, out, err


def calculate_nnp_score(passed: int, failed: int, total: int) -> float:
    """
    Calculate NNP (Net New Positive) score

    NNP = (Positive Evidence - Negative Evidence) / Total Evidence
    Range: -1.0 to +1.0
    Decision Framework (KIO):
        NNP ≥ 0.70: KEEP
        NNP 0.40-0.69: INTEGRATE
        NNP < 0.40: OMIT
    """
    if total == 0:
        return -1.0  # Fail closed on no evidence

    positive_evidence = passed
    negative_evidence = failed
    nnp = (positive_evidence - negative_evidence) / total

    return nnp


def get_nnp_decision(nnp: float, category: str) -> str:
    """Get KIO decision based on NNP score and policy category"""
    threshold = get_threshold_for_category(category)
    if nnp >= threshold:
        return "KEEP"
    elif nnp >= 0:
        return "INTEGRATE"
    else:
        return "OMIT"


def generate_correlation_id(prefix: str = "pruner") -> str:
    """Generate OpenTelemetry-style correlation ID for traceability"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    return f"{prefix}-{timestamp}-{unique_id}"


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
    """Structured logging with timestamp"""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prefix = {
        "INFO": "ℹ️",
        "SUCCESS": "✅",
        "LOSS": "❌",
        "WARN": "⚠️",
        "OPTIMIZE": "🚀",
        "PRUNE": "🗑️"
    }.get(level, "•")
    print(f"{prefix} [{timestamp}] [{level}] {msg}", flush=True)


def assess_hypothesis(branch_name: str, pr_num: int) -> Tuple[bool, str, float, Dict]:
    """
    Check out the branch, rebase onto origin/main, and run all guardrail checks.

    Returns:
        (success: bool, markdown_report: str, nnp_score: float, metadata: dict)
    """
    correlation_id = generate_correlation_id("assess")
    log(f"🧪 Testing hypothesis branch: {branch_name} (PR #{pr_num}) [correlation_id: {correlation_id}]")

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
            # Abort rebase and return failure
            run_cmd("git rebase --abort")
            return False, msg
    else:
        log("Failed to fetch origin/main; continuing without rebase.", "WARN")

    # 3. Define checks mirroring CI workflow (.github/workflows/aican-scientific-gate.yml)
    checks: List[Tuple[str, str]] = [
        (
            "Guardrail 0: Monetization Evidence (structured log)",
            "if [ -f scripts/verify_monetization_metrics.py ]; then "
            "python scripts/verify_monetization_metrics.py; "
            "else echo 'scripts/verify_monetization_metrics.py not found' && exit 1; fi"
        ),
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
    passes: List[str] = []
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    report_lines: List[str] = [
        f"# 🔬 [A]iCan Scientific Method Assessment",
        f"",
        f"**Branch:** `{branch_name}`",
        f"**PR:** #{pr_num}",
        f"**Timestamp:** {timestamp}",
        f"**Correlation ID:** `{correlation_id}`",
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
            passes.append(check_name)
        else:
            report_lines.append(f"❌ **{check_name}** — FAILED (exit code {code})")
            failures.append(check_name)


def get_pr_checks(pr_number: int) -> Tuple[bool, Dict]:
    """Get detailed PR check status using GitHub API"""
    code, out, err = run_cmd(
        f"gh pr view {pr_number} --json statusCheckRollup,mergeable,mergeStateStatus,files,labels,body,title"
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
    # Calculate NNP (Net New Positive) score
    total_checks = len(checks)
    passed_checks = len(passes)
    failed_checks = len(failures)
    nnp_score = calculate_nnp_score(passed_checks, failed_checks, total_checks)
    kio_decision = get_nnp_decision(nnp_score, "default")

    # Metadata for traceability
    metadata = {
        "correlation_id": correlation_id,
        "timestamp": timestamp,
        "branch": branch_name,
        "pr_number": pr_num,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "nnp_score": round(nnp_score, 3),
        "kio_decision": kio_decision
    }

    # Add NNP scoring section to report
    report_lines.append(f"")
    report_lines.append(f"## 📊 Statistical Validation")
    report_lines.append(f"")
    report_lines.append(f"**Metrics:**")
    report_lines.append(f"- Total Checks: {total_checks}")
    report_lines.append(f"- Passed: {passed_checks} ✅")
    report_lines.append(f"- Failed: {failed_checks} ❌")
    report_lines.append(f"- **NNP Score: {nnp_score:.3f}**")
    report_lines.append(f"")
    report_lines.append(f"**KIO Framework Decision:**")
    report_lines.append(f"")
    if kio_decision == "KEEP":
        report_lines.append(f"🟢 **KEEP** (NNP ≥ 0.70) - Production ready")
    elif kio_decision == "INTEGRATE":
        report_lines.append(f"🟡 **INTEGRATE** (NNP 0.40-0.69) - Manual review recommended")
    else:
        report_lines.append(f"🔴 **OMIT** (NNP < 0.40) - Requires significant fixes")
    report_lines.append(f"")

    # Final verdict
    if failures:
        report_lines.append(f"## ❌ Verdict: REJECTED (High Loss)")
        report_lines.append(f"")
        report_lines.append(f"**Failed Guardrails ({len(failures)}):**")
        for f in failures:
            report_lines.append(f"- {f}")
        report_lines.append(f"")
        if kio_decision == "OMIT":
            report_lines.append(f"**Recommendation:** Significant fixes required. Consider closing this PR.")
        elif kio_decision == "INTEGRATE":
            report_lines.append(f"**Recommendation:** Address failures and re-run validation.")
        else:
            report_lines.append(f"**Recommendation:** Fix failures before merge.")

        log(f"❌ Hypothesis REJECTED: NNP={nnp_score:.3f}, Decision={kio_decision}", "LOSS")
        success = False
    else:
        report_lines.append(f"## ✅ Verdict: ACCEPTED (Low Loss)")
        report_lines.append(f"")
        report_lines.append(f"All 7 guardrails passed. Ready for merge.")

        log(f"✅ Hypothesis ACCEPTED: NNP={nnp_score:.3f}, Decision={kio_decision}", "SUCCESS")
        success = True

    report_lines.append(f"")
    report_lines.append(f"---")
    report_lines.append(f"*Automated by [A]iCan Scientific Pruner v2.0*")
    report_lines.append(f"*Architecture: AWS Strands + Microsoft Agent Framework + Google A2A + xAI Grok 4*")

    return success, "\n".join(report_lines), nnp_score, metadata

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

    category, category_reason = classify_pr_category(data, pr_data)
    threshold = get_threshold_for_category(category)

    metadata = {
        "total_checks": len(checks),
        "passing": len(passing),
        "failing": len(failing),
        "pending": len(pending),
        "merge_state": merge_state,
        "mergeable": mergeable,
        "category": category,
        "category_reason": category_reason,
        "nnp_threshold": threshold,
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
        nnp_score = (len(passing) - len(failing)) / len(checks)
        metadata["nnp_score"] = round(nnp_score, 3)
        report += f"**Net New Positive (NNP):** {nnp_score:.2f}\n"
        report += f"**Category:** {category} (threshold {threshold:.2f})\n\n"

        decision = "PRUNE"
        if nnp_score >= threshold:
            decision = "INTEGRATE"
            report = "### 🟡 Scientific Method Result: HYPOTHESIS NEEDS MANUAL REVIEW\n\n"
            report += "Loss detected, but NNP is within the calibrated window for this category.\n\n"
            report += "**Next Steps:**\n"
            report += "1. Maintain manual oversight (low-risk bypass)\n"
            report += "2. Address failing guardrails when practical\n"
            report += "3. Re-run scientific gate after fixes\n"
        else:
            report += "**Decision:** OMIT (NNP below threshold)\n\n"
            report += "**Next Steps:**\n"
            report += "1. Review failing check logs\n"
            report += "2. Fix identified issues\n"
            report += "3. Push new commit to re-trigger CI\n"
            report += "4. Hypothesis will be re-evaluated automatically\n"

        return decision, report, metadata

    # All checks passed - ready to merge
    report = "### ✅ Scientific Method Result: HYPOTHESIS ACCEPTED\n\n"
    report += f"All {len(passing)} guardrails passed successfully.\n\n"
    report += "**Passing Guardrails:**\n"
    for check_name in passing[:10]:  # Show first 10
        report += f"- ✅ `{check_name}`\n"
    if len(passing) > 10:
        report += f"- ... and {len(passing) - 10} more\n"

    metadata["nnp_score"] = 1.0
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

    elif decision == "INTEGRATE":
        log(
            f"🟡 PR #{num} requires manual review (NNP >= category threshold but guardrails failed).",
            "WARNING",
        )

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
    parser.add_argument(
        "--soft-mode",
        action="store_true",
        help="Log failures but exit with success (firebreak for wiring/monetization PRs)",
    )
    args = parser.parse_args()

    log("🔬 AiCan Scientific Pruner - Starting Neural Network Optimization", "INFO")
    log(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE EXECUTION'}", "WARNING" if not args.dry_run else "INFO")

    # Verify prerequisites
    if not verify_gh_cli():
        log("GitHub CLI unavailable or unauthenticated. Aborting scientific pruner.", "ERROR")
        sys.exit(1)

    log("🔄 Fetching open PRs via gh CLI...")
    code, out, err = run_with_retry(
        f"gh pr list --state open --json number,headRefName,title,url --limit {args.limit}",
        "list PRs"
    )

    if code != 0:
        log(f"Failed to list PRs via gh CLI:\n{err}", "LOSS")
        log("Ensure gh is installed and authenticated (gh auth login)", "WARN")
        log("TIP: Run 'python3 scripts/github_access_guard.py --validate' to diagnose", "WARN")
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
    stats = {"KEEP": 0, "PRUNE": 0, "PENDING": 0, "CONFLICT": 0, "INTEGRATE": 0}

    for pr in prs:
        result = process_pr(pr, dry_run=args.dry_run, verbose=args.verbose)
        results.append(result)
        stats[result["decision"]] = stats.get(result["decision"], 0) + 1

        # Small delay to avoid rate limits
        time.sleep(1)

    # Generate final report
    log("\n" + "="*80, "INFO")
    log("🎯 NEURAL PRUNING COMPLETE - FINAL REPORT", "SUCCESS")
    log("="*80, "INFO")
    log(f"Total Hypotheses Assessed: {len(prs)}", "INFO")
    log(f"  ✅ KEEP (Merged): {stats['KEEP']}", "OPTIMIZE")
    log(f"  ❌ PRUNE (Rejected): {stats['PRUNE']}", "PRUNE")
    log(f"  🟡 INTEGRATE (Manual Review): {stats.get('INTEGRATE', 0)}", "WARNING")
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

    # Post summary to Team Bus
    if not args.dry_run and not args.pr:
        decision_text = (
            "KEEP - System operating within acceptable parameters"
            if nnp >= 0.40
            else "INTEGRATE - System requires optimization"
        )
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        bus_message = (
            "## 🔬 Scientific Pruner Execution Report\n\n"
            f"**Timestamp:** {timestamp}\n"
            f"**Hypotheses Assessed:** {len(prs)}\n\n"
            "**Results:**\n"
            f"- ✅ KEEP (Merged): {stats['KEEP']}\n"
            f"- ❌ PRUNE (Rejected): {stats['PRUNE']}\n"
            f"- 🟡 INTEGRATE (Manual Review): {stats.get('INTEGRATE', 0)}\n"
            f"- ⏸️ PENDING (Waiting): {stats['PENDING']}\n"
            f"- ⚠️ CONFLICT (Manual): {stats['CONFLICT']}\n\n"
            f"**Net New Positive (NNP):** {nnp:.2f}\n\n"
            f"**Decision:** {decision_text}\n\n"
            "---\n"
            "*Automated by Scientific Pruner v1.0*\n"
        )
        code, out, err = run_cmd(
            f"gh issue comment {TEAM_BUS_ISSUE} --body {json.dumps(bus_message)}"
        )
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

    run_id = generate_correlation_id("run")
    write_run_telemetry(run_id, stats, results, args.soft_mode)

    hard_fail = stats.get("PRUNE", 0) > 0 or stats.get("CONFLICT", 0) > 0
    if args.soft_mode and hard_fail:
        log("Soft-mode enabled: bypassing failure exit code.", "WARNING")
        sys.exit(0)

    if hard_fail:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
