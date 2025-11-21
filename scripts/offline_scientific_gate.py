#!/usr/bin/env python3
"""
offline_scientific_gate.py

Local replacement for .github/workflows/aican-scientific-gate.yml while
GitHub Actions is disabled.

Pipeline:

  1. GitHub Access Guard  (fail-fast if GitHub/token is broken)

  2. Test Suite           (abort on failure; no pruning if tests fail)

  3. Hardened Scientific Pruner (dry-run by default, or execute on demand)

Usage (from repo root):

  # Safe dry-run (recommended initially)
  python3 scripts/offline_scientific_gate.py

  # Actually allow auto-merge / close when pruner decides KEEP/OMIT
  python3 scripts/offline_scientific_gate.py --execute --limit 10
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple


# ROOT will be set based on --target-repo argument or default to local repo
ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"

# OUR_SCRIPTS_DIR: Always points to OUR repo's scripts (for internal tools)
OUR_SCRIPTS_DIR = Path(__file__).resolve().parent
OUR_ROOT = OUR_SCRIPTS_DIR.parent


def run_cmd(cmd: List[str], cwd: Optional[Path] = None) -> Tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def print_header(title: str) -> None:
    line = "=" * 80
    print(f"\n{line}\n{title}\n{line}", flush=True)


def step_github_access_guard(verbose: bool = False, is_external_repo: bool = False) -> None:
    """Step 1: Run GitHub Access Guard and fail fast on no connectivity."""
    # For external repos, skip this step (not needed for analysis)
    if is_external_repo:
        print_header("🔐 Step 1: GitHub Access Validation (SKIPPED for external repo)")
        print("ℹ️ Skipping GitHub access guard for external repository analysis.")
        return
    
    # For internal repos, use our scripts
    guard_script = OUR_SCRIPTS_DIR / "github_access_guard.py"
    if not guard_script.exists():
        print(
            f"❌ GitHub Access Guard not found at {guard_script}. "
            "Expected scripts/github_access_guard.py to exist.",
            file=sys.stderr,
        )
        sys.exit(2)

    print_header("🔐 Step 1: GitHub Access Validation")

    cmd: List[str] = [sys.executable, str(guard_script), "--validate", "--json"]
    if verbose:
        cmd.append("--verbose")

    code, out, err = run_cmd(cmd)

    if out.strip():
        print(out.strip())

    if code == 0:
        print("✅ GitHub access: FULL connectivity (code 0)")
    elif code == 1:
        print("⚠️ GitHub access: LIMITED connectivity (code 1) — continuing anyway")
    else:
        print("❌ GitHub access: FAILED (code 2). Fix auth/network before proceeding.")
        if err.strip():
            print("\n[stderr]", file=sys.stderr)
            print(err.strip(), file=sys.stderr)
        sys.exit(2)


def tests_exist() -> bool:
    """Best-effort check for presence of tests."""
    candidates = [ROOT / "tests", ROOT / "test"]
    for c in candidates:
        if c.exists() and any(c.rglob("test_*.py")):
            return True
    if any(ROOT.glob("test_*.py")):
        return True
    return False


def step_run_tests(skip_tests: bool = False) -> None:
    """Step 2: Run tests. If they fail, abort before pruning."""
    if skip_tests:
        print_header("🧪 Step 2: Tests (SKIPPED by flag)")
        print("⚠️ Skipping tests by request (--skip-tests). Not recommended.")
        return

    print_header("🧪 Step 2: Test Suite")

    if not tests_exist():
        print("ℹ️ No tests detected (no tests/ or test_*.py). Skipping test step.")
        return

    use_pytest = shutil.which("pytest") is not None

    if use_pytest:
        print("🔍 Detected pytest. Running: pytest")
        code, out, err = run_cmd(["pytest"])
    else:
        print("🔍 pytest not found. Falling back to unittest discovery.")
        code, out, err = run_cmd([sys.executable, "-m", "unittest", "discover"])

    if out.strip():
        print(out)

    if code != 0:
        print("❌ Tests FAILED. Aborting before running scientific pruner.", file=sys.stderr)
        if err.strip():
            print("\n[stderr]", file=sys.stderr)
            print(err.strip(), file=sys.stderr)
        sys.exit(3)

    print("✅ Tests PASSED.")


def step_scientific_pruner(execute: bool, limit: int, verbose: bool = False, is_external_repo: bool = False) -> None:
    """Step 3: Run hardened scientific pruner in dry-run or execute mode."""
    # Always use our pruner script (from our repo, not target repo)
    pruner_script = OUR_SCRIPTS_DIR / "scientific_pruner_hardened.py"
    # Fallback to non-hardened version if hardened doesn't exist
    if not pruner_script.exists():
        pruner_script = OUR_SCRIPTS_DIR / "scientific_pruner.py"
    
    if not pruner_script.exists():
        print(
            f"❌ Scientific Pruner not found at {pruner_script}. "
            "Expected scripts/scientific_pruner.py or scientific_pruner_hardened.py to exist.",
            file=sys.stderr,
        )
        sys.exit(4)

    mode = "EXECUTION (auto-merge & auto-close)" if execute else "DRY-RUN (no mutations)"
    print_header(f"🧠 Step 3: Scientific Pruner — {mode}")

    cmd: List[str] = [sys.executable, str(pruner_script)]
    if execute:
        # Adjust these flags if your hardened pruner uses different names.
        cmd.extend(["--auto-merge", "--auto-close"])
    else:
        cmd.append("--dry-run")

    cmd.extend(["--limit", str(limit)])

    if verbose:
        cmd.append("--verbose")

    code, out, err = run_cmd(cmd)
    if out.strip():
        print(out)

    if code != 0:
        print("❌ Scientific pruner exited with non-zero status.", file=sys.stderr)
        if err.strip():
            print("\n[stderr]", file=sys.stderr)
            print(err.strip(), file=sys.stderr)
        sys.exit(code)

    print("✅ Scientific pruner completed successfully.")


def clone_external_repo(repo_url: str, target_dir: Path) -> Path:
    """Clone external repository to temporary directory."""
    print(f"📥 Cloning external repository: {repo_url}")
    try:
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(target_dir)],
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )
        if result.returncode != 0:
            print(f"❌ Failed to clone repository: {result.stderr}", file=sys.stderr)
            sys.exit(1)
        print(f"✅ Repository cloned to: {target_dir}")
        return target_dir
    except subprocess.TimeoutExpired:
        print(f"❌ Clone operation timed out after 5 minutes", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error cloning repository: {e}", file=sys.stderr)
        sys.exit(1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Offline [A]iCan Scientific Gate – local CI+Pruner pipeline."
    )
    parser.add_argument(
        "--target-repo",
        type=str,
        help="Path or URL to external repository to analyze (default: local repo). "
             "If URL, will clone to temporary directory.",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Enable real merges/closes according to pruner decisions "
             "(default is dry-run only).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of PRs for the pruner to process (default: 10).",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip running tests before pruner (NOT recommended).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging for sub-commands where supported.",
    )
    return parser.parse_args()


def main() -> None:
    global ROOT, SCRIPTS_DIR
    
    args = parse_args()
    
    # Handle external repository target
    temp_dir = None
    if args.target_repo:
        if args.target_repo.startswith("http://") or args.target_repo.startswith("https://"):
            # Clone external repo
            temp_dir = Path(tempfile.mkdtemp(prefix="offline_gate_"))
            ROOT = clone_external_repo(args.target_repo, temp_dir)
        else:
            # Use provided path
            ROOT = Path(args.target_repo).resolve()
            if not ROOT.exists():
                print(f"❌ Target repository path does not exist: {ROOT}", file=sys.stderr)
                sys.exit(1)
        
        SCRIPTS_DIR = ROOT / "scripts"
        print(f"📁 Analyzing repository at: {ROOT}")
    
    # Detect if we're analyzing an external repo
    is_external_repo = args.target_repo is not None
    
    try:
        os.chdir(ROOT)

        step_github_access_guard(verbose=args.verbose, is_external_repo=is_external_repo)
        step_run_tests(skip_tests=args.skip_tests)
        step_scientific_pruner(
            execute=args.execute,
            limit=args.limit,
            verbose=args.verbose,
            is_external_repo=is_external_repo,
        )
    finally:
        # Cleanup temporary directory if we cloned a repo
        if temp_dir and temp_dir.exists():
            print(f"🧹 Cleaning up temporary directory: {temp_dir}")
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
