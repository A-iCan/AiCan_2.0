"""Tests for the GitWorktreeManager utility."""

from __future__ import annotations

import subprocess
from pathlib import Path

from aican.agents.taa.git_worktree_manager import GitWorktreeManager, WorktreeHandle


def _run_git(args: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE)


def test_temporary_worktree_creates_isolated_branch(tmp_path):
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    _run_git(["init"], cwd=repo_path)
    _run_git(["config", "user.email", "test@example.com"], cwd=repo_path)
    _run_git(["config", "user.name", "Test User"], cwd=repo_path)

    (repo_path / "README.md").write_text("root", encoding="utf-8")
    _run_git(["add", "README.md"], cwd=repo_path)
    _run_git(["commit", "-m", "init"], cwd=repo_path)

    manager = GitWorktreeManager(repo_path, worktree_root=tmp_path / "worktrees")
    with manager.temporary_worktree(base_ref="HEAD") as handle:
        assert isinstance(handle, WorktreeHandle)
        assert handle.path.exists()

        worktree_branch = manager.run(["rev-parse", "--abbrev-ref", "HEAD"], cwd=handle.path)
        assert worktree_branch.stdout.strip() == handle.branch

        new_file = handle.path / "experiment.txt"
        new_file.write_text("experiment", encoding="utf-8")
        manager.run(["add", new_file.name], cwd=handle.path)
        manager.run(["commit", "-m", "experiment"], cwd=handle.path)

    # Worktree directory should be removed after the context manager exits.
    assert not handle.path.exists()

    # Branch should be deleted after cleanup.
    branch_list = manager.run(["branch", "--list", handle.branch]).stdout.strip()
    assert branch_list == ""
