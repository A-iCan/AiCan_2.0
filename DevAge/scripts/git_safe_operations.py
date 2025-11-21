#!/usr/bin/env python3
"""
Safe Git Operations Wrapper

Prevents errors like: "fatal: 'aicanfly/.git' not recognized as a git repository"

ROOT CAUSE:
- aicanfly was a submodule (removed in commit 3d9088878e)
- aicanfly directories still exist in worktrees
- Git interprets 'aicanfly/.git' as revision/path and fails (exit 128)

GUARDS:
1. Validates paths before git operations
2. Filters out invalid submodule paths
3. Handles worktree edge cases
4. Provides clear error messages
5. Falls back gracefully on errors

Usage:
    python3 scripts/git_safe_operations.py diff HEAD -- paths...
    python3 scripts/git_safe_operations.py status
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any


# Known problematic paths (removed submodules, worktree artifacts)
PROBLEMATIC_PATHS = {
    "aicanfly/.git",
    "aicanfly",
    "devlab-sandbox/.git",
    "DevAge/archive/AiDP_repo_20251010",  # From git submodule status error
}

# Paths that should be excluded from git operations
EXCLUDED_PATTERNS = [
    "/.git",
    ".git/",
    "/aicanfly/",
    "/devlab-sandbox/",
    "/worktrees/",
    "/archive/",
]


def is_problematic_path(path_str: str) -> Tuple[bool, Optional[str]]:
    """
    Check if a path is problematic for git operations.
    
    Returns: (is_problematic, reason)
    """
    # Guard 1: Check exact matches
    if path_str in PROBLEMATIC_PATHS:
        return True, f"Path is in problematic list: {path_str}"
    
    # Guard 2: Check for .git in path (common error source)
    if "/.git" in path_str or path_str.endswith(".git"):
        # Allow .git/config, .gitignore, etc. but not .git/ as a path
        if path_str.endswith("/.git") or path_str == ".git":
            return True, f"Path contains .git directory: '{path_str}' is not a valid git diff target"
    
    # Guard 3: Check excluded patterns
    for pattern in EXCLUDED_PATTERNS:
        if pattern in path_str:
            return True, f"Path matches excluded pattern '{pattern}': {path_str}"
    
    # Guard 4: Check if it's a removed submodule directory
    path = Path(path_str)
    if path.exists() and path.is_dir():
        # Check if it looks like a removed submodule (has .git file pointing nowhere)
        git_file = path / ".git"
        if git_file.is_file():
            try:
                content = git_file.read_text().strip()
                # Submodules have .git as a file pointing to parent .git/modules
                if "modules" in content or not content.startswith("/"):
                    # Might be a broken submodule
                    return True, f"Path appears to be a broken submodule: {path_str}"
            except Exception:
                pass
    
    return False, None


def validate_git_paths(paths: List[str]) -> Tuple[List[str], List[str]]:
    """
    Validate and filter git paths.
    
    Returns: (valid_paths, errors)
    """
    valid_paths = []
    errors = []
    
    for path in paths:
        is_problematic, reason = is_problematic_path(path)
        if is_problematic:
            errors.append(f"  - {path}: {reason}")
        else:
            valid_paths.append(path)
    
    return valid_paths, errors


def safe_git_command(
    cmd: List[str],
    cwd: Optional[Path] = None,
    timeout: int = 30,
    allow_errors: bool = False,
) -> Tuple[int, str, str]:
    """
    Safely execute a git command with guards.
    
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
        return 128, "", "Git repository check timed out"
    except Exception as e:
        return 128, "", f"Git check failed: {e}"
    
    # Guard 1: Validate paths in command
    if "diff" in cmd or "status" in cmd or "log" in cmd:
        # Extract paths after -- separator or as arguments
        path_start = -1
        if "--" in cmd:
            path_start = cmd.index("--") + 1
        elif len(cmd) > 2:
            # Paths might be at the end
            path_start = 2
        
        if path_start > 0 and path_start < len(cmd):
            paths = cmd[path_start:]
            valid_paths, errors = validate_git_paths(paths)
            
            if errors and not allow_errors:
                error_msg = "Invalid paths detected:\n" + "\n".join(errors)
                return 128, "", error_msg
            
            # Rebuild command with only valid paths
            if valid_paths != paths:
                cmd = cmd[:path_start] + valid_paths
    
    # Execute
    try:
        result = subprocess.run(
            ["git"] + cmd,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 128, "", f"git {' '.join(cmd)} timed out after {timeout} seconds"
    except Exception as e:
        return 128, "", f"git {' '.join(cmd)} failed: {e}"


def safe_git_diff(
    base: str = "HEAD",
    paths: Optional[List[str]] = None,
    name_only: bool = False,
    staged: bool = False,
    cwd: Optional[Path] = None,
) -> Tuple[int, str, str]:
    """
    Safely execute git diff with guards.
    
    Returns: (exit_code, stdout, stderr)
    """
    cmd = ["diff"]
    
    if staged:
        cmd.append("--cached")
    
    if name_only:
        cmd.append("--name-only")
    
    if base and base != "HEAD":
        cmd.append(base)
    
    if paths:
        valid_paths, errors = validate_git_paths(paths)
        if errors:
            # Log warnings but continue with valid paths
            for error in errors:
                sys.stderr.write(f"⚠️  Warning: {error}\n")
        
        if valid_paths:
            cmd.append("--")
            cmd.extend(valid_paths)
    
    return safe_git_command(cmd, cwd=cwd)


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Safe git operations wrapper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Safe git diff
  python3 scripts/git_safe_operations.py diff HEAD -- file1.py file2.py
  
  # Safe git status
  python3 scripts/git_safe_operations.py status
  
  # Safe git diff with name-only
  python3 scripts/git_safe_operations.py diff --name-only HEAD
        """
    )
    
    parser.add_argument("command", choices=["diff", "status", "log", "show"], help="Git command")
    parser.add_argument("args", nargs="*", help="Additional git arguments (revisions, paths, etc.)")
    parser.add_argument("--base", help="Base revision for diff (alternative to positional)")
    parser.add_argument("--paths", nargs="+", help="Paths to operate on")
    parser.add_argument("--name-only", action="store_true", help="Show only file names (diff)")
    parser.add_argument("--staged", action="store_true", help="Diff staged changes")
    parser.add_argument("--cwd", type=Path, help="Working directory")
    parser.add_argument("--allow-errors", action="store_true", help="Allow problematic paths (with warnings)")
    
    args = parser.parse_args()
    
    # Parse positional args for diff command
    if args.command == "diff" and args.args:
        # First arg might be base revision, rest are paths
        if not args.base:
            args.base = args.args[0] if args.args else "HEAD"
        if not args.paths:
            # Check if -- separator exists
            if "--" in args.args:
                sep_idx = args.args.index("--")
                args.paths = args.args[sep_idx + 1:]
            else:
                # Assume everything after base is paths
                args.paths = args.args[1:] if len(args.args) > 1 else []
    
    if args.command == "diff":
        exit_code, stdout, stderr = safe_git_diff(
            base=args.base,
            paths=args.paths,
            name_only=args.name_only,
            staged=args.staged,
            cwd=args.cwd,
        )
    elif args.command == "status":
        exit_code, stdout, stderr = safe_git_command(
            ["status"],
            cwd=args.cwd,
            allow_errors=args.allow_errors,
        )
    else:
        # Generic command passthrough
        cmd = [args.command]
        if args.paths:
            cmd.extend(args.paths)
        exit_code, stdout, stderr = safe_git_command(
            cmd,
            cwd=args.cwd,
            allow_errors=args.allow_errors,
        )
    
    if exit_code == 0:
        print(stdout, end="")
        sys.exit(0)
    else:
        sys.stderr.write(f"Error: {stderr}\n")
        sys.exit(exit_code)


if __name__ == "__main__":
    main()

