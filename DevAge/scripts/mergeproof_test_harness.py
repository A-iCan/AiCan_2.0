#!/usr/bin/env python3
"""
MergeProof Test Harness v0.2

Runs pytest, parses summary, and writes metrics to JSON so we have
real, non-zero evaluation data for internal case studies.
"""

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

# Match pytest summary lines - handle various formats
# Pattern matches: "============= 2 failed, 85 passed, 4 skipped, 24 warnings in 6.63s ============="
# Use a more flexible pattern that captures numbers before keywords
# Note: errors may not always be present, so make it optional
SUMMARY_RE = re.compile(
    r".*?(?P<failed>\d+)\s+failed.*?(?P<passed>\d+)\s+passed.*?(?P<skipped>\d+)\s+skipped.*?(?:(?P<errors>\d+)\s+error.*?)?in\s+(?P<duration>[\d\.]+)s"
)

# Match collection summary (when tests are collected but not run, or collection errors)
COLLECTION_RE = re.compile(
    r"(?P<collected>\d+)\s+test.*collected"
    r"(?:,\s*(?P<errors>\d+)\s+error)?"
    r".*in\s+(?P<duration>[\d\.]+)s"
)

# Match short summary format (when pytest stops early)
SHORT_SUMMARY_RE = re.compile(
    r"(?P<warnings>\d+)\s+warnings?"
    r"(?:,\s*(?P<errors>\d+)\s+error)?"
    r".*in\s+(?P<duration>[\d\.]+)s"
)


def run_pytest(args: Optional[list] = None, collect_only: bool = False) -> tuple[int, str, str]:
    """Run pytest and capture stdout/stderr."""
    cmd = ["python3", "-m", "pytest", "-v", "--tb=no"]
    if collect_only:
        cmd.append("--collect-only")
        cmd.append("-q")
    else:
        # When actually running tests, ensure we get a summary
        cmd.append("--tb=short")  # Better for parsing summary
    if args:
        cmd.extend(args)
    else:
        # Default: run all tests
        cmd.append("tests/")

    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=300,  # 5 minute timeout
    )
    return proc.returncode, proc.stdout, proc.stderr


def parse_summary(stdout: str) -> Dict[str, Any]:
    """
    Parse the pytest summary line from stdout.

    Raises ValueError if we can't find a summary line.
    """
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    # Search from the bottom up; summary is usually near the end
    for line in reversed(lines):
        # Try full summary first (with passed/failed/skipped)
        m = SUMMARY_RE.search(line)
        if m:
            passed = int(m.group("passed") or 0)
            failed = int(m.group("failed") or 0)
            skipped = int(m.group("skipped") or 0)
            errors = int(m.group("errors") or 0)
            duration = float(m.group("duration"))
            total = passed + failed + skipped + errors
            if total == 0:
                raise ValueError("Parsed summary but total tests is 0.")
            return {
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "errors": errors,
                "total": total,
                "duration_seconds": duration,
                "pass_rate": passed / total if total > 0 else 0.0,
                "failure_rate": (failed + errors) / total if total > 0 else 0.0,
            }
        
        # Try collection-only summary (when tests collected but not run)
        m = COLLECTION_RE.search(line)
        if m:
            collected = int(m.group("collected"))
            errors = int(m.group("errors") or 0)
            duration = float(m.group("duration"))
            # If only collection, treat as all skipped
            return {
                "passed": 0,
                "failed": 0,
                "skipped": collected - errors,
                "errors": errors,
                "total": collected,
                "duration_seconds": duration,
                "pass_rate": 0.0,
                "failure_rate": errors / collected if collected > 0 else 0.0,
            }
        
        # Try short summary format (when pytest stops early)
        m = SHORT_SUMMARY_RE.search(line)
        if m:
            errors = int(m.group("errors") or 0)
            duration = float(m.group("duration"))
            # Short summary means we don't have full counts, use collection count if available
            # This is a fallback - prefer full summary
            return {
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "errors": errors,
                "total": errors,  # Minimal info
                "duration_seconds": duration,
                "pass_rate": 0.0,
                "failure_rate": 1.0 if errors > 0 else 0.0,
            }

    # Last resort: look for collection count in any line
    for line in lines:
        m = re.search(r"(\d+)\s+test.*collected", line)
        if m:
            collected = int(m.group(1))
            return {
                "passed": 0,
                "failed": 0,
                "skipped": collected,
                "errors": 0,
                "total": collected,
                "duration_seconds": 0.0,
                "pass_rate": 0.0,
                "failure_rate": 0.0,
            }

    raise ValueError("Could not find pytest summary line in output.")


def write_metrics(metrics: Dict[str, Any], path: Path) -> None:
    """Write metrics to JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, sort_keys=True)


def main() -> int:
    import argparse
    
    parser = argparse.ArgumentParser(description="MergeProof Test Harness v0.2")
    parser.add_argument(
        "--output",
        type=Path,
        help="Output JSON path (default: DevAge/monetization/_generated/mergeproof_test_run.json)"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print human-readable summary"
    )
    args = parser.parse_args()
    
    # 1. First, collect tests to get accurate count (even with errors)
    collect_exit, collect_stdout, collect_stderr = run_pytest(collect_only=True)
    collection_metrics = None
    
    # Parse collection output - look for "X tests collected" pattern
    combined_collect = collect_stdout + "\n" + collect_stderr
    for line in combined_collect.splitlines():
        if "collect" not in line.lower() and "found" not in line.lower():
            continue
        # Match patterns like "collected 1457 items / 1 error" or "1457 tests collected"
        m = re.search(r"(?:collected|found)?\s*(\d+)\s+(?:test|tests|item|items)\s*(?:collected)?", line, re.IGNORECASE)
        if m:
            collected_count = int(m.group(1))
            # Count errors if present
            error_match = re.search(r"(\d+)\s+error", line, re.IGNORECASE)
            error_count = int(error_match.group(1)) if error_match else 0
            collection_metrics = {
                "passed": 0,
                "failed": 0,
                "skipped": collected_count - error_count,
                "errors": error_count,
                "total": collected_count,
                "duration_seconds": 0.0,
                "pass_rate": 0.0,
                "failure_rate": error_count / collected_count if collected_count > 0 else 0.0,
            }
            break
    
    # Fallback: try parse_summary if collection_metrics not set
    if not collection_metrics:
        try:
            collection_metrics = parse_summary(collect_stdout)
        except ValueError:
            pass  # Will use full run metrics
    
    # 2. Run pytest. Adjust args to narrow scope if needed.
    exit_code, stdout, stderr = run_pytest()

    try:
        test_metrics = parse_summary(stdout)
        # If pytest bailed before running tests, prefer collection counts
        if (
            collection_metrics
            and collection_metrics.get("total", 0) > test_metrics.get("total", 0)
        ):
            errors = test_metrics.get("errors", 0)
            combined = collection_metrics.copy()
            combined["errors"] = errors or combined.get("errors", 0)
            combined["skipped"] = max(
                0, combined["total"] - (combined["passed"] + combined["failed"] + combined["errors"])
            )
            combined["pass_rate"] = (
                combined["passed"] / combined["total"] if combined["total"] > 0 else 0.0
            )
            combined["failure_rate"] = (
                (combined["failed"] + combined["errors"]) / combined["total"]
                if combined["total"] > 0 else 0.0
            )
            test_metrics = combined
    except ValueError as e:
        # If full run failed to parse, try using collection metrics
        if collection_metrics:
            test_metrics = collection_metrics.copy()
            test_metrics["passed"] = 0
            test_metrics["failed"] = 0
            test_metrics["pass_rate"] = 0.0
            test_metrics["failure_rate"] = (
                test_metrics.get("errors", 0) / test_metrics["total"]
                if test_metrics["total"] > 0 else 0.0
            )
        else:
            sys.stderr.write(f"[mergeproof-harness] ERROR: {e}\n")
            sys.stderr.write("----- pytest stdout -----\n")
            sys.stderr.write(stdout)
            sys.stderr.write("\n----- pytest stderr -----\n")
            sys.stderr.write(stderr)
            return 1

    now = datetime.now(timezone.utc).isoformat()

    metrics: Dict[str, Any] = {
        "run_id": f"mergeproof-{now}",
        "timestamp": now,
        "pytest_exit_code": exit_code,
        **test_metrics,
    }

    # 2. Persist metrics for case-study + agents
    metrics_path = args.output if args.output else Path("DevAge/monetization/_generated/mergeproof_test_run.json")
    write_metrics(metrics, metrics_path)

    # 3. Human-readable summary (always print, but respect --summary flag for detailed output)
    if args.summary:
        print("=== MergeProof Test Harness Summary (v0.2) ===")
    else:
        print("=== MergeProof Test Harness Summary (v0.2) ===")
    print(f"Total tests:  {metrics['total']}")
    print(f"Passed:       {metrics['passed']}")
    print(f"Failed:       {metrics['failed']}")
    print(f"Skipped:      {metrics['skipped']}")
    print(f"Pass rate:    {metrics['pass_rate'] * 100:.1f}%")
    print(f"Failure rate: {metrics['failure_rate'] * 100:.1f}%")
    print(f"Duration:     {metrics['duration_seconds']:.1f}s")
    print(f"Pytest exit code: {metrics['pytest_exit_code']}")

    # IMPORTANT: Do NOT force a 0/1 here based on exit_code;
    # The harness is observational. CI can still fail on non-zero.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

