#!/usr/bin/env python3
"""
Verify MergeProof branch is ready for main merge.

Checks:
- All required files exist
- Tests pass
- Health gate works
- No obvious merge blockers
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def check_file_exists(rel_path: str) -> tuple[bool, str]:
    """Check if file exists."""
    path = REPO_ROOT / rel_path
    exists = path.exists()
    return exists, f"{'✅' if exists else '❌'} {rel_path}"


def run_tests() -> tuple[bool, str]:
    """Run MergeProof tests."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/mergeproof/", "-q"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        passed = result.returncode == 0
        output = result.stdout.strip()
        return passed, f"{'✅' if passed else '❌'} Tests {'PASS' if passed else 'FAIL'}: {output.split()[-1] if output else 'No output'}"
    except Exception as e:
        return False, f"❌ Test execution failed: {e}"


def run_health_gate() -> tuple[bool, str]:
    """Run health gate."""
    try:
        result = subprocess.run(
            [sys.executable, "scripts/mergeproof_saas_build_cu.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        # Health gate exits 0 if ready, non-zero if not
        passed = result.returncode == 0
        return passed, f"{'✅' if passed else '❌'} Health gate {'PASS' if passed else 'FAIL'}"
    except Exception as e:
        return False, f"❌ Health gate execution failed: {e}"


def check_imports() -> tuple[bool, str]:
    """Check critical imports work."""
    try:
        from aican.mergeproof.models import RepoProvider, AnalysisStatus
        from aican.mergeproof.service import register_repo, get_repo_by_id
        from aican.mergeproof.api_saas import api_register_repo, api_trigger_analysis
        from aican.mergeproof.auth_stub import validate_api_key
        return True, "✅ Core imports work"
    except ImportError as e:
        return False, f"❌ Import error: {e}"


def check_merge_conflicts() -> tuple[bool, str]:
    """Check if we can compute merge base (indicates merge is possible)."""
    try:
        result = subprocess.run(
            ["git", "fetch", "origin", "main"],
            cwd=REPO_ROOT,
            capture_output=True,
            timeout=30,
        )
        result = subprocess.run(
            ["git", "merge-base", "HEAD", "origin/main"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and result.stdout.strip():
            return True, "✅ Merge base computable (merge possible)"
        else:
            return False, "❌ Cannot compute merge base"
    except Exception as e:
        return False, f"⚠️  Cannot verify merge conflicts: {e}"


def main() -> int:
    """Run all checks."""
    print("=== MergeProof Main Merge Readiness Check ===\n")

    all_passed = True

    # Check required files
    print("1. Required Files:")
    required_files = [
        "DevAge/monetization/MERGEPROOF_SERVICE_DEFINITION_V1.md",
        "aican/mergeproof/models.py",
        "aican/mergeproof/service.py",
        "aican/mergeproof/api_saas.py",
        "aican/mergeproof/auth_stub.py",
        "scripts/mergeproof_saas_build_cu.py",
        "scripts/mergeproof_kio_audit.py",
        "scripts/_mergeproof_claims.py",
        "DevAge/monetization/mergeproof_pilot_results.json",
    ]
    for file_path in required_files:
        exists, msg = check_file_exists(file_path)
        print(f"   {msg}")
        if not exists:
            all_passed = False

    # Check imports
    print("\n2. Import Check:")
    imports_ok, msg = check_imports()
    print(f"   {msg}")
    if not imports_ok:
        all_passed = False

    # Run tests
    print("\n3. Test Check:")
    tests_ok, msg = run_tests()
    print(f"   {msg}")
    if not tests_ok:
        all_passed = False

    # Run health gate
    print("\n4. Health Gate Check:")
    health_ok, msg = run_health_gate()
    print(f"   {msg}")
    if not health_ok:
        all_passed = False

    # Check merge conflicts
    print("\n5. Merge Conflict Check:")
    merge_ok, msg = check_merge_conflicts()
    print(f"   {msg}")
    # This is advisory, not blocking
    if not merge_ok:
        print("   ⚠️  Advisory: Cannot verify merge conflicts (may need manual check)")

    # Final verdict
    print("\n=== Verdict ===")
    if all_passed:
        print("✅ Branch appears ready for main merge")
        print("   Next steps:")
        print("   1. Review MERGEPROOF_MAIN_MERGE_CHECKLIST.md")
        print("   2. Test merge locally if possible")
        print("   3. Execute merge strategy")
        return 0
    else:
        print("❌ Branch NOT ready for main merge")
        print("   Fix issues above before merging")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

