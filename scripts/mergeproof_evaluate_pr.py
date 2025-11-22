#!/usr/bin/env python3
"""
mergeproof_evaluate_pr.py

Canonical MergeProof evaluation entrypoint for PR-level evaluation.

This script:
1. Runs pytest and captures test results
2. Converts pytest results to MergeProof CiRunInput format
3. Evaluates using MergeProof core algorithm (evaluate_ci_run)
4. Makes gate decision (decide_gate)
5. Returns exit code based on gate decision

This is the correct entrypoint for evaluating MergeProof as a CI audit product,
not just running pytest.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

# Add repo root to path for imports
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from aican.mergeproof.core.eval import evaluate_ci_run
from aican.mergeproof.core.gate import decide_gate
from aican.mergeproof.core.models import CiRunInput, TestCaseResult


def _parse_pytest_output(pytest_output: str, pytest_stderr: str) -> tuple[List[TestCaseResult], dict]:
    """
    Parse pytest output to extract test results.
    
    Returns:
        - List of TestCaseResult objects
        - Dict of metrics (total_tests, failed_tests, flake_rate, avg_duration_seconds)
    """
    tests: List[TestCaseResult] = []
    
    # Parse test results from pytest output
    # Format: "PASSED" or "FAILED" followed by test name
    passed_pattern = re.compile(r'^PASSED\s+(.+)$', re.MULTILINE)
    failed_pattern = re.compile(r'^FAILED\s+(.+)$', re.MULTILINE)
    skipped_pattern = re.compile(r'^SKIPPED\s+(.+)$', re.MULTILINE)
    
    # Extract passed tests
    for match in passed_pattern.finditer(pytest_output):
        test_name = match.group(1).strip()
        tests.append(TestCaseResult(
            name=test_name,
            status="passed",
            duration_seconds=0.0,  # pytest -q doesn't show durations
            flaky=False,
        ))
    
    # Extract failed tests
    for match in failed_pattern.finditer(pytest_output):
        test_name = match.group(1).strip()
        tests.append(TestCaseResult(
            name=test_name,
            status="failed",
            duration_seconds=0.0,
            flaky=False,
        ))
    
    # Extract skipped tests
    for match in skipped_pattern.finditer(pytest_output):
        test_name = match.group(1).strip()
        tests.append(TestCaseResult(
            name=test_name,
            status="skipped",
            duration_seconds=0.0,
            flaky=False,
        ))
    
    # Parse summary line: "14 passed in 21.84s" or "12 passed, 2 failed in 25.1s"
    # Also handles: "Interrupted: 26 errors during collection"
    summary_pattern = re.compile(
        r'(\d+)\s+passed(?:,\s+(\d+)\s+failed)?(?:,\s+(\d+)\s+skipped)?\s+in\s+([\d.]+)s'
    )
    collection_error_pattern = re.compile(
        r'(?:Interrupted|ERRORS?):\s+(\d+)\s+errors?\s+during\s+collection'
    )
    
    summary_match = summary_pattern.search(pytest_output)
    collection_error_match = collection_error_pattern.search(pytest_output + pytest_stderr)
    
    total_tests = 0
    failed_tests = 0
    flake_rate = 0.0  # Cannot determine from pytest -q output
    
    if collection_error_match:
        # Collection errors are critical failures
        error_count = int(collection_error_match.group(1))
        total_tests = error_count
        failed_tests = error_count
        
        # Add test result for collection error
        tests.append(TestCaseResult(
            name="collection_error",
            status="failed",
            duration_seconds=0.0,
            flaky=False,
        ))
        
        avg_duration = 0.0
    elif summary_match:
        passed_count = int(summary_match.group(1))
        failed_count = int(summary_match.group(2) or 0)
        skipped_count = int(summary_match.group(3) or 0)
        duration = float(summary_match.group(4))
        
        total_tests = passed_count + failed_count + skipped_count
        failed_tests = failed_count
        
        # Create simplified aggregate test results
        if passed_count > 0:
            tests.append(TestCaseResult(
                name=f"aggregate_passed_{passed_count}",
                status="passed",
                duration_seconds=duration / total_tests if total_tests > 0 else 0.0,
                flaky=False,
            ))
        
        if failed_count > 0:
            tests.append(TestCaseResult(
                name=f"aggregate_failed_{failed_count}",
                status="failed",
                duration_seconds=duration / total_tests if total_tests > 0 else 0.0,
                flaky=False,
            ))
        
        if skipped_count > 0:
            tests.append(TestCaseResult(
                name=f"aggregate_skipped_{skipped_count}",
                status="skipped",
                duration_seconds=0.0,
                flaky=False,
            ))
        
        avg_duration = duration / total_tests if total_tests > 0 else 0.0
    else:
        # No summary found - check for other error patterns
        if "ERROR" in pytest_stderr or "error" in pytest_stderr.lower():
            # Unknown error format - treat as failure
            total_tests = 1
            failed_tests = 1
            tests.append(TestCaseResult(
                name="unknown_error",
                status="failed",
                duration_seconds=0.0,
                flaky=False,
            ))
        avg_duration = 0.0
    
    metrics = {
        "total_tests": float(total_tests),
        "failed_tests": float(failed_tests),
        "flake_rate": flake_rate,
        "avg_duration_seconds": avg_duration,
    }
    
    return tests, metrics


def _run_pytest(repo_root: Path) -> tuple[str, str, int]:
    """Run pytest and capture output."""
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=no"]
    
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(repo_root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=300,  # 5 minute timeout
        )
        return proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired:
        return "", "pytest timed out after 300 seconds", 124
    except Exception as e:
        return "", f"Exception running pytest: {e}", 125


def _git_commit_sha(repo_root: Path) -> str:
    """Get current commit SHA."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8").strip()
    except Exception:
        return os.getenv("GITHUB_SHA", "unknown")


def _git_branch(repo_root: Path) -> str:
    """Get current branch."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8").strip()
    except Exception:
        return os.getenv("GITHUB_REF", "unknown").replace("refs/heads/", "")


def _detect_ci_metadata() -> dict:
    """Detect CI provider and PR number."""
    ci_provider = None
    workflow_name = "mergeproof-evaluate-pr"
    run_id = "local"
    
    if os.getenv("GITHUB_ACTIONS") == "true":
        ci_provider = "github-actions"
        workflow_name = os.getenv("GITHUB_WORKFLOW", workflow_name)
        run_id = os.getenv("GITHUB_RUN_ID", run_id)
    
    return {
        "provider": ci_provider or "local",
        "workflow_name": workflow_name,
        "run_id": run_id,
    }


def main() -> int:
    """Main entrypoint: evaluate PR using MergeProof core algorithm."""
    ci_meta = _detect_ci_metadata()
    commit_sha = _git_commit_sha(REPO_ROOT)
    branch = _git_branch(REPO_ROOT)
    
    # Step 1: Run pytest
    pytest_stdout, pytest_stderr, pytest_rc = _run_pytest(REPO_ROOT)
    
    # Stream pytest output for visibility
    sys.stdout.write(pytest_stdout)
    sys.stderr.write(pytest_stderr)
    
    # Step 2: Parse pytest output into MergeProof format
    try:
        tests, metrics = _parse_pytest_output(pytest_stdout, pytest_stderr)
    except Exception as e:
        print(f"[MergeProof Evaluate] ERROR parsing pytest output: {e}", file=sys.stderr)
        return 125
    
    # Step 3: Create CiRunInput
    ci_input = CiRunInput(
        repo="A-iCan/AiCan_2.0",
        commit_sha=commit_sha,
        branch=branch,
        provider=ci_meta["provider"],
        workflow_name=ci_meta["workflow_name"],
        run_id=ci_meta["run_id"],
        tests=tests,
        metrics=metrics,
    )
    
    # Step 4: Evaluate using MergeProof core algorithm
    try:
        analysis = evaluate_ci_run(ci_input)
    except Exception as e:
        print(f"[MergeProof Evaluate] ERROR in evaluate_ci_run: {e}", file=sys.stderr)
        return 125
    
    # Step 5: Make gate decision
    try:
        decision = decide_gate(analysis)
    except Exception as e:
        print(f"[MergeProof Evaluate] ERROR in decide_gate: {e}", file=sys.stderr)
        return 125
    
    # Step 6: Output decision and return exit code
    decision_dict = decision.to_dict()
    print("\n[MergeProof Evaluate] Gate Decision:", file=sys.stderr)
    print(json.dumps(decision_dict, indent=2), file=sys.stderr)
    
    if not decision.allow:
        print(f"\n[MergeProof Evaluate] BLOCKING: {decision.reason}", file=sys.stderr)
        return 1
    
    print(f"\n[MergeProof Evaluate] ALLOWING: {decision.reason}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

