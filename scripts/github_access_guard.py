#!/usr/bin/env python3
"""
GitHub Access Guard - Robust GitHub connectivity validation and fallback

This script prevents the ChatGPT agent failure scenario by:
1. Detecting environment (local proxy vs public API)
2. Validating authentication methods
3. Providing fallback mechanisms
4. Implementing retry logic with exponential backoff
5. Comprehensive error handling and logging

Architecture inspired by:
- AWS AgentCore Identity (multi-provider auth)
- Google A2A protocol (standardized communication)
- Microsoft Agent Framework (fail-closed design)
- xAI Grok 4 (multi-agent fallback logic)

Usage:
    python3 scripts/github_access_guard.py --validate
    python3 scripts/github_access_guard.py --test-operation list-prs
    python3 scripts/github_access_guard.py --auto-fix
"""

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple


class AuthMethod(Enum):
    """GitHub authentication methods"""
    LOCAL_PROXY = "local_proxy"  # Claude Code local proxy
    GH_CLI = "gh_cli"  # GitHub CLI with token
    GITHUB_TOKEN = "github_token"  # GITHUB_TOKEN env var
    GIT_CREDENTIAL = "git_credential"  # git credential helper
    NONE = "none"  # No auth detected


class ConnectivityStatus(Enum):
    """Connectivity status levels"""
    FULL = "full"  # All operations available
    LIMITED = "limited"  # Read-only or degraded
    FAILED = "failed"  # No connectivity
    UNKNOWN = "unknown"  # Not yet tested


@dataclass
class GitHubAccessReport:
    """Comprehensive access validation report"""
    timestamp: str
    environment: str
    auth_methods: List[AuthMethod]
    primary_auth: Optional[AuthMethod]
    connectivity: ConnectivityStatus
    git_remote: Optional[str]
    gh_cli_available: bool
    can_read: bool
    can_write: bool
    can_create_pr: bool
    errors: List[str]
    warnings: List[str]
    recommendations: List[str]


class GitHubAccessGuard:
    """Robust GitHub access validation and fallback handler"""

    def __init__(self, verbose: bool = False, auto_fix: bool = False):
        self.verbose = verbose
        self.auto_fix = auto_fix
        self.max_retries = 4
        self.base_delay = 2.0  # seconds

    def log(self, msg: str, level: str = "INFO") -> None:
        """Structured logging"""
        if not self.verbose and level == "DEBUG":
            return

        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        prefix = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "ERROR": "❌",
            "WARN": "⚠️",
            "DEBUG": "🔍"
        }.get(level, "•")
        print(f"{prefix} [{timestamp}] [{level}] {msg}", flush=True)

    def run_cmd(self, cmd: str, timeout: int = 30) -> Tuple[int, str, str]:
        """Execute command with timeout and error handling"""
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            return proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired:
            return 124, "", f"Command timed out after {timeout}s"
        except Exception as e:
            return 1, "", str(e)

    def run_with_retry(self, cmd: str, operation: str) -> Tuple[int, str, str]:
        """Execute command with exponential backoff retry logic"""
        for attempt in range(self.max_retries):
            code, out, err = self.run_cmd(cmd)

            if code == 0:
                if attempt > 0:
                    self.log(f"✅ {operation} succeeded on attempt {attempt + 1}", "SUCCESS")
                return code, out, err

            # Check if error is retryable (network issues)
            if any(keyword in err.lower() for keyword in [
                "network", "timeout", "connection", "502", "503", "504"
            ]):
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    self.log(
                        f"⚠️ {operation} failed (attempt {attempt + 1}/{self.max_retries}), "
                        f"retrying in {delay}s...",
                        "WARN"
                    )
                    time.sleep(delay)
                    continue

            # Non-retryable error
            break

        return code, out, err

    def detect_git_remote(self) -> Optional[str]:
        """Detect git remote URL and type"""
        code, out, err = self.run_cmd("git remote get-url origin 2>&1")
        if code != 0:
            self.log("No git remote configured", "WARN")
            return None

        remote_url = out.strip()
        self.log(f"🔍 Git remote: {remote_url}", "DEBUG")
        return remote_url

    def detect_auth_methods(self) -> List[AuthMethod]:
        """Detect all available authentication methods"""
        methods = []

        # Check for local proxy (Claude Code)
        remote = self.detect_git_remote()
        if remote and "127.0.0.1" in remote and "local_proxy" in remote:
            methods.append(AuthMethod.LOCAL_PROXY)
            self.log("✅ Detected local proxy authentication", "SUCCESS")

        # Check for gh CLI
        code, out, err = self.run_cmd("gh auth status 2>&1")
        if code == 0:
            methods.append(AuthMethod.GH_CLI)
            self.log("✅ Detected gh CLI authentication", "SUCCESS")
        else:
            self.log(f"⚠️ gh CLI not authenticated: {err[:200]}", "WARN")

        # Check for GITHUB_TOKEN env var
        if os.getenv("GITHUB_TOKEN"):
            methods.append(AuthMethod.GITHUB_TOKEN)
            self.log("✅ Detected GITHUB_TOKEN environment variable", "SUCCESS")

        # Check for git credential helper
        code, out, err = self.run_cmd("git config credential.helper")
        if code == 0 and out.strip():
            methods.append(AuthMethod.GIT_CREDENTIAL)
            self.log(f"✅ Detected git credential helper: {out.strip()}", "SUCCESS")

        if not methods:
            methods.append(AuthMethod.NONE)
            self.log("❌ No authentication methods detected", "ERROR")

        return methods

    def test_git_operations(self) -> Tuple[bool, List[str]]:
        """Test basic git operations"""
        errors = []

        # Test fetch
        self.log("Testing git fetch...", "DEBUG")
        code, out, err = self.run_with_retry(
            "git fetch origin --dry-run 2>&1",
            "git fetch"
        )
        if code != 0:
            errors.append(f"git fetch failed: {err[:200]}")

        # Test read (list branches)
        self.log("Testing git ls-remote...", "DEBUG")
        code, out, err = self.run_with_retry(
            "git ls-remote --heads origin 2>&1",
            "git ls-remote"
        )
        if code != 0:
            errors.append(f"git ls-remote failed: {err[:200]}")

        return len(errors) == 0, errors

    def test_gh_cli_operations(self) -> Tuple[bool, bool, List[str]]:
        """Test gh CLI operations - returns (can_read, can_write, errors)"""
        errors = []
        can_read = False
        can_write = False

        # Test read (list PRs)
        self.log("Testing gh pr list...", "DEBUG")
        code, out, err = self.run_with_retry(
            "gh pr list --limit 1 --json number 2>&1",
            "gh pr list"
        )
        if code == 0:
            can_read = True
        else:
            errors.append(f"gh pr list failed: {err[:200]}")

        # Test write capability (check permissions, don't actually create)
        self.log("Testing gh api permissions...", "DEBUG")
        code, out, err = self.run_cmd(
            "gh api /repos/:owner/:repo --jq '.permissions' 2>&1"
        )
        if code == 0:
            try:
                perms = json.loads(out)
                can_write = perms.get("push", False) or perms.get("admin", False)
            except json.JSONDecodeError:
                pass

        return can_read, can_write, errors

    def validate_access(self) -> GitHubAccessReport:
        """Comprehensive access validation"""
        self.log("🔒 Starting GitHub Access Validation", "INFO")

        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        environment = os.getenv("GITHUB_ACTIONS", "local")

        # Detect authentication methods
        auth_methods = self.detect_auth_methods()
        primary_auth = auth_methods[0] if auth_methods else None

        # Detect git remote
        git_remote = self.detect_git_remote()

        # Test git operations
        git_ok, git_errors = self.test_git_operations()

        # Test gh CLI
        gh_cli_available = AuthMethod.GH_CLI in auth_methods
        can_read_gh, can_write_gh, gh_errors = (
            self.test_gh_cli_operations() if gh_cli_available else (False, False, [])
        )

        # Determine connectivity status
        errors = git_errors + gh_errors
        warnings = []
        recommendations = []

        if git_ok and can_read_gh:
            connectivity = ConnectivityStatus.FULL
        elif git_ok:
            connectivity = ConnectivityStatus.LIMITED
            warnings.append("gh CLI not available - limited to git operations")
            recommendations.append("Install and authenticate gh CLI for full functionality")
        else:
            connectivity = ConnectivityStatus.FAILED
            recommendations.append("Fix authentication issues before proceeding")

        # Environment-specific recommendations
        if primary_auth == AuthMethod.LOCAL_PROXY:
            recommendations.append(
                "Running in Claude Code environment - "
                "external agents cannot access this proxy"
            )
            recommendations.append(
                "For external access, provide GITHUB_TOKEN or use gh CLI"
            )

        if primary_auth == AuthMethod.NONE:
            errors.append("No authentication method available")
            recommendations.append("Set up authentication: gh auth login OR set GITHUB_TOKEN")

        report = GitHubAccessReport(
            timestamp=timestamp,
            environment=environment,
            auth_methods=auth_methods,
            primary_auth=primary_auth,
            connectivity=connectivity,
            git_remote=git_remote,
            gh_cli_available=gh_cli_available,
            can_read=git_ok or can_read_gh,
            can_write=can_write_gh,
            can_create_pr=can_write_gh,
            errors=errors,
            warnings=warnings,
            recommendations=recommendations
        )

        return report

    def print_report(self, report: GitHubAccessReport) -> None:
        """Print formatted validation report"""
        print("\n" + "=" * 80)
        print("GitHub Access Validation Report")
        print("=" * 80)
        print(f"Timestamp:    {report.timestamp}")
        print(f"Environment:  {report.environment}")
        print(f"Connectivity: {report.connectivity.value.upper()}")
        print(f"Git Remote:   {report.git_remote or 'N/A'}")
        print()

        print("Authentication Methods:")
        if report.auth_methods:
            for method in report.auth_methods:
                prefix = "✅" if method != AuthMethod.NONE else "❌"
                primary = " (PRIMARY)" if method == report.primary_auth else ""
                print(f"  {prefix} {method.value}{primary}")
        else:
            print("  ❌ No authentication detected")
        print()

        print("Capabilities:")
        print(f"  {'✅' if report.can_read else '❌'} Read operations")
        print(f"  {'✅' if report.can_write else '❌'} Write operations")
        print(f"  {'✅' if report.can_create_pr else '❌'} Create PRs")
        print(f"  {'✅' if report.gh_cli_available else '❌'} gh CLI available")
        print()

        if report.errors:
            print("Errors:")
            for error in report.errors:
                print(f"  ❌ {error}")
            print()

        if report.warnings:
            print("Warnings:")
            for warning in report.warnings:
                print(f"  ⚠️  {warning}")
            print()

        if report.recommendations:
            print("Recommendations:")
            for rec in report.recommendations:
                print(f"  💡 {rec}")
            print()

        print("=" * 80)

    def auto_fix_access(self) -> bool:
        """Attempt to auto-fix authentication issues"""
        self.log("🔧 Attempting to auto-fix authentication...", "INFO")

        report = self.validate_access()

        if report.connectivity == ConnectivityStatus.FULL:
            self.log("✅ No fixes needed - connectivity is fully operational", "SUCCESS")
            return True

        # Try to set up gh CLI if available but not authenticated
        code, out, err = self.run_cmd("which gh")
        if code == 0 and AuthMethod.GH_CLI not in report.auth_methods:
            self.log("🔧 gh CLI is installed but not authenticated", "INFO")
            self.log("💡 Run: gh auth login", "INFO")
            return False

        # Check if GITHUB_TOKEN can be used
        if not os.getenv("GITHUB_TOKEN"):
            self.log("💡 Set GITHUB_TOKEN environment variable for authentication", "INFO")
            return False

        self.log("⚠️  Unable to auto-fix - manual intervention required", "WARN")
        return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GitHub Access Guard - Robust connectivity validation"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate GitHub access and print report"
    )
    parser.add_argument(
        "--auto-fix",
        action="store_true",
        help="Attempt to automatically fix authentication issues"
    )
    parser.add_argument(
        "--test-operation",
        choices=["list-prs", "list-issues", "fetch", "status"],
        help="Test a specific GitHub operation"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output report in JSON format"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    guard = GitHubAccessGuard(verbose=args.verbose, auto_fix=args.auto_fix)

    if args.auto_fix:
        success = guard.auto_fix_access()
        sys.exit(0 if success else 1)

    if args.test_operation:
        guard.log(f"Testing operation: {args.test_operation}", "INFO")

        if args.test_operation == "list-prs":
            code, out, err = guard.run_with_retry(
                "gh pr list --limit 5 --json number,title,state",
                "list PRs"
            )
        elif args.test_operation == "list-issues":
            code, out, err = guard.run_with_retry(
                "gh issue list --limit 5 --json number,title,state",
                "list issues"
            )
        elif args.test_operation == "fetch":
            code, out, err = guard.run_with_retry(
                "git fetch origin --dry-run",
                "fetch"
            )
        elif args.test_operation == "status":
            code, out, err = guard.run_cmd("git status")

        print(out)
        if code != 0:
            print(err, file=sys.stderr)
        sys.exit(code)

    # Default: validate and print report
    report = guard.validate_access()

    if args.json:
        print(json.dumps({
            "timestamp": report.timestamp,
            "environment": report.environment,
            "auth_methods": [m.value for m in report.auth_methods],
            "primary_auth": report.primary_auth.value if report.primary_auth else None,
            "connectivity": report.connectivity.value,
            "git_remote": report.git_remote,
            "gh_cli_available": report.gh_cli_available,
            "can_read": report.can_read,
            "can_write": report.can_write,
            "can_create_pr": report.can_create_pr,
            "errors": report.errors,
            "warnings": report.warnings,
            "recommendations": report.recommendations
        }, indent=2))
    else:
        guard.print_report(report)

    # Exit code based on connectivity
    if report.connectivity == ConnectivityStatus.FULL:
        sys.exit(0)
    elif report.connectivity == ConnectivityStatus.LIMITED:
        sys.exit(1)
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()
