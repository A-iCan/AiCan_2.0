#!/usr/bin/env python
"""
scientific_pruner.py
--------------------
The "Optimizer" for the AiCan Dev Scientific Method.
1. Fetches open PRs (Hypotheses).
2. Runs the Scientific Gate locally (Loss Function).
3. Decisions:
   - PASS (Low Loss): Auto-merge (Keep)
   - FAIL (High Loss): Comment/Close (Prune)
"""
import argparse
import json
import subprocess
import sys

def run_cmd(cmd):
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return res.returncode, res.stdout, res.stderr

def log(msg, level="INFO"):
    print(f"[{level}] {msg}")

def assess_hypothesis(branch_name, pr_num):
    log(f"🧪 Testing Hypothesis: PR #{pr_num} ({branch_name})")

    # 1. Checkout & Rebase (Force "Current Reality")
    run_cmd(f"git checkout {branch_name}")
    # Adversarial: Ensure PR is up-to-date before testing
    code, _, _ = run_cmd("git pull origin main --rebase")
    if code != 0:
        return False, "❌ REJECTED: Merge conflict with main."

    # 2. The Loss Function (Guardrails) - Matches CI checks
    checks = [
        ("Lint", "flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics"),
        ("Tests", "if [ -d tests ]; then pytest tests/ --maxfail=1; fi"),
        ("Anti-Hallucination", "if [ -f scripts/verify_claim.py ]; then python scripts/verify_claim.py --strict; fi")
    ]

    for name, cmd in checks:
        code, out, err = run_cmd(cmd)
        if code != 0:
            log(f"   ❌ Failed {name}", "LOSS")
            return False, f"❌ REJECTED: Failed {name}\n\nLog:\n{err[-500:] or out[-500:]}"

    log("   ✅ Passed all guardrails", "SUCCESS")
    return True, "✅ ACCEPTED: Passed all Scientific Guardrails."

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-merge", action="store_true")
    parser.add_argument("--auto-close", action="store_true")
    args = parser.parse_args()

    # Fetch Hypotheses (using gh CLI)
    log("🔄 Fetching open PRs...")
    code, out, err = run_cmd("gh pr list --state open --json number,headRefName,title --limit 20")
    if code != 0:
        # Assuming gh is not authenticated or installed if this fails (common CC issue)
        log("Failed to fetch PRs (gh CLI issue). Cannot run pruner.", "ERROR"); return

    try:
        prs = json.loads(out)
    except json.JSONDecodeError:
        log("Failed to decode PR list JSON. Skipping pruner.", "ERROR"); return

    if not prs: log("No active hypotheses found.", "IDLE"); return

    for pr in prs:
        success, report = assess_hypothesis(pr['headRefName'], pr['number'])

        # Optimizer Step (Backpropagation)
        if success:
            if args.auto_merge:
                run_cmd(f"gh pr merge {pr['number']} --squash --delete-branch --admin")
                log(f"🚀 Merged PR #{pr['number']}", "OPTIMIZED")
            else:
                run_cmd(f"gh pr comment {pr['number']} --body '{report}'")
        else:
            if args.auto_close:
                run_cmd(f"gh pr close {pr['number']} --delete-branch")
                log(f"🗑️ Pruned PR #{pr['number']}", "PRUNED")
            else:
                run_cmd(f"gh pr comment {pr['number']} --body '{report}'")

if __name__ == "__main__":
    main()
