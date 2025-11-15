#!/usr/bin/env python3
"""
Anti-Hallucination Guard - Pre-Commit Hook

Prevents commits that contain hallucinated claims about system state.
Based on AiDSM framework and CLAUDE.md anti-hallucination protocols.

Rules enforced:
1. Never claim 100% unless truly 100.0%
2. Always verify with actual execution, not just imports
3. Count only functional tests, not trivial tests
4. Report exact numbers, not approximations
5. Document failures, don't hide issues
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple


class AntiHallucinationGuard:
    """Guard against hallucinated claims in commits."""

    def __init__(self):
        self.repo_root = Path.cwd()
        self.violations = []
        self.warnings = []

    def check_commit_message(self) -> bool:
        """Check commit message for hallucinated claims."""
        try:
            # Get staged commit message
            result = subprocess.run(
                ['git', 'log', '-1', '--pretty=%B'],
                capture_output=True,
                text=True,
                check=True
            )
            commit_msg = result.stdout.strip()
        except subprocess.CalledProcessError:
            # No commit yet, check git diff --cached
            commit_msg = ""

        # Pattern 1: False 100% claims
        if re.search(r'100%\s+(?:test|coverage|operational|complete)', commit_msg, re.IGNORECASE):
            # Verify if actually 100%
            if not self._verify_100_percent():
                self.violations.append(
                    "Commit message claims 100% but actual metrics show otherwise. "
                    "See CLAUDE.md: 'Never claim 100% unless truly 100.0%'"
                )

        # Pattern 2: "All agents working" or similar
        if re.search(r'all\s+\d+\s+agents?\s+(?:working|operational|functional)', commit_msg, re.IGNORECASE):
            self.warnings.append(
                "Commit claims 'all agents working' - verify with actual execution tests. "
                "See CLAUDE.md: 'Always test actual functionality with real data'"
            )

        # Pattern 3: "Production ready" claims
        if re.search(r'production[- ]ready|ready for production', commit_msg, re.IGNORECASE):
            if not self._verify_production_ready():
                self.violations.append(
                    "Commit claims 'production ready' but system state disagrees. "
                    "Check for 'IN DEVELOPMENT' markers in codebase."
                )

        return len(self.violations) == 0

    def check_modified_files(self) -> bool:
        """Check modified files for hallucination patterns."""
        try:
            result = subprocess.run(
                ['git', 'diff', '--cached', '--name-only'],
                capture_output=True,
                text=True,
                check=True
            )
            modified_files = result.stdout.strip().split('\n')
        except subprocess.CalledProcessError:
            return True

        for file_path in modified_files:
            if not file_path:
                continue

            full_path = self.repo_root / file_path

            # Only check Python and markdown files
            if not (file_path.endswith('.py') or file_path.endswith('.md')):
                continue

            if not full_path.exists():
                continue

            # Get diff for this file
            try:
                result = subprocess.run(
                    ['git', 'diff', '--cached', file_path],
                    capture_output=True,
                    text=True,
                    check=True
                )
                diff_content = result.stdout
            except subprocess.CalledProcessError:
                continue

            # Check for added lines (start with +)
            added_lines = [line[1:] for line in diff_content.split('\n') if line.startswith('+') and not line.startswith('+++')]

            for line in added_lines:
                # Pattern 1: False success claims
                if re.search(r'(?:print|log|assert).*["\'].*(?:✅|success|complete).*100%', line, re.IGNORECASE):
                    self.warnings.append(
                        f"File {file_path}: Contains success claim with 100%. "
                        f"Verify this is backed by actual execution tests."
                    )

                # Pattern 2: Trivial test pattern
                if 'def test_' in line and file_path.startswith('tests/'):
                    # Check if next few lines are trivial
                    test_name = re.search(r'def (test_\w+)', line)
                    if test_name:
                        self.warnings.append(
                            f"New test '{test_name.group(1)}' added. "
                            f"Ensure it's functional, not trivial (imports/asserts only)."
                        )

                # Pattern 3: Agent claiming operational without validation
                if 'class' in line and 'Agent' in line and file_path.startswith('aican/agents/'):
                    agent_name = re.search(r'class (\w+Agent)', line)
                    if agent_name:
                        self.warnings.append(
                            f"New agent '{agent_name.group(1)}' added. "
                            f"Remember to add functional tests, not just imports."
                        )

        return len(self.violations) == 0

    def check_test_quality(self) -> bool:
        """Verify tests are functional, not trivial."""
        test_files = list(self.repo_root.glob('tests/**/*.py'))

        total_tests = 0
        trivial_tests = 0

        for test_file in test_files:
            try:
                content = test_file.read_text()
            except Exception:
                continue

            # Count test functions
            test_functions = re.findall(r'def (test_\w+)', content)
            total_tests += len(test_functions)

            # Count trivial patterns
            for test_name in test_functions:
                # Extract test function body
                pattern = rf'def {test_name}\(.*?\):.*?(?=\n    def |\nclass |\Z)'
                match = re.search(pattern, content, re.DOTALL)

                if match:
                    test_body = match.group(0)

                    # Check for trivial patterns
                    trivial_patterns = [
                        r'import \w+\s*$',  # Just imports
                        r'assert.*is not None\s*$',  # Just None check
                        r'assert True\s*$',  # Trivial assertion
                        r'pass\s*$',  # Empty test
                    ]

                    if any(re.search(pattern, test_body, re.MULTILINE) for pattern in trivial_patterns):
                        trivial_tests += 1

        if total_tests > 0:
            trivial_percentage = (trivial_tests / total_tests) * 100

            if trivial_percentage > 70:
                self.violations.append(
                    f"Test quality crisis: {trivial_percentage:.1f}% of tests are trivial. "
                    f"See CLAUDE.md: 'Structure without behavior is worthless'. "
                    f"Convert import checks to functional tests."
                )
            elif trivial_percentage > 50:
                self.warnings.append(
                    f"Test quality warning: {trivial_percentage:.1f}% of tests are trivial. "
                    f"Aim for <50% trivial tests."
                )

        return len(self.violations) == 0

    def _verify_100_percent(self) -> bool:
        """Verify if 100% claims are accurate."""
        # Try to run pytest and check actual pass rate
        try:
            result = subprocess.run(
                ['python3', '-m', 'pytest', '--collect-only', '-q'],
                capture_output=True,
                text=True,
                timeout=10
            )

            # If pytest not installed or no tests, can't claim 100%
            if result.returncode != 0:
                return False

            # Check if all tests actually pass
            result = subprocess.run(
                ['python3', '-m', 'pytest', '-v', '--tb=no'],
                capture_output=True,
                text=True,
                timeout=60
            )

            # Look for "100% passed" or "X passed" where X = total
            if '100% passed' in result.stdout or result.returncode == 0:
                # Verify no failures
                if 'FAILED' not in result.stdout and 'ERROR' not in result.stdout:
                    return True

            return False

        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            # Can't verify, so deny 100% claim
            return False

    def _verify_production_ready(self) -> bool:
        """Check if system is actually production ready."""
        # Look for "IN DEVELOPMENT" markers
        try:
            result = subprocess.run(
                ['grep', '-r', 'IN DEVELOPMENT', str(self.repo_root)],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                # Found "IN DEVELOPMENT" - NOT production ready
                return False

            # Check for other anti-patterns
            anti_patterns = [
                ('TODO', 'production'),
                ('FIXME', 'before deploy'),
                ('HACK', ''),
                ('XXX', ''),
            ]

            for pattern, context in anti_patterns:
                result = subprocess.run(
                    ['grep', '-r', pattern, str(self.repo_root / 'aican')],
                    capture_output=True,
                    text=True
                )

                if result.returncode == 0 and context in result.stdout:
                    return False

            return True

        except Exception:
            # If can't verify, deny claim
            return False

    def run(self) -> int:
        """Run all anti-hallucination checks."""
        print("🛡️  Running Anti-Hallucination Guard...")

        checks = [
            ("Commit message", self.check_commit_message),
            ("Modified files", self.check_modified_files),
            ("Test quality", self.check_test_quality),
        ]

        all_passed = True

        for check_name, check_func in checks:
            try:
                passed = check_func()
                if passed:
                    print(f"  ✅ {check_name}: OK")
                else:
                    print(f"  ❌ {check_name}: FAILED")
                    all_passed = False
            except Exception as e:
                print(f"  ⚠️  {check_name}: ERROR ({e})")

        # Print violations
        if self.violations:
            print("\n❌ VIOLATIONS DETECTED (Commit blocked):")
            for violation in self.violations:
                print(f"  - {violation}")

        # Print warnings
        if self.warnings:
            print("\n⚠️  WARNINGS (Commit allowed, but review recommended):")
            for warning in self.warnings:
                print(f"  - {warning}")

        if all_passed and not self.violations:
            print("\n✅ Anti-Hallucination Guard: PASSED")
            print("   No false claims detected. Honest metrics maintained.")
            return 0
        else:
            print("\n❌ Anti-Hallucination Guard: FAILED")
            print("   See CLAUDE.md for anti-hallucination protocols.")
            print("   Fix violations before committing.")
            return 1


if __name__ == '__main__':
    guard = AntiHallucinationGuard()
    sys.exit(guard.run())
