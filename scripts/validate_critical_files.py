#!/usr/bin/env python3
"""
validate_critical_files.py

Guard against missing critical infrastructure files across branches.

This script validates that all critical monetization and scientific gate
infrastructure exists on the current branch. If files are missing, it
identifies which branch contains them and provides merge guidance.

Usage:
    python3 scripts/validate_critical_files.py [--branch BRANCH] [--fix]

Exit codes:
    0: All critical files present
    1: Missing critical files (action required)
    2: Configuration error
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Critical files that must exist on main and all active branches
CRITICAL_FILES = {
    "monetization": [
        "scripts/monetization_autopilot.py",
        "scripts/monetization_sprint.py",
        "scripts/monetization_log_aggregator.py",
        "scripts/log_experiment_result.py",
        "scripts/measure_monetization_experiments.py",
    ],
    "scientific_gate": [
        "scripts/offline_scientific_gate.py",
        "scripts/scientific_pruner.py",
        "scripts/kio_scoring.py",
        ".github/workflows/aican-scientific-gate.yml",
        ".github/workflows/scientific-pruner.yml",
    ],
    "mergeproof": [
        "scripts/mergeproof_monetization_gate.py",
        "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml",
    ],
    "automation": [
        "scripts/run_daily_systems.sh",
    ],
}

# Files that should exist but are optional (warn only)
OPTIONAL_FILES = [
    "scripts/monetization_dashboard.py",
    "scripts/compile_monetization_results.py",
]


def find_file_in_branches(file_path: str, repo_root: Path) -> List[Tuple[str, str]]:
    """Find which branches contain a file."""
    import subprocess
    
    branches_with_file = []
    try:
        # Get all branches
        result = subprocess.run(
            ["git", "branch", "-a"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
        )
        
        branches = [
            b.strip().replace("remotes/origin/", "").replace("*", "").strip()
            for b in result.stdout.split("\n")
            if b.strip() and "HEAD" not in b
        ]
        
        for branch in branches:
            try:
                result = subprocess.run(
                    ["git", "cat-file", "-e", f"{branch}:{file_path}"],
                    cwd=repo_root,
                    capture_output=True,
                    check=False,
                )
                if result.returncode == 0:
                    branches_with_file.append((branch, file_path))
            except Exception:
                continue
                
    except Exception as e:
        print(f"⚠️ Error searching branches: {e}", file=sys.stderr)
    
    return branches_with_file


def validate_critical_files(repo_root: Path, branch: str = None) -> Tuple[bool, Dict[str, List[str]]]:
    """Validate all critical files exist. Returns (all_present, missing_by_category)."""
    if branch:
        import subprocess
        try:
            subprocess.run(
                ["git", "checkout", branch],
                cwd=repo_root,
                check=True,
                capture_output=True,
            )
        except Exception as e:
            print(f"❌ Failed to checkout branch {branch}: {e}", file=sys.stderr)
            return False, {}
    
    missing_by_category: Dict[str, List[str]] = {}
    all_present = True
    
    for category, files in CRITICAL_FILES.items():
        missing = []
        for file_path in files:
            full_path = repo_root / file_path
            if not full_path.exists():
                missing.append(file_path)
                all_present = False
        if missing:
            missing_by_category[category] = missing
    
    return all_present, missing_by_category


def suggest_fix(missing_by_category: Dict[str, List[str]], repo_root: Path) -> None:
    """Suggest how to fix missing files."""
    print("\n🔧 FIX SUGGESTIONS:")
    print("=" * 80)
    
    # Find which branch has the most missing files
    branch_file_map: Dict[str, List[str]] = {}
    
    for category, files in missing_by_category.items():
        for file_path in files:
            branches = find_file_in_branches(file_path, repo_root)
            for branch, _ in branches:
                if branch not in branch_file_map:
                    branch_file_map[branch] = []
                branch_file_map[branch].append(file_path)
    
    if branch_file_map:
        # Find branch with most files
        best_branch = max(branch_file_map.items(), key=lambda x: len(x[1]))
        print(f"\n📦 Branch '{best_branch[0]}' contains {len(best_branch[1])} missing files:")
        for file_path in best_branch[1][:10]:  # Show first 10
            print(f"   ✅ {file_path}")
        if len(best_branch[1]) > 10:
            print(f"   ... and {len(best_branch[1]) - 10} more")
        
        print(f"\n💡 RECOMMENDED FIX:")
        print(f"   1. Merge '{best_branch[0]}' into main:")
        print(f"      git checkout main")
        print(f"      git merge {best_branch[0]}")
        print(f"      git push origin main")
        print(f"\n   2. Or cherry-pick specific commits:")
        for file_path in best_branch[1][:5]:
            print(f"      # {file_path}")
    
    print("\n🛡️ PREVENT RECURRENCE:")
    print("   1. Always merge monetization/scientific gate work to main immediately")
    print("   2. Run this script before creating new branches:")
    print("      python3 scripts/validate_critical_files.py")
    print("   3. Add to pre-commit hook or CI pipeline")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate critical infrastructure files exist on current branch."
    )
    parser.add_argument(
        "--branch",
        type=str,
        help="Check specific branch instead of current",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Show fix suggestions for missing files",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed output",
    )
    
    args = parser.parse_args()
    
    repo_root = Path(__file__).resolve().parents[1]
    
    if args.verbose:
        print(f"🔍 Validating critical files in: {repo_root}")
        if args.branch:
            print(f"   Branch: {args.branch}")
        else:
            import subprocess
            result = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=repo_root,
                capture_output=True,
                text=True,
            )
            print(f"   Branch: {result.stdout.strip()}")
        print()
    
    all_present, missing_by_category = validate_critical_files(repo_root, args.branch)
    
    if all_present:
        print("✅ All critical files present")
        return 0
    
    print("❌ MISSING CRITICAL FILES DETECTED")
    print("=" * 80)
    
    total_missing = sum(len(files) for files in missing_by_category.values())
    print(f"\n📊 Summary: {total_missing} critical file(s) missing across {len(missing_by_category)} category(ies)\n")
    
    for category, files in missing_by_category.items():
        print(f"🔴 {category.upper()} ({len(files)} missing):")
        for file_path in files:
            print(f"   ❌ {file_path}")
        print()
    
    if args.fix:
        suggest_fix(missing_by_category, repo_root)
    
    return 1


if __name__ == "__main__":
    sys.exit(main())

