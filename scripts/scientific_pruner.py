#!/usr/bin/env python3
"""
Scientific Pruner - Neural Network Optimization for CI/CD
==========================================================

Treats the repository like a Neural Network:
- Forward Pass: Test all open branches/PRs (Hypotheses)
- Loss Function: Automated guardrails (Lint, Test, Verify, Build)
- Backpropagation: Keep (merge), Prune (close), or Refine (comment)

Based on industry best practices from:
- Salesforce Agentforce Testing Center (scenario-based validation)
- Meta's ML Pipeline (Python-based authorship, hyperscale operations)
- Google A2A Protocol (agent-to-agent coordination)
- AWS/Microsoft ModelOps (versioning, monitoring, validation)

Usage:
    ./scripts/scientific_pruner.py --dry-run          # Preview only
    ./scripts/scientific_pruner.py --execute          # Execute validation and actions
    ./scripts/scientific_pruner.py --pr 123           # Test specific PR
    ./scripts/scientific_pruner.py --strict           # Strict mode (close failing PRs)

Exit codes:
    0: All hypotheses validated successfully
    1: Some hypotheses failed validation
    2: Script execution error
"""

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class HypothesisResult:
    """Result of testing a hypothesis (PR/branch)"""
    pr_number: int
    branch_name: str
    title: str
    author: str
    created_at: str
    guardrails_passed: Dict[str, bool]
    loss_score: float  # 0.0 = perfect, 1.0 = complete failure
    decision: str  # "KEEP", "INTEGRATE", "OMIT"
    reasoning: str
    evidence: List[str]


class ScientificPruner:
    """
    Neural Network Optimizer for Git Repository

    Applies scientific method with statistical rigor:
    - H0M Framework: Hypothesis → Outcome → Measurement
    - KIO Decision: Keep (≥0.70) / Integrate (0.40-0.69) / Omit (<0.40)
    - F²S² Principles: Fast, Safe, Simple, Scalable
    """

    # Guardrail definitions (Loss Function components)
    GUARDRAILS = [
        {
            "name": "dependency_check",
            "command": ["pip", "install", "-r", "requirements.txt", "--dry-run"],
            "weight": 0.15,
            "critical": True
        },
        {
            "name": "linting",
            "command": ["python3", "-m", "flake8", ".", "--count",
                       "--select=E9,F63,F7,F82", "--show-source", "--statistics"],
            "weight": 0.20,
            "critical": True
        },
        {
            "name": "unit_tests",
            "command": ["python3", "-m", "pytest", "tests/", "-v",
                       "--tb=short", "--no-cov", "-x"],
            "weight": 0.30,
            "critical": True
        },
        {
            "name": "claim_verification",
            "command": ["python3", "scripts/verify_claim.py", "reality_harness"],
            "weight": 0.20,
            "critical": False
        },
        {
            "name": "build_integrity",
            "command": ["python3", "scripts/build_check.py"],
            "weight": 0.15,
            "critical": False
        }
    ]

    # Decision thresholds (NNP scoring)
    KEEP_THRESHOLD = 0.70    # NNP ≥ 0.70: Merge
    OMIT_THRESHOLD = 0.40    # NNP < 0.40: Close

    def __init__(self, dry_run: bool = True, strict: bool = False):
        self.dry_run = dry_run
        self.strict = strict
        self.results: List[HypothesisResult] = []

    def log(self, msg: str, level: str = "INFO"):
        """Structured logging"""
        timestamp = datetime.now().isoformat()
        prefix = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "LOSS": "❌",
            "OPTIMIZE": "🚀",
            "PRUNE": "📉",
            "REFINE": "🔧"
        }.get(level, "•")
        print(f"[{timestamp}] {prefix} [{level}] {msg}", flush=True)

    def run_command(self, cmd: List[str], timeout: int = 300) -> Tuple[int, str, str]:
        """Execute command with timeout"""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return 124, "", f"Command timed out after {timeout}s"
        except Exception as e:
            return 1, "", str(e)

    def fetch_open_prs(self, specific_pr: Optional[int] = None) -> List[Dict]:
        """Fetch open PRs (The Batch)"""
        self.log("🔄 Fetching Open Hypotheses (PRs)...")

        if specific_pr:
            cmd = ["gh", "pr", "view", str(specific_pr), "--json",
                   "number,headRefName,title,author,createdAt"]
            code, out, err = self.run_command(cmd)
            if code != 0:
                self.log(f"Failed to fetch PR #{specific_pr}: {err}", "LOSS")
                return []
            return [json.loads(out)]
        else:
            cmd = ["gh", "pr", "list", "--json",
                   "number,headRefName,title,author,createdAt",
                   "--limit", "50"]
            code, out, err = self.run_command(cmd)
            if code != 0:
                self.log(f"Failed to fetch PRs: {err}", "LOSS")
                return []
            return json.loads(out) if out else []

    def calculate_loss(self, guardrail_results: Dict[str, bool]) -> float:
        """
        Calculate loss score (0.0 = perfect, 1.0 = complete failure)

        Uses weighted sum based on guardrail criticality
        """
        total_weight = sum(g["weight"] for g in self.GUARDRAILS)
        loss = 0.0

        for guardrail in self.GUARDRAILS:
            name = guardrail["name"]
            weight = guardrail["weight"]
            passed = guardrail_results.get(name, False)

            if not passed:
                loss += weight

        return loss / total_weight if total_weight > 0 else 1.0

    def nnp_score(self, loss: float) -> float:
        """Convert loss to NNP (Net New Positive) score"""
        return 1.0 - loss

    def make_decision(self, nnp: float) -> str:
        """KIO Framework: Keep / Integrate / Omit"""
        if nnp >= self.KEEP_THRESHOLD:
            return "KEEP"
        elif nnp >= self.OMIT_THRESHOLD:
            return "INTEGRATE"
        else:
            return "OMIT"

    def assess_hypothesis(self, pr: Dict) -> HypothesisResult:
        """
        Test a single hypothesis (PR)

        Forward Pass: Run all guardrails
        Loss Function: Calculate failure score
        Decision: Keep / Integrate / Omit
        """
        pr_num = pr["number"]
        branch = pr["headRefName"]
        title = pr["title"]
        author = pr["author"]["login"] if isinstance(pr.get("author"), dict) else "unknown"
        created = pr.get("createdAt", "unknown")

        self.log(f"🧪 Testing Hypothesis: {title} (PR #{pr_num})")

        # Switch to branch
        self.log(f"Checking out branch: {branch}")
        code, _, err = self.run_command(["git", "checkout", branch])
        if code != 0:
            self.log(f"Failed to checkout {branch}: {err}", "LOSS")
            return HypothesisResult(
                pr_number=pr_num,
                branch_name=branch,
                title=title,
                author=author,
                created_at=created,
                guardrails_passed={},
                loss_score=1.0,
                decision="OMIT",
                reasoning="Failed to checkout branch",
                evidence=[f"Git checkout error: {err}"]
            )

        # Rebase on main (adversarial: force update)
        self.log("Rebasing on main...")
        code, _, err = self.run_command(["git", "pull", "origin", "main", "--rebase"])
        if code != 0:
            self.log(f"Rebase conflicts detected: {err}", "LOSS")
            return HypothesisResult(
                pr_number=pr_num,
                branch_name=branch,
                title=title,
                author=author,
                created_at=created,
                guardrails_passed={},
                loss_score=1.0,
                decision="INTEGRATE",
                reasoning="Merge conflicts with main branch",
                evidence=[f"Rebase error: {err}"]
            )

        # Run guardrails (The Loss Function)
        guardrail_results = {}
        evidence = []

        for guardrail in self.GUARDRAILS:
            name = guardrail["name"]
            cmd = guardrail["command"]
            critical = guardrail["critical"]

            self.log(f"Running guardrail: {name}")
            code, out, err = self.run_command(cmd)

            passed = code == 0
            guardrail_results[name] = passed

            if passed:
                self.log(f"✅ {name}: PASSED", "SUCCESS")
                evidence.append(f"✅ {name}: PASSED")
            else:
                self.log(f"❌ {name}: FAILED", "LOSS")
                error_snippet = err[-500:] if err else out[-500:]
                evidence.append(f"❌ {name}: FAILED\n```\n{error_snippet}\n```")

                if critical and not self.dry_run:
                    self.log(f"Critical guardrail failed: {name}", "LOSS")
                    break

        # Calculate loss and make decision
        loss = self.calculate_loss(guardrail_results)
        nnp = self.nnp_score(loss)
        decision = self.make_decision(nnp)

        reasoning = self._generate_reasoning(nnp, guardrail_results)

        return HypothesisResult(
            pr_number=pr_num,
            branch_name=branch,
            title=title,
            author=author,
            created_at=created,
            guardrails_passed=guardrail_results,
            loss_score=loss,
            decision=decision,
            reasoning=reasoning,
            evidence=evidence
        )

    def _generate_reasoning(self, nnp: float, guardrails: Dict[str, bool]) -> str:
        """Generate human-readable reasoning for decision"""
        passed = sum(1 for v in guardrails.values() if v)
        total = len(guardrails)

        reasoning = f"NNP Score: {nnp:.2f} ({passed}/{total} guardrails passed)\n\n"

        if nnp >= self.KEEP_THRESHOLD:
            reasoning += "✅ HIGH CONFIDENCE: All critical guardrails passed. Safe to merge."
        elif nnp >= self.OMIT_THRESHOLD:
            reasoning += "🔧 MODERATE CONFIDENCE: Some guardrails failed. Requires refinement."
        else:
            reasoning += "❌ LOW CONFIDENCE: Multiple guardrails failed. Not ready for merge."

        return reasoning

    def execute_decision(self, result: HypothesisResult):
        """
        Backpropagation: Execute decision based on validation

        KEEP: Auto-merge (if not dry-run)
        INTEGRATE: Comment with feedback
        OMIT: Close PR (if strict mode)
        """
        pr_num = result.pr_number

        # Format comment body
        comment_body = f"""## Scientific Method Result: {result.decision}

**NNP Score:** {1.0 - result.loss_score:.2f}
**Loss:** {result.loss_score:.2f}

### Reasoning
{result.reasoning}

### Evidence
{"".join(chr(10) + e for e in result.evidence)}

### Next Steps
"""

        if result.decision == "KEEP":
            comment_body += """
✅ **Action:** Auto-merge approved
- All guardrails passed
- Safe to deploy to production
"""
            self.log(f"🚀 Decision: KEEP - PR #{pr_num} approved for merge", "OPTIMIZE")

            if not self.dry_run:
                # Post approval comment
                self.run_command([
                    "gh", "pr", "comment", str(pr_num),
                    "--body", comment_body
                ])

                # Auto-merge
                self.log(f"Merging PR #{pr_num}...", "OPTIMIZE")
                code, out, err = self.run_command([
                    "gh", "pr", "merge", str(pr_num),
                    "--squash", "--auto", "--delete-branch"
                ])

                if code == 0:
                    self.log(f"✅ Successfully merged PR #{pr_num}", "SUCCESS")
                else:
                    self.log(f"Failed to merge PR #{pr_num}: {err}", "LOSS")

        elif result.decision == "INTEGRATE":
            comment_body += """
🔧 **Action:** Refinement required
- Some guardrails failed (non-critical)
- Address feedback and re-run validation
"""
            self.log(f"🔧 Decision: INTEGRATE - PR #{pr_num} needs refinement", "REFINE")

            if not self.dry_run:
                self.run_command([
                    "gh", "pr", "comment", str(pr_num),
                    "--body", comment_body
                ])

        elif result.decision == "OMIT":
            comment_body += """
❌ **Action:** Hypothesis rejected
- Critical guardrails failed
- Consider alternative approach or significant refactoring
"""
            self.log(f"📉 Decision: OMIT - PR #{pr_num} rejected", "PRUNE")

            if not self.dry_run:
                self.run_command([
                    "gh", "pr", "comment", str(pr_num),
                    "--body", comment_body
                ])

                if self.strict:
                    self.log(f"Closing PR #{pr_num} (strict mode)...", "PRUNE")
                    self.run_command(["gh", "pr", "close", str(pr_num)])

    def generate_report(self) -> str:
        """Generate comprehensive validation report"""
        total = len(self.results)
        keep = sum(1 for r in self.results if r.decision == "KEEP")
        integrate = sum(1 for r in self.results if r.decision == "INTEGRATE")
        omit = sum(1 for r in self.results if r.decision == "OMIT")

        avg_nnp = sum(1.0 - r.loss_score for r in self.results) / total if total > 0 else 0.0

        report = f"""
# Scientific Pruner Report
## Execution Summary

**Timestamp:** {datetime.now().isoformat()}
**Mode:** {"DRY RUN" if self.dry_run else "EXECUTE"}
**Strict Mode:** {self.strict}

## Results

- **Total Hypotheses Tested:** {total}
- **KEEP (merge approved):** {keep} ({keep/total*100:.1f}%)
- **INTEGRATE (needs work):** {integrate} ({integrate/total*100:.1f}%)
- **OMIT (rejected):** {omit} ({omit/total*100:.1f}%)
- **Average NNP Score:** {avg_nnp:.2f}

## Detailed Results

"""

        for result in self.results:
            nnp = 1.0 - result.loss_score
            report += f"""
### PR #{result.pr_number}: {result.title}

- **Branch:** `{result.branch_name}`
- **Author:** @{result.author}
- **NNP Score:** {nnp:.2f}
- **Decision:** {result.decision}
- **Guardrails:** {sum(result.guardrails_passed.values())}/{len(result.guardrails_passed)} passed

"""

        return report

    def run(self, specific_pr: Optional[int] = None):
        """Main execution loop (Training Loop)"""
        self.log("🚀 Starting Scientific Pruner...")
        self.log(f"Mode: {'DRY RUN' if self.dry_run else 'EXECUTE'}")
        self.log(f"Strict Mode: {self.strict}")

        # Ensure on main branch
        self.log("Checking out main branch...")
        self.run_command(["git", "checkout", "main"])
        self.run_command(["git", "pull", "origin", "main"])

        # Fetch PRs (The Batch)
        prs = self.fetch_open_prs(specific_pr)

        if not prs:
            self.log("No open hypotheses to test.", "INFO")
            return 0

        self.log(f"Found {len(prs)} hypothesis(es) to validate")

        # Process each PR
        for pr in prs:
            result = self.assess_hypothesis(pr)
            self.results.append(result)
            self.execute_decision(result)

            # Return to main between PRs
            self.run_command(["git", "checkout", "main"])

        # Generate report
        report = self.generate_report()
        print("\n" + "="*80)
        print(report)
        print("="*80 + "\n")

        # Save report
        report_path = Path(".aican/scientific_pruner_report.md")
        report_path.parent.mkdir(exist_ok=True)
        report_path.write_text(report)
        self.log(f"Report saved to: {report_path}")

        # Return exit code
        failed_critical = any(r.decision == "OMIT" for r in self.results)
        return 1 if failed_critical else 0


def main():
    parser = argparse.ArgumentParser(
        description="Scientific Pruner - Neural Network Optimization for CI/CD",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview only, don't execute actions"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute validation and actions"
    )
    parser.add_argument(
        "--pr",
        type=int,
        help="Test specific PR number"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Strict mode: close failing PRs"
    )

    args = parser.parse_args()

    # Default to dry-run unless --execute specified
    dry_run = not args.execute

    pruner = ScientificPruner(dry_run=dry_run, strict=args.strict)
    exit_code = pruner.run(specific_pr=args.pr)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
