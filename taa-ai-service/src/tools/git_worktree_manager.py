"""Utilities for managing temporary git worktrees for autonomous experiments.

This module mirrors the approach described in Cursor 2.0's multi-agent rollout: each
agent performs its experiment inside an isolated git worktree, ensuring changes do not
interfere with the main branch or with other agents running concurrently.  The
``GitWorktreeManager`` centralises the lifecycle management for those sandboxes.

The implementation borrows proven patterns from the existing TAA stack while
remaining self-contained so the ``taa-ai-service`` package can run independently of
the legacy ``aican`` implementation.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional

import os
import shutil
import subprocess
from contextlib import contextmanager
from uuid import uuid4


class GitWorktreeManagerError(RuntimeError):
    """Raised when a git worktree operation fails."""


@dataclass(frozen=True)
class WorktreeHandle:
    """Represents an active git worktree owned by the manager.

    Attributes
    ----------
    path:
        Filesystem path where the isolated worktree lives.
    branch:
        Name of the branch associated with the worktree.
    base_ref:
        Git reference the worktree branched from.
    """

    path: Path
    branch: str
    base_ref: str

    def run(self, args: Iterable[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run a git command from inside the worktree.

        Parameters
        ----------
        args:
            Command arguments excluding the leading ``git``.
        check:
            When ``True`` (default) a non-zero exit status raises ``CalledProcessError``.
        """

        command = ("git", *tuple(args))
        return subprocess.run(
            command,
            cwd=self.path,
            check=check,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )


@dataclass(frozen=True)
class WorktreeInfo:
    """Parsed metadata for an existing git worktree."""

    path: Path
    sha: Optional[str]
    branch: Optional[str]
    locked: bool = False


class GitWorktreeManager:
    """Manage temporary git worktrees to support parallel agent experimentation."""

    def __init__(
        self,
        repo_path: str | Path,
        *,
        worktree_root: str | Path | None = None,
        env: Optional[dict[str, str]] = None,
    ) -> None:
        self._repo_path = Path(repo_path).resolve()
        if not self._repo_path.exists():
            raise GitWorktreeManagerError(f"Repository path does not exist: {self._repo_path}")

        self._env = dict(os.environ)
        if env:
            self._env.update(env)

        # Validate that repo_path is a git repository.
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

    @property
    def repo_path(self) -> Path:
        """Return the repository root managed by this instance."""

        return self._repo_path

    @property
    def worktree_root(self) -> Path:
        """Return the filesystem root that stores temporary worktrees."""

        return self._worktree_root

    @contextmanager
    def temporary_worktree(
        self,
        *,
        base_ref: str = "HEAD",
        branch_name: Optional[str] = None,
        worktree_name: Optional[str] = None,
        create_branch: bool = True,
        cleanup_branch: bool = True,
        keep_directory_on_error: bool = False,
    ) -> Iterator[WorktreeHandle]:
        """Create a temporary worktree and clean it up automatically.

        Parameters
        ----------
        base_ref:
            Git reference to branch from. Default: ``HEAD``.
        branch_name:
            Custom branch name. When omitted a unique name is generated.
        worktree_name:
            Optional filesystem directory name. Defaults to the branch name with
            slashes replaced by dashes.
        create_branch:
            When ``True`` (default) create a new branch from ``base_ref``. When
            ``False`` the provided ``branch_name`` must already exist.
        cleanup_branch:
            Delete the worktree branch during teardown. Only applies when
            ``create_branch`` is ``True``.
        keep_directory_on_error:
            When ``True`` the worktree directory is preserved if an unhandled
            exception escapes the context manager, allowing post-mortem analysis.
        """

        branch = branch_name or self._generate_branch_name()
        worktree_dirname = worktree_name or branch.replace("/", "-")
        worktree_path = (self._worktree_root / worktree_dirname).resolve()

        if worktree_path.exists():
            raise GitWorktreeManagerError(f"Worktree path already exists: {worktree_path}")

        args: list[str] = ["worktree", "add", str(worktree_path)]
        if create_branch:
            args.extend(["-b", branch, base_ref])
        else:
            if not branch_name:
                raise GitWorktreeManagerError(
                    "branch_name must be supplied when create_branch is False"
                )
            args.append(branch)

        try:
            self._run_git(tuple(args))
        except subprocess.CalledProcessError as exc:  # pragma: no cover - defensive
            raise GitWorktreeManagerError(f"Unable to create worktree: {exc.stderr}") from exc

        handle = WorktreeHandle(path=worktree_path, branch=branch, base_ref=base_ref)

        try:
            yield handle
        except Exception:
            if not keep_directory_on_error:
                self._teardown(handle, create_branch=create_branch, cleanup_branch=cleanup_branch, remove_directory=True)
            else:
                self._teardown(handle, create_branch=create_branch, cleanup_branch=cleanup_branch, remove_directory=False)
            raise
        else:
            self._teardown(
                handle,
                create_branch=create_branch,
                cleanup_branch=cleanup_branch,
                remove_directory=True,
            )

    def list_worktrees(self) -> list[WorktreeInfo]:
        """Return the set of worktrees known to this repository."""

        completed = self._run_git(("worktree", "list", "--porcelain"))
        lines = completed.stdout.splitlines()
        results: list[WorktreeInfo] = []
        current: dict[str, str] = {}

        for line in lines:
            if line.startswith("worktree "):
                if current:
                    results.append(self._build_worktree_info(current))
                    current = {}
                current["path"] = line.partition(" ")[2]
            elif line.startswith("HEAD "):
                current["sha"] = line.partition(" ")[2]
            elif line.startswith("branch "):
                current["branch"] = line.partition(" ")[2]
            elif line == "locked":
                current["locked"] = "true"

        if current:
            results.append(self._build_worktree_info(current))
        return results

    def run(self, args: Iterable[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        """Run a git command inside the managed repository."""

        return self._run_git(tuple(args), cwd=cwd)

    def _teardown(
        self,
        handle: WorktreeHandle,
        *,
        create_branch: bool,
        cleanup_branch: bool,
        remove_directory: bool,
    ) -> None:
        try:
            self._run_git(("worktree", "remove", "--force", str(handle.path)))
        finally:
            self._run_git(("worktree", "prune"))

        if create_branch and cleanup_branch:
            try:
                self._run_git(("branch", "-D", handle.branch))
            except subprocess.CalledProcessError:
                # Branch might have been merged manually before teardown.
                pass

        if remove_directory and handle.path.exists():
            shutil.rmtree(handle.path, ignore_errors=True)

    def _run_git(
        self,
        args: tuple[str, ...],
        *,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = ("git",) + args
        return subprocess.run(
            command,
            cwd=cwd or self._repo_path,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=self._env,
        )

    @staticmethod
    def _generate_branch_name() -> str:
        return f"taa/experiment/{uuid4().hex[:10]}"

    @staticmethod
    def _build_worktree_info(raw: dict[str, str]) -> WorktreeInfo:
        return WorktreeInfo(
            path=Path(raw.get("path", "")).resolve(),
            sha=raw.get("sha"),
            branch=raw.get("branch"),
            locked=raw.get("locked") == "true",
        )
