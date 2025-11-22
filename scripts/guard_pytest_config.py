#!/usr/bin/env python3
"""
Guard 3: Pytest Configuration Validator

Ensures all referenced pytest markers are registered in pytest.ini before tests run.
This prevents marker collection errors and ensures tests run correctly.

Usage:
  python3 scripts/guard_pytest_config.py

Exit codes:
  0 = All markers verified
  1 = Missing marker registration (BLOCK merge)
"""

import sys
import configparser
from pathlib import Path


def load_pytest_config():
    """Load pytest.ini configuration."""
    pytest_ini = Path("pytest.ini")

    if not pytest_ini.exists():
        print("❌ FAILED: pytest.ini not found")
        return None

    config = configparser.ConfigParser()
    config.read(pytest_ini)

    return config


def get_registered_markers(config):
    """Extract registered markers from pytest.ini."""
    if not config or "pytest" not in config:
        return set()

    markers_section = config.get("pytest", "markers", fallback="")
    if not markers_section:
        return set()

    # Parse markers (format: "marker_name: description")
    markers = set()
    for line in markers_section.split("\n"):
        line = line.strip()
        if line and ":" in line:
            marker_name = line.split(":")[0].strip()
            markers.add(marker_name)

    return markers


def get_referenced_markers_from_files():
    """Scan test files for referenced markers."""
    markers_referenced = set()
    test_dir = Path("tests")

    if not test_dir.exists():
        return markers_referenced

    for test_file in test_dir.rglob("test_*.py"):
        try:
            content = test_file.read_text()

            # Find all @pytest.mark.* decorators
            import re
            matches = re.findall(r"@pytest\.mark\.(\w+)", content)
            markers_referenced.update(matches)
        except Exception as e:
            print(f"⚠️  Warning reading {test_file}: {e}")

    return markers_referenced


def main():
    """Verify pytest configuration."""
    print("=" * 70)
    print("GUARD 3: Pytest Configuration Validator")
    print("=" * 70)

    # Load config
    config = load_pytest_config()
    if not config:
        return 1

    # Get registered and referenced markers
    registered = get_registered_markers(config)
    referenced = get_referenced_markers_from_files()

    print(f"\n✅ Registered markers: {sorted(registered)}")
    print(f"✅ Referenced markers: {sorted(referenced)}")

    # Check for missing markers
    missing = referenced - registered

    if missing:
        print(f"\n❌ MISSING MARKERS (not registered in pytest.ini):")
        for marker in sorted(missing):
            print(f"   - {marker}")

        print(f"\n❌ FAILED: {len(missing)} marker(s) not registered")
        print("FIX: Add the following to [pytest] markers section in pytest.ini:")
        for marker in sorted(missing):
            print(f"    {marker}: [Add description]")

        return 1

    print(f"\n✅ All {len(referenced)} referenced markers are registered")
    print("✅ PASSED: Pytest configuration is valid")

    return 0


if __name__ == "__main__":
    sys.exit(main())
