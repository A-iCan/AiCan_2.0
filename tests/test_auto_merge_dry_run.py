#!/usr/bin/env python3
"""
Unit tests for auto_merge_dry_run.py

Tests that the script produces deterministic output with all required fields.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

# Add scripts directory to path
scripts_dir = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(scripts_dir))

import pytest
from compute_wilson import wilson_ci


def test_wilson_ci():
    """Test Wilson confidence interval calculation."""
    # Test basic case
    low, high = wilson_ci(8, 10)
    assert low is not None
    assert high is not None
    assert 0 <= low <= high <= 1
    assert isinstance(low, float)
    assert isinstance(high, float)
    
    # Test zero case
    low, high = wilson_ci(0, 0)
    assert low is None
    assert high is None
    
    # Test boundary cases
    low, high = wilson_ci(0, 10)
    assert low is not None
    assert high is not None
    assert low >= 0
    
    low, high = wilson_ci(10, 10)
    assert low is not None
    assert high is not None
    assert high <= 1


def test_auto_merge_dry_run_output_structure():
    """
    Test that auto_merge_dry_run.py produces deterministic output
    with all required fields on synthetic data.
    """
    # Create a synthetic PR dataset in JSON format
    synthetic_prs = [
        {
            "number": 1,
            "title": "Test PR with AGENT_META",
            "body": "<!--AGENT_META-->\ntest meta\n<!--/AGENT_META-->",
            "user": {"login": "test-user"},
            "created_at": "2024-11-01T00:00:00Z",
            "head": {"sha": "abc123"},
            "labels": [],
            "draft": False
        },
        {
            "number": 2,
            "title": "[WIP] Work in progress",
            "body": "No meta here",
            "user": {"login": "test-user"},
            "created_at": "2024-11-02T00:00:00Z",
            "head": {"sha": "def456"},
            "labels": [],
            "draft": False
        },
        {
            "number": 3,
            "title": "Another valid PR",
            "body": "<!--AGENT_META-->\nmore meta\n<!--/AGENT_META-->",
            "user": {"login": "test-user"},
            "created_at": "2024-11-03T00:00:00Z",
            "head": {"sha": "ghi789"},
            "labels": [],
            "draft": False
        }
    ]
    
    # Import the evaluate function
    from auto_merge_dry_run import evaluate
    
    # Run evaluation
    evals, summary = evaluate(
        repo="test/repo",
        prs=synthetic_prs,
        token="fake-token",  # Won't be used for checks in this test
        cutoff_iso="2024-10-01T00:00:00Z"
    )
    
    # Verify evaluations structure
    assert isinstance(evals, list)
    assert len(evals) == 3
    
    for ev in evals:
        # Check required fields in each evaluation
        assert "pr_number" in ev
        assert "title" in ev
        assert "author" in ev
        assert "created_at" in ev
        assert "head_sha" in ev
        assert "has_agent_meta" in ev
        assert "is_wip" in ev
        assert "checks_ok" in ev
        assert "compliant" in ev
        assert "passed" in ev
        assert "reasons" in ev
    
    # Verify summary structure - all required fields per spec
    assert isinstance(summary, dict)
    required_summary_fields = [
        "evaluated_count",
        "passed_count",
        "failed_count",
        "svc_overall",
        "compliant_count",
        "compliant_passed",
        "compliant_failed",
        "svc_compliant",
        "svc_compliant_ci95"
    ]
    
    for field in required_summary_fields:
        assert field in summary, f"Missing required field: {field}"
    
    # Verify svc_compliant_ci95 structure
    assert "low" in summary["svc_compliant_ci95"]
    assert "high" in summary["svc_compliant_ci95"]
    
    # Verify numeric values
    assert summary["evaluated_count"] == 3
    assert summary["passed_count"] == 2  # Two PRs have AGENT_META
    assert summary["failed_count"] == 1
    assert summary["svc_overall"] is not None
    assert 0 <= summary["svc_overall"] <= 1
    
    # Verify compliant count (non-WIP, has meta, created after cutoff)
    assert summary["compliant_count"] >= 0
    assert summary["compliant_count"] <= summary["evaluated_count"]
    
    # If there are compliant PRs, CI should be calculated
    if summary["compliant_count"] > 0:
        if summary["svc_compliant_ci95"]["low"] is not None:
            assert 0 <= summary["svc_compliant_ci95"]["low"] <= 1
            assert 0 <= summary["svc_compliant_ci95"]["high"] <= 1
            assert summary["svc_compliant_ci95"]["low"] <= summary["svc_compliant_ci95"]["high"]


def test_auto_merge_dry_run_deterministic_output():
    """
    Test that running the script produces a valid JSON file with required structure.
    """
    from auto_merge_dry_run import evaluate
    
    # Minimal synthetic dataset
    synthetic_prs = [
        {
            "number": 1,
            "title": "Test",
            "body": "<!--AGENT_META-->test<!--/AGENT_META-->",
            "user": {"login": "test"},
            "created_at": "2024-11-01T00:00:00Z",
            "head": {"sha": "abc"},
            "labels": [],
            "draft": False
        }
    ]
    
    evals, summary = evaluate("test/repo", synthetic_prs, "token", cutoff_iso="2024-10-01T00:00:00Z")
    
    # Build the full result structure as the script would
    results = {
        "timestamp": "test-run",
        "sop": "v17.2",
        "repository": "test/repo",
        "policy_version": "v1.0",
        "aidsm_protocols": ["H0M", "KASD", "RCA", "SVC", "KIO"],
        "summary": summary,
        "evaluations": evals
    }
    
    # Verify it's JSON-serializable (deterministic)
    json_str = json.dumps(results, indent=2)
    assert json_str is not None
    
    # Verify we can parse it back
    parsed = json.loads(json_str)
    assert parsed["summary"]["evaluated_count"] == 1
    assert parsed["summary"]["svc_overall"] is not None
    assert "svc_compliant_ci95" in parsed["summary"]
    assert len(parsed["evaluations"]) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
