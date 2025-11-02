"""Utilities for managing isolated git worktrees for TAA experiments."""

from __future__ import annotations

import shutil
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional
from uuid import uuid4


class GitWorktreeManagerError(RuntimeError):
    """Raised when worktree operations fail."""


@dataclass(frozen=True)
class WorktreeHandle:
    """Represents an active git worktree."""

    path: Path
    branch: str


class GitWorktreeManager:
    """Manage temporary git worktrees for autonomous experiments."""

    def __init__(
        self,
        repo_path: str | Path,
        *,
        worktree_root: str | Path | None = None,
    ) -> None:
        self._repo_path = Path(repo_path).resolve()
        if not self._repo_path.exists():
            raise GitWorktreeManagerError(f"Repository path does not exist: {self._repo_path}")

        try:
            self._run_git(("rev-parse", "--is-inside-work-tree"))
        except subprocess.CalledProcessError as exc:  # pragma: no cover - defensive
            raise GitWorktreeManagerError(
                f"Path is not a git repository: {self._repo_path}"
            ) from exc

        if worktree_root is None:
            self._worktree_root = self._repo_path / ".taa_worktrees"
        else:
            self._worktree_root = Path(worktree_root).resolve()
        self._worktree_root.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def temporary_worktree(
        self,
        *,
        base_ref: str = "HEAD",
        branch_name: Optional[str] = None,
        create_branch: bool = True,
        cleanup_branch: bool = True,
        worktree_name: Optional[str] = None,
    ) -> Iterator[WorktreeHandle]:
        """Create a temporary worktree and clean it up when finished.

        Parameters
        ----------
        base_ref:
            Git ref to branch from. Defaults to ``HEAD``.
        branch_name:
            Name of the branch to create/use for the worktree. If omitted, a
            unique branch name is generated automatically.
        create_branch:
            When ``True`` (default) a new branch is created from ``base_ref``.
            When ``False`` the provided ``branch_name`` is used as-is.
        cleanup_branch:
            Delete the branch once the worktree is removed. Only applies when
            ``create_branch`` is ``True``.
        worktree_name:
            Optional custom directory name for the worktree. When omitted the
            branch name is used (with path separators replaced).
        """

        branch = branch_name or self._generate_branch_name()
        worktree_dirname = worktree_name or branch.replace("/", "-")
        worktree_path = (self._worktree_root / worktree_dirname).resolve()

        if worktree_path.exists():
            raise GitWorktreeManagerError(
                f"Worktree path already exists: {worktree_path}"
            )

        args: list[str] = ["worktree", "add", str(worktree_path)]
        if create_branch:
            args.extend(["-b", branch, base_ref])
        else:
            args.append(branch)

        try:
            self._run_git(tuple(args))
        except subprocess.CalledProcessError as exc:  # pragma: no cover - defensive
            raise GitWorktreeManagerError(f"Unable to create worktree: {exc.stderr}") from exc

        handle = WorktreeHandle(path=worktree_path, branch=branch)

        try:
            yield handle
        finally:
            try:
                self._run_git(("worktree", "remove", "--force", str(handle.path)))
            finally:
                self._run_git(("worktree", "prune"))

            if create_branch and cleanup_branch:
                try:
                    self._run_git(("branch", "-D", handle.branch))
                except subprocess.CalledProcessError:
                    # Branch might already be deleted or merged manually.
                    pass

            if worktree_path.exists():
                shutil.rmtree(worktree_path, ignore_errors=True)

    def run(self, args: Iterable[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        """Run a git command and return the completed process."""

        return self._run_git(tuple(args), cwd=cwd)

    def _run_git(
        self,
        args: tuple[str, ...],
        *,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = ("git",) + args
        completed = subprocess.run(
            command,
            cwd=cwd or self._repo_path,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return completed

    @staticmethod
    def _generate_branch_name() -> str:
        return f"taa/experiment/{uuid4().hex[:10]}"
