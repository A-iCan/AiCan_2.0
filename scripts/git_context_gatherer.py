#!/usr/bin/env python3
"""
Safe git context gatherer for Agent Review.

Prevents errors like: "fatal: 'aicanfly/.git' not recognized as a git repository"

Guards:
1. Validates paths before git operations
2. Handles submodule edge cases
3. Provides clear error messages
4. Falls back gracefully on errors
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple


def is_git_repo(path: Path) -> bool:
    """Check if path is a git repository."""
    if not path.exists():
        return False
    git_dir = path / ".git"
    return git_dir.exists() or git_dir.is_file()


def is_submodule(path: Path) -> bool:
    """Check if path is a git submodule."""
    if not path.exists():
        return False
    # Submodules have .git as a file (not directory) pointing to parent .git/modules
    git_file = path / ".git"
    if git_file.is_file():
        return True
    # Or check parent .gitmodules
    parent = path.parent
    gitmodules = parent / ".gitmodules"
    if gitmodules.exists():
        try:
            content = gitmodules.read_text()
            return str(path.relative_to(parent)) in content
        except Exception:
            pass
    return False


def validate_git_path(path_str: str) -> Tuple[bool, Optional[str]]:
    """
    Validate a path for git operations.
    
    Returns: (is_valid, error_message)
    
    Guards against common errors:
    - Paths ending in .git or containing .git/ (not valid diff targets)
    - Submodules (require special handling)
    - Git repositories themselves
    """
    if not path_str or not isinstance(path_str, str):
        return False, f"Invalid path: must be non-empty string, got {type(path_str)}"
    
    path_str = path_str.strip()
    if not path_str:
        return False, "Empty path string"
    
    # Guard 1: Check for .git in path (common error source)
    # This catches: "aicanfly/.git", ".git", "path/.git/", etc.
    if "/.git" in path_str or path_str.endswith("/.git") or path_str == ".git":
        return False, f"Path contains .git: '{path_str}' is not a valid git diff target (use parent directory instead)"
    
    # Guard 1b: Check if path ends with just ".git" (without slash)
    if path_str.endswith(".git") and path_str != ".git":
        # Check if it's likely a directory name ending in .git (e.g., "some.git")
        # vs a file extension (e.g., "file.git")
        path = Path(path_str)
        if path.exists() and path.is_dir():
            # Directory ending in .git - could be problematic
            return False, f"Path ends with .git: '{path_str}' - use explicit path or check if it's a git repository"
    
    # Guard 2: Check if path exists
    path = Path(path_str)
    if not path.exists() and not path_str.startswith(("origin/", "main", "HEAD", "refs/")):
        # Might be a revision, not a path - that's OK
        # But double-check: if it looks like a path with .git, still reject it
        if ".git" in path_str and "/" in path_str:
            return False, f"Suspicious path pattern with .git: '{path_str}' - likely invalid"
        return True, None
    
    # Guard 3: Check if it's a submodule (requires special handling)
    if is_submodule(path):
        return False, f"Path is a submodule: '{path_str}' - use 'git diff --submodule' or parent path"
    
    # Guard 4: Check if it's a git repo itself (not a valid diff target)
    if is_git_repo(path):
        return False, f"Path is a git repository: '{path_str}' - diff the parent directory instead"
    
    # Guard 5: Check if path contains .git/ anywhere (not just at end)
    if "/.git/" in path_str:
        return False, f"Path contains .git/ directory: '{path_str}' - use parent path instead"
    
    return True, None


def safe_git_diff(
    revisions: Optional[List[str]] = None,
    paths: Optional[List[str]] = None,
    name_only: bool = False,
    staged: bool = False,
    cwd: Optional[Path] = None,
) -> Tuple[int, str, str]:
    """
    Safely execute git diff with guards.
    
    Returns: (exit_code, stdout, stderr)
    """
    # Guard 0: Check if we're in a git repo
    if cwd:
        work_dir = cwd
    else:
        work_dir = Path.cwd()
    
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=work_dir,
            capture_output=True,
            timeout=5,
        )
        if result.returncode != 0:
            return 128, "", f"Not in a git repository: {result.stderr.decode()}"
    except subprocess.TimeoutExpired:
        return 128, "", "Git operation timed out"
    except Exception as e:
        return 128, "", f"Git check failed: {e}"
    
    # Guard 1: Validate paths (STRICT - reject anything suspicious)
    if paths:
        for path in paths:
            if not path or not isinstance(path, str):
                return 128, "", f"Invalid path argument: {path} (must be string)"
            
            # Strip whitespace
            path = path.strip()
            if not path:
                continue  # Skip empty paths
            
            # Validate path
            is_valid, error = validate_git_path(path)
            if not is_valid:
                # Log the rejection for debugging
                sys.stderr.write(f"[git_context_gatherer] Rejected path '{path}': {error}\n")
                return 128, "", error
            
            # Additional guard: Check if path looks like it was extracted from file listing
            # and accidentally includes .git (double-check even after validation)
            path_lower = path.lower()
            if "/.git" in path_lower or path_lower.endswith("/.git") or path_lower == ".git":
                return 128, "", f"Path contains .git: '{path}' - this is not a valid git diff target (use parent directory instead)"
    
    # Build git diff command
    cmd = ["git", "diff"]
    
    if staged:
        cmd.append("--cached")
    
    if name_only:
        cmd.append("--name-only")
    
    if revisions:
        cmd.extend(revisions)
    
    # Always use -- separator if paths are provided
    if paths:
        cmd.append("--")
        cmd.extend(paths)
    
    # Execute
    try:
        result = subprocess.run(
            cmd,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 128, "", "git diff timed out after 30 seconds"
    except Exception as e:
        return 128, "", f"git diff failed: {e}"


def gather_agent_review_context(
    base_revision: str = "HEAD",
    paths: Optional[List[str]] = None,
    cwd: Optional[Path] = None,
) -> Tuple[bool, str, str]:
    """
    Gather context for Agent Review with full error handling.
    
    Returns: (success, context, error_message)
    """
    # Guard: Validate base revision
    if not base_revision:
        return False, "", "Base revision is required"
    
    # Guard: Validate paths if provided
    if paths:
        for path in paths:
            is_valid, error = validate_git_path(path)
            if not is_valid:
                return False, "", f"Invalid path '{path}': {error}"
    
    # Execute git diff
    exit_code, stdout, stderr = safe_git_diff(
        revisions=[base_revision] if base_revision != "HEAD" else None,
        paths=paths,
        name_only=False,
        cwd=cwd,
    )
    
    if exit_code == 0:
        return True, stdout, ""
    else:
        error_msg = stderr or f"git diff failed with exit code {exit_code}"
        return False, "", error_msg


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Safe git diff for Agent Review")
    parser.add_argument("--base", default="HEAD", help="Base revision")
    parser.add_argument("--paths", nargs="+", help="Paths to diff")
    parser.add_argument("--name-only", action="store_true", help="Show only file names")
    parser.add_argument("--staged", action="store_true", help="Diff staged changes")
    parser.add_argument("--cwd", type=Path, help="Working directory")
    
    args = parser.parse_args()
    
    if args.staged:
        exit_code, stdout, stderr = safe_git_diff(
            paths=args.paths,
            name_only=args.name_only,
            staged=True,
            cwd=args.cwd,
        )
    else:
        exit_code, stdout, stderr = safe_git_diff(
            revisions=[args.base] if args.base != "HEAD" else None,
            paths=args.paths,
            name_only=args.name_only,
            cwd=args.cwd,
        )
    
    if exit_code == 0:
        print(stdout)
        sys.exit(0)
    else:
        print(f"Error: {stderr}", file=sys.stderr)
        sys.exit(exit_code)


if __name__ == "__main__":
    main()

