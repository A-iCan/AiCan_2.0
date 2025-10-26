#!/usr/bin/env python3
"""
Integration test for auto-merge worker (dry-run mode)
Tests the worker against mock PR data without actually merging
"""
import json
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Prevent main() from running during import
os.environ.setdefault("TARGET_REPO", "test/test")
os.environ.setdefault("INSTALLATION_TOKEN", "test_token")

# Import worker components
import importlib.util

spec = importlib.util.spec_from_file_location(
    "auto_merge_worker",
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "scripts",
        "auto_merge_safe_prs.py",
    ),
)
auto_merge_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auto_merge_module)

AutoMergeWorker = auto_merge_module.AutoMergeWorker


def create_mock_pr(number, title, body, additions, deletions, head_sha):
    """Create a mock PR object"""
    return {
        "number": number,
        "title": title,
        "body": body,
        "additions": additions,
        "deletions": deletions,
        "head": {"sha": head_sha},
    }


def test_worker_dry_run():
    """Test the auto-merge worker in dry-run mode"""
    print("=" * 60)
    print("Auto-merge Worker Integration Test (Dry-run)")
    print("=" * 60)

    # Create mock PRs
    prs = [
        # PR #1: Safe docs change with AGENT_META
        create_mock_pr(
            1,
            "docs: Update README",
            """Update documentation

<!--AGENT_META-->{"confidence": 0.99, "lines_changed": 20, "agent_id": "test"}<!--/AGENT_META-->""",
            15,
            5,
            "abc123",
        ),
        # PR #2: Unsafe .github change
        create_mock_pr(
            2,
            "ci: Update workflow",
            """Update CI workflow

<!--AGENT_META-->{"confidence": 0.99, "lines_changed": 10, "agent_id": "test"}<!--/AGENT_META-->""",
            8,
            2,
            "def456",
        ),
        # PR #3: Too many lines
        create_mock_pr(
            3,
            "docs: Major update",
            """Major documentation update

<!--AGENT_META-->{"confidence": 0.95, "lines_changed": 500, "agent_id": "test"}<!--/AGENT_META-->""",
            400,
            100,
            "ghi789",
        ),
        # PR #4: Low confidence
        create_mock_pr(
            4,
            "test: Add tests",
            """Add test coverage

<!--AGENT_META-->{"confidence": 0.70, "lines_changed": 30, "agent_id": "test"}<!--/AGENT_META-->""",
            25,
            5,
            "jkl012",
        ),
        # PR #5: Safe test change without metadata (fallback)
        create_mock_pr(5, "test: Small fix", "Fix test", 8, 2, "mno345"),
    ]

    # Mock file changes
    file_changes = {
        1: ["docs/README.md"],
        2: [".github/workflows/ci.yml"],
        3: ["docs/overview.md", "docs/api.md"],
        4: ["tests/test_feature.py"],
        5: ["tests/test_small.py"],
    }

    # Mock check runs (all success)
    check_runs = {
        "check_runs": [
            {"conclusion": "success"},
            {"conclusion": "success"},
        ]
    }

    # Create worker instance
    worker = AutoMergeWorker(
        repo="teano-uTTu-9788/AiCan_2.0", token="mock_token", dry_run=True
    )

    # Mock API calls
    with patch.object(worker, "get_open_prs", return_value=prs):
        with patch.object(
            worker, "get_pr_files", side_effect=lambda pr_num: file_changes[pr_num]
        ):
            with patch.object(worker, "get_pr_checks", return_value=check_runs["check_runs"]):
                results = worker.process_prs()

    # Analyze results
    print("\n" + "=" * 60)
    print("Results Summary:")
    print("=" * 60)
    print(f"Total PRs evaluated: {len(results)}")

    for result in results:
        pr_num = result["pr_number"]
        should_merge = result["should_merge"]
        score = result["score"]
        status = "✅ MERGE" if should_merge else "⏸️  PENDING"
        print(f"\nPR #{pr_num}: {status}")
        print(f"  Score: {score:.3f}")
        print(f"  Safe: {result['is_safe']}")
        print(f"  Checks: {result['checks_green']}")
        print(f"  Paths: {result['changed_paths']}")

    # Validate expectations
    assert results[0]["should_merge"] == True, "PR #1 should be merged (safe docs)"
    assert results[1]["should_merge"] == False, "PR #2 should not be merged (.github/)"
    assert results[2]["should_merge"] == False, "PR #3 should not be merged (too many lines)"
    assert results[3]["should_merge"] == False, "PR #4 should not be merged (low confidence)"
    assert results[4]["should_merge"] == True, "PR #5 should be merged (fallback, small)"

    print("\n" + "=" * 60)
    print("✅ All integration tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_worker_dry_run()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
