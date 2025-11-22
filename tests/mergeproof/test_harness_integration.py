"""
tests/mergeproof/test_harness_integration.py

These tests validate the minimal MergeProof kernel:
    - scripts/mergeproof_test_harness.py
    - aican/mergeproof/service.py

They are intentionally simple but MUST stay green before we sell anything.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
HARNESS_PATH = REPO_ROOT / "scripts" / "mergeproof_test_harness.py"
SUMMARY_PATH = REPO_ROOT / "DevAge" / "mergeproof_evals" / "latest_harness_summary.json"


@pytest.mark.smoke
def test_harness_script_exists():
    assert HARNESS_PATH.exists(), f"Missing {HARNESS_PATH}"


@pytest.mark.smoke
def test_harness_runs_and_produces_json():
    cmd = [sys.executable, str(HARNESS_PATH)]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    # We allow non-zero rc (tests might fail), but stdout must be JSON.
    assert proc.stdout.strip(), "Harness did not emit any stdout"
    data = json.loads(proc.stdout)
    assert "status" in data, "Harness summary missing 'status'"
    assert "returncode" in data, "Harness summary missing 'returncode'"
    assert isinstance(data["returncode"], int), "returncode must be int"

    # If tests passed, status should be 'pass'
    if data["returncode"] == 0:
        assert data["status"] == "pass"
    else:
        # Conservative: allow 'fail' or 'error'
        assert data["status"] in ("fail", "error")

    # Summary file should exist as a side effect (best-effort)
    assert SUMMARY_PATH.exists(), f"Expected summary at {SUMMARY_PATH}"


@pytest.mark.smoke
def test_service_run_harness():
    """Test that service.run_harness() works."""
    from aican.mergeproof.service import run_harness, HarnessRunResult

    result = run_harness()
    assert isinstance(result, HarnessRunResult)
    assert result.status in ("pass", "fail", "error")
    assert isinstance(result.returncode, int)
    assert result.summary_path == SUMMARY_PATH


@pytest.mark.smoke
def test_service_get_last_summary():
    """Test that service.get_last_summary() works."""
    from aican.mergeproof.service import get_last_summary, run_harness

    # First ensure a summary exists
    run_harness()

    summary = get_last_summary()
    # Summary may be None if file doesn't exist, but if it exists it should be valid
    if summary is not None:
        assert "status" in summary
        assert "returncode" in summary

