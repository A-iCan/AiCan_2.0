#!/usr/bin/env python
"""
scripts/mergeproof_test_harness.py

Minimal MergeProof harness.

Role:
    - Run the repo's pytest suite (or a subset, later).
    - Emit a simple JSON summary with pass/fail + basic metadata.
    - Provide a stable CLI for other tools (MergeProof service, CU units).

Design:
    - Stdlib only.
    - No assumptions about CI provider.
    - Conservative: if pytest is missing or crashes, we treat that as failure.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any


REPO_ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = REPO_ROOT / "DevAge" / "mergeproof_evals" / "latest_harness_summary.json"


def run_pytest() -> Dict[str, Any]:
    """
    Run pytest for the entire repo.

    You can later narrow this (e.g., only tests/ or only specific markers),
    but for V1 we keep it simple: whole suite, -q mode.
    """
    cmd = [sys.executable, "-m", "pytest", "-q"]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return {
        "cmd": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def compute_summary(pytest_result: Dict[str, Any]) -> Dict[str, Any]:
    rc = pytest_result["returncode"]
    status = "pass" if rc == 0 else "fail"
    summary: Dict[str, Any] = {
        "mergeproof_harness_version": 1,
        "status": status,
        "returncode": rc,
        "cmd": pytest_result["cmd"],
        # We keep stdout/stderr for debugging; in a real SaaS you might strip / summarize.
        "stdout": pytest_result["stdout"],
        "stderr": pytest_result["stderr"],
    }
    return summary


def main() -> int:
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)

    pytest_result = run_pytest()
    summary = compute_summary(pytest_result)

    # Print for humans / calling scripts
    print(json.dumps(summary, indent=2))

    # Persist for later analysis
    try:
        SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    except Exception as exc:
        # Do not mask test failures just because writing the file failed
        print(f"WARNING: failed to write {SUMMARY_PATH}: {exc}", file=sys.stderr)

    # Adversarial: non-zero exit if tests failed or crashed
    return 0 if summary["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
