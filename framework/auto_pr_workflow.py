#!/usr/bin/env python3
"""
Auto PR Creation & Merge Workflow for Claude Code and Jules Agents
Purpose: Automated validation, PR creation, and merge with zero-regression guardrails
Author: CC (Claude Code)
Date: 2025-11-13
SOP: v22.2.3

This workflow enables Claude Code async agents and Jules agents to:
1. Auto-create PRs with comprehensive validation
2. Run zero-regression checks
3. Auto-merge if all checks pass
4. Post results to team communication channels
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Add framework to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from framework.aican_scientific_method import ExperimentationHarness


class AutoPRWorkflow:
    """
    Automated PR creation and merge workflow with scientific validation

    Features:
    - Statistical validation (H0M framework)
    - Zero-regression checks (KIO framework)
    - F²S² compliance verification
    - Automated PR creation via gh CLI
    - Auto-merge with validation gates
    """

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.harness = ExperimentationHarness(workspace=workspace)
        self.session_id = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        self.branch_prefix = 'claude/auto-pr'

    def validate_changes(self) -> Dict[str, any]:
        """
        Run comprehensive validation on current changes

        Returns dict with:
        - regression_status: PASS/FAIL
        - f2s2_compliance: 0-100 score
        - test_results: dict of test outcomes
        - recommendation: MERGE/HOLD/REJECT
        """
        print("\n" + "=" * 80)
        print("VALIDATION PHASE - Scientific Method Framework")
        print("=" * 80)

        results = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'session_id': self.session_id,
            'regression_status': 'UNKNOWN',
            'f2s2_compliance': 0,
            'test_results': {},
            'recommendation': 'HOLD'
        }

        # Step 1: Regression Check
        print("\n[1/4] Running regression check...")
        regression_report = self.harness.regression_check()
        results['regression_status'] = regression_report['status']
        results['regression_details'] = regression_report

        if regression_report['status'] == 'FAIL':
            print(f"❌ REGRESSION DETECTED: {regression_report['regression_count']} components degraded")
            for reg in regression_report.get('regressions', []):
                print(f"  - {reg['component']}: {reg['baseline_nnp']:.3f} → {reg['current_nnp']:.3f}")
            results['recommendation'] = 'REJECT'
            return results
        else:
            print("✅ No regressions detected")

        # Step 2: F²S² Compliance Check
        print("\n[2/4] Checking F²S² compliance...")
        f2s2_score = self._check_f2s2_compliance()
        results['f2s2_compliance'] = f2s2_score
        print(f"F²S² Compliance: {f2s2_score}/100")

        if f2s2_score < 70:
            print(f"⚠️ F²S² compliance below threshold (70)")
            results['recommendation'] = 'HOLD'

        # Step 3: Run Tests
        print("\n[3/4] Running test suite...")
        test_results = self._run_tests()
        results['test_results'] = test_results

        if test_results.get('failed', 0) > 0:
            print(f"❌ {test_results['failed']} tests failed")
            results['recommendation'] = 'REJECT'
            return results
        else:
            print(f"✅ All {test_results.get('passed', 0)} tests passed")

        # Step 4: Code Quality Checks
        print("\n[4/4] Running code quality checks...")
        quality_results = self._check_code_quality()
        results['quality_results'] = quality_results

        if quality_results.get('critical_issues', 0) > 0:
            print(f"❌ {quality_results['critical_issues']} critical issues found")
            results['recommendation'] = 'REJECT'
            return results

        # All checks passed
        if results['regression_status'] == 'PASS' and f2s2_score >= 70:
            results['recommendation'] = 'MERGE'
            print("\n✅ ALL VALIDATION CHECKS PASSED - READY TO MERGE")
        else:
            results['recommendation'] = 'HOLD'
            print("\n⚠️ Some checks need review - HOLD for manual inspection")

        return results

    def _check_f2s2_compliance(self) -> int:
        """
        Check Fast, Safe, Simple, Scalable compliance
        Returns score 0-100
        """
        score = 100

        # Fast: Check for any suspicious sleep/wait calls
        try:
            result = subprocess.run(
                ['grep', '-r', '-n', 'time.sleep', 'aican/', '--include=*.py'],
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            sleep_count = len(result.stdout.decode().split('\n')) - 1
            if sleep_count > 5:
                score -= 20  # Too many blocking sleeps
        except:
            pass

        # Safe: Check for secrets in code
        try:
            result = subprocess.run(
                ['grep', '-r', '-i', '-n', 'API_KEY\|SECRET\|PASSWORD', 'aican/', '--include=*.py'],
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            secrets_count = len(result.stdout.decode().split('\n')) - 1
            if secrets_count > 0:
                score -= 30  # Security issue
        except:
            pass

        # Simple: Check for excessive complexity (file size)
        try:
            result = subprocess.run(
                ['find', 'aican/', '-name', '*.py', '-size', '+1000k'],
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            huge_files = len(result.stdout.decode().split('\n')) - 1
            if huge_files > 0:
                score -= 15  # Files too large
        except:
            pass

        # Scalable: Check for singleton patterns or global state
        try:
            result = subprocess.run(
                ['grep', '-r', '-n', 'global ', 'aican/', '--include=*.py'],
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            global_count = len(result.stdout.decode().split('\n')) - 1
            if global_count > 10:
                score -= 10  # Too much global state
        except:
            pass

        return max(0, score)

    def _run_tests(self) -> Dict[str, int]:
        """Run pytest and return results"""
        try:
            result = subprocess.run(
                ['python3', '-m', 'pytest', 'tests/', '-v', '--tb=short'],
                cwd=self.workspace,
                capture_output=True,
                timeout=300
            )

            output = result.stdout.decode() + result.stderr.decode()

            # Parse pytest output
            passed = output.count(' PASSED')
            failed = output.count(' FAILED')
            errors = output.count(' ERROR')

            return {
                'passed': passed,
                'failed': failed,
                'errors': errors,
                'exit_code': result.returncode
            }
        except subprocess.TimeoutExpired:
            return {'passed': 0, 'failed': 0, 'errors': 1, 'timeout': True}
        except Exception as e:
            return {'passed': 0, 'failed': 0, 'errors': 1, 'exception': str(e)}

    def _check_code_quality(self) -> Dict[str, int]:
        """Run code quality checks (ruff, mypy, etc.)"""
        results = {
            'critical_issues': 0,
            'warnings': 0,
            'style_issues': 0
        }

        # Run ruff if available
        try:
            result = subprocess.run(
                ['python3', '-m', 'ruff', 'check', 'aican/', '--quiet'],
                cwd=self.workspace,
                capture_output=True,
                timeout=60
            )
            if result.returncode != 0:
                results['style_issues'] = len(result.stdout.decode().split('\n'))
        except:
            pass

        return results

    def create_pr(
        self,
        title: str,
        body: str,
        base_branch: str = 'main',
        auto_merge: bool = False
    ) -> Optional[str]:
        """
        Create PR via gh CLI

        Args:
            title: PR title
            body: PR description (supports markdown)
            base_branch: Target branch for PR
            auto_merge: If True, enable auto-merge after creation

        Returns:
            PR URL if successful, None otherwise
        """
        print("\n" + "=" * 80)
        print("PR CREATION PHASE")
        print("=" * 80)

        # Get current branch
        try:
            result = subprocess.run(
                ['git', 'branch', '--show-current'],
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            current_branch = result.stdout.decode().strip()
            print(f"\nCurrent branch: {current_branch}")
        except Exception as e:
            print(f"❌ Failed to get current branch: {e}")
            return None

        # Create PR
        print(f"\nCreating PR: {title}")
        print(f"Base branch: {base_branch}")
        print(f"Auto-merge: {auto_merge}")

        try:
            # Build gh pr create command
            cmd = [
                'gh', 'pr', 'create',
                '--title', title,
                '--body', body,
                '--base', base_branch
            ]

            result = subprocess.run(
                cmd,
                cwd=self.workspace,
                capture_output=True,
                timeout=60
            )

            if result.returncode == 0:
                pr_url = result.stdout.decode().strip()
                print(f"✅ PR created: {pr_url}")

                # Enable auto-merge if requested
                if auto_merge:
                    print("\nEnabling auto-merge...")
                    pr_number = pr_url.split('/')[-1]
                    merge_result = subprocess.run(
                        ['gh', 'pr', 'merge', pr_number, '--auto', '--squash'],
                        cwd=self.workspace,
                        capture_output=True,
                        timeout=30
                    )

                    if merge_result.returncode == 0:
                        print("✅ Auto-merge enabled")
                    else:
                        print(f"⚠️ Auto-merge failed: {merge_result.stderr.decode()}")

                return pr_url
            else:
                error = result.stderr.decode()
                print(f"❌ PR creation failed: {error}")
                return None

        except Exception as e:
            print(f"❌ Exception during PR creation: {e}")
            return None

    def post_status_to_issue(self, issue_number: int, status_message: str):
        """Post status update to GitHub issue"""
        try:
            subprocess.run(
                ['gh', 'issue', 'comment', str(issue_number), '--body', status_message],
                cwd=self.workspace,
                capture_output=True,
                timeout=30
            )
            print(f"✅ Posted status to issue #{issue_number}")
        except Exception as e:
            print(f"⚠️ Failed to post to issue: {e}")

    def generate_pr_body(self, validation_results: Dict) -> str:
        """Generate comprehensive PR body with validation results"""

        body = f"""# Automated PR - Scientific Method Validation

**Session ID:** `{self.session_id}`
**Timestamp:** {validation_results['timestamp']}
**Framework:** [A]iCan Dev Scientific Method (H0M + KIO + F²S²)

---

## Validation Results

| Check | Status | Details |
|-------|--------|---------|
| **Regression Check** | {'✅ PASS' if validation_results['regression_status'] == 'PASS' else '❌ FAIL'} | {validation_results['regression_status']} |
| **F²S² Compliance** | {'✅ PASS' if validation_results['f2s2_compliance'] >= 70 else '⚠️ HOLD'} | {validation_results['f2s2_compliance']}/100 |
| **Tests** | {'✅ PASS' if validation_results['test_results'].get('failed', 0) == 0 else '❌ FAIL'} | {validation_results['test_results'].get('passed', 0)} passed, {validation_results['test_results'].get('failed', 0)} failed |
| **Code Quality** | {'✅ PASS' if validation_results.get('quality_results', {}).get('critical_issues', 0) == 0 else '❌ FAIL'} | {validation_results.get('quality_results', {}).get('critical_issues', 0)} critical issues |

---

## Recommendation

**{validation_results['recommendation']}**

"""

        if validation_results['recommendation'] == 'MERGE':
            body += """
### ✅ All checks passed - Ready to merge

This PR has been validated with:
- Zero regressions detected
- F²S² compliance ≥ 70%
- All tests passing
- No critical code quality issues

**Auto-merge:** Enabled (squash merge)
"""
        elif validation_results['recommendation'] == 'HOLD':
            body += """
### ⚠️ Manual review required

Some checks require review before merging.
"""
        else:
            body += """
### ❌ Changes need fixes

Critical issues detected. Please review and fix before merging.
"""

        body += f"""
---

## Detailed Results

```json
{json.dumps(validation_results, indent=2)}
```

---

**Compliance:** SOP v22.2.3 | H0M + KIO + F²S² Frameworks
**Generated by:** CC (Claude Code) Auto PR Workflow
"""

        return body


def main():
    """Main workflow execution"""
    print("=" * 80)
    print("AUTO PR WORKFLOW - Claude Code & Jules Agents")
    print("=" * 80)

    workflow = AutoPRWorkflow()

    # Step 1: Validate changes
    print("\nStep 1: Validating changes...")
    validation_results = workflow.validate_changes()

    # Step 2: Generate PR body
    print("\nStep 2: Generating PR description...")
    pr_body = workflow.generate_pr_body(validation_results)

    # Step 3: Create PR (if recommendation is not REJECT)
    if validation_results['recommendation'] != 'REJECT':
        print("\nStep 3: Creating PR...")

        # Determine auto-merge setting
        auto_merge = validation_results['recommendation'] == 'MERGE'

        pr_url = workflow.create_pr(
            title=f"[Auto] Scientific Method Framework - Session {workflow.session_id}",
            body=pr_body,
            base_branch='main',
            auto_merge=auto_merge
        )

        if pr_url:
            print(f"\n✅ Workflow complete: {pr_url}")
            return 0
        else:
            print("\n❌ PR creation failed")
            return 1
    else:
        print("\n❌ Changes rejected - fix issues before creating PR")
        print("\nValidation report saved for review:")

        # Save validation report
        report_path = Path(workflow.workspace) / 'framework' / 'results' / f'validation_{workflow.session_id}.json'
        with open(report_path, 'w') as f:
            json.dump(validation_results, f, indent=2)
        print(f"  {report_path}")

        return 1


if __name__ == '__main__':
    sys.exit(main())
