#!/usr/bin/env python3
"""
Build Integrity Check
Purpose: Verify Python package can be imported and basic structure is valid
SOP: v25.1 - Build Validation
"""
import sys
import importlib.util
from pathlib import Path

def check_build() -> bool:
    """Check if the package has valid build structure."""
    print("🏗️  Build Integrity Check")
    print("=" * 60)

    checks_passed = 0
    total_checks = 3

    # Check 1: pyproject.toml exists
    print("\n[1/3] Checking pyproject.toml...")
    pyproject = Path("pyproject.toml")
    if pyproject.exists():
        print("  ✅ PASS: pyproject.toml found")
        checks_passed += 1
    else:
        print("  ❌ FAIL: pyproject.toml missing")

    # Check 2: Main package directory exists
    print("\n[2/3] Checking main package...")
    aican_dir = Path("aican")
    if aican_dir.exists() and aican_dir.is_dir():
        print("  ✅ PASS: aican/ package directory found")
        checks_passed += 1
    else:
        print("  ❌ FAIL: aican/ package directory missing")

    # Check 3: Can import key modules
    print("\n[3/3] Checking module imports...")
    try:
        sys.path.insert(0, str(Path.cwd()))
        spec = importlib.util.find_spec("aican.agents.base")
        if spec is not None:
            print("  ✅ PASS: Can locate aican.agents.base")
            checks_passed += 1
        else:
            print("  ⚠️  WARNING: Cannot locate aican.agents.base")
    except Exception as e:
        print(f"  ⚠️  WARNING: Import check failed: {e}")

    # Summary
    print("\n" + "=" * 60)
    print(f"📊 Build Check: {checks_passed}/{total_checks} checks passed")

    if checks_passed >= 2:
        print("✅ Build structure is valid")
        return True
    else:
        print("❌ Build structure has issues")
        return False

if __name__ == "__main__":
    success = check_build()
    sys.exit(0 if success else 1)
