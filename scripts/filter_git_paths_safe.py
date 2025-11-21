#!/usr/bin/env python3
"""
Filter git paths safely before passing to git diff.

Prevents errors like: "fatal: 'aicanfly/.git' not recognized as a git repository"

Usage:
    # Filter paths from git ls-files or similar
    filtered_paths = filter_git_paths_safe(all_paths)
    
    # Then use filtered_paths with git diff
"""

from pathlib import Path
from typing import List, Tuple


def is_problematic_git_path(path_str: str) -> Tuple[bool, str]:
    """
    Check if a path is problematic for git diff operations.
    
    Returns: (is_problematic, reason)
    """
    if not path_str or not isinstance(path_str, str):
        return True, "Invalid path: must be non-empty string"
    
    path_str = path_str.strip()
    if not path_str:
        return True, "Empty path string"
    
    # Pattern 1: Ends with .git or contains /.git
    if "/.git" in path_str or path_str.endswith("/.git") or path_str == ".git":
        return True, f"Path contains .git directory: '{path_str}'"
    
    # Pattern 2: Path ends with .git (could be directory name)
    if path_str.endswith(".git"):
        path = Path(path_str)
        if path.exists() and path.is_dir():
            return True, f"Path is directory ending in .git: '{path_str}'"
    
    # Pattern 3: Contains .git/ anywhere
    if "/.git/" in path_str:
        return True, f"Path contains .git/ subdirectory: '{path_str}'"
    
    # Pattern 4: Starts with .git/
    if path_str.startswith(".git/"):
        return True, f"Path is inside .git directory: '{path_str}'"
    
    return False, ""


def filter_git_paths_safe(paths: List[str]) -> List[str]:
    """
    Filter out problematic paths before passing to git diff.
    
    Returns: List of safe paths
    """
    safe_paths = []
    filtered_count = 0
    
    for path in paths:
        is_problematic, reason = is_problematic_git_path(path)
        if is_problematic:
            filtered_count += 1
            # Log but don't fail
            print(f"[filter_git_paths_safe] Filtered: {path} ({reason})", file=__import__("sys").stderr)
        else:
            safe_paths.append(path)
    
    if filtered_count > 0:
        print(f"[filter_git_paths_safe] Filtered {filtered_count} problematic path(s) from {len(paths)} total", file=__import__("sys").stderr)
    
    return safe_paths


def main():
    """CLI: Read paths from stdin, output filtered paths to stdout."""
    import sys
    
    paths = [line.strip() for line in sys.stdin if line.strip()]
    safe_paths = filter_git_paths_safe(paths)
    
    for path in safe_paths:
        print(path)


if __name__ == "__main__":
    main()

