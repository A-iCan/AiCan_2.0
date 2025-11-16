"""
Smoke test for truth_probe.py

Ensures the truth probe can run and produce valid JSON output.
"""

import json
import subprocess
import sys
from pathlib import Path


def test_truth_probe_runs():
    """Test that truth_probe.py runs and produces valid JSON."""
    repo_root = Path(__file__).resolve().parent.parent
    truth_probe_path = repo_root / "tools" / "truth_probe.py"

    assert truth_probe_path.exists(), f"Truth probe not found at {truth_probe_path}"

    # Run the truth probe
    result = subprocess.run(
        [sys.executable, str(truth_probe_path)],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )

    # Should produce output even if some checks fail
    assert result.stdout, "Truth probe produced no output"

    # Parse JSON
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise AssertionError(f"Truth probe output is not valid JSON: {e}\nOutput: {result.stdout}")

    # Validate schema
    assert data.get("schema") == "truth_probe.v1", f"Invalid schema: {data.get('schema')}"
    assert "git" in data, "Missing git info"
    assert "modules" in data, "Missing modules info"
    assert "tests" in data, "Missing tests info"

    # Validate structure
    assert "aican.domain.models" in data["modules"], "Missing domain models check"
    assert "aican.monetization.offer_slots" in data["modules"], "Missing offer slots check"
    assert "collect_only" in data["tests"], "Missing pytest collection check"


def test_truth_probe_captures_git_info():
    """Test that truth probe captures git information."""
    repo_root = Path(__file__).resolve().parent.parent
    truth_probe_path = repo_root / "tools" / "truth_probe.py"

    result = subprocess.run(
        [sys.executable, str(truth_probe_path)],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )

    data = json.loads(result.stdout)
    git_info = data.get("git", {})

    # Should capture current commit SHA
    assert git_info.get("sha"), "Missing git SHA"
    assert len(git_info["sha"]) >= 7, "Git SHA too short"

    # Should capture branch
    assert git_info.get("branch"), "Missing git branch"
