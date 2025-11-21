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

SUMMARY_RE = re.compile(
    r"(?P<passed>\d+)\s+passed"
    r"(?:,\s*(?P<failed>\d+)\s+failed)?"
    r"(?:,\s*(?P<skipped>\d+)\s+skipped)?"
    r".*in\s+(?P<duration>[\d\.]+)s"
)


def run_pytest(args: Optional[list] = None) -> tuple[int, str, str]:
    """Run pytest and capture stdout/stderr."""
    cmd = ["python3", "-m", "pytest"]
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
        m = SUMMARY_RE.search(line)
        if m:
            passed = int(m.group("passed"))
            failed = int(m.group("failed") or 0)
            skipped = int(m.group("skipped") or 0)
            duration = float(m.group("duration"))
            total = passed + failed + skipped
            if total == 0:
                raise ValueError("Parsed summary but total tests is 0.")
            return {
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "total": total,
                "duration_seconds": duration,
                "pass_rate": passed / total,
                "failure_rate": failed / total,
            }

    raise ValueError("Could not find pytest summary line in output.")


def write_metrics(metrics: Dict[str, Any], path: Path) -> None:
    """Write metrics to JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, sort_keys=True)


def main() -> int:
    # 1. Run pytest. Adjust args to narrow scope if needed.
    exit_code, stdout, stderr = run_pytest()

    try:
        test_metrics = parse_summary(stdout)
    except ValueError as e:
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
    metrics_path = Path("DevAge/monetization/_generated/mergeproof_test_run.json")
    write_metrics(metrics, metrics_path)

    # 3. Human-readable summary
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

