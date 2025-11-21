#!/usr/bin/env python3
"""Agent Platform manifest validator.

Validates YAML manifests located in DevAge/agent_platform/manifests (or a custom
path) and enforces the schema required by the Wave 4 Agent Platform directive.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

try:
    import yaml  # type: ignore
except ImportError as exc:  # pragma: no cover - explicit guidance for developers
    print(
        "ERROR: PyYAML is required to run agent manifest validation."
        " Install via `pip install pyyaml` and rerun.",
        file=sys.stderr,
    )
    raise SystemExit(1) from exc

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST_DIR = REPO_ROOT / "DevAge" / "agent_platform" / "manifests"
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
REQUIRED_FIELDS = [
    "id",
    "name",
    "version",
    "owner",
    "description",
    "entrypoint",
    "capabilities",
    "tests",
]


def load_manifest(path: Path) -> Dict:
    """Load a YAML manifest and return the parsed dictionary."""
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data


def validate_manifest(data: Dict, manifest_path: Path) -> List[str]:
    """Return a list of validation errors for the provided manifest."""
    errors: List[str] = []

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Missing required field `{field}`.")

    version = data.get("version", "")
    if version and not SEMVER_RE.match(version):
        errors.append("`version` must follow semantic versioning (MAJOR.MINOR.PATCH).")

    entrypoint = data.get("entrypoint")
    if not isinstance(entrypoint, dict):
        errors.append("`entrypoint` must be a mapping with `path` and `class` keys.")
    else:
        entry_path = entrypoint.get("path")
        entry_class = entrypoint.get("class")
        if not entry_path:
            errors.append("`entrypoint.path` is required.")
        else:
            resolved = (REPO_ROOT / entry_path).resolve()
            if not resolved.is_file():
                errors.append(
                    f"Entrypoint path `{entry_path}` does not exist relative to repo root."
                )
        if not entry_class:
            errors.append("`entrypoint.class` is required.")

    capabilities = data.get("capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        errors.append("`capabilities` must be a non-empty list of strings.")

    tests = data.get("tests")
    if not isinstance(tests, list) or not tests:
        errors.append("`tests` must be a non-empty list of objects with name/command.")
    else:
        for idx, test in enumerate(tests):
            if not isinstance(test, dict):
                errors.append(f"Test #{idx + 1} must be an object with `name` and `command`.")
                continue
            if not test.get("name") or not test.get("command"):
                errors.append(
                    f"Test #{idx + 1} must include both `name` and `command` fields."
                )

    # Optional guidance checks
    description = data.get("description", "")
    if isinstance(description, str) and len(description.strip()) < 10:
        errors.append("`description` should be at least 10 characters long for discoverability.")

    return errors


def collect_manifests(manifest_dir: Path) -> List[Path]:
    """Return all YAML manifests under the provided directory."""
    if not manifest_dir.exists():
        return []
    manifests: List[Path] = []
    for pattern in ("*.yml", "*.yaml"):
        manifests.extend(sorted(manifest_dir.glob(pattern)))
    return manifests


def validate_directory(manifest_dir: Path) -> Tuple[int, int]:
    """Validate manifests in the directory and return (total, failures)."""
    manifests = collect_manifests(manifest_dir)
    if not manifests:
        print(f"No manifest files found under {manifest_dir}", file=sys.stderr)
        return 0, 0

    failures = 0
    for manifest in manifests:
        data = load_manifest(manifest)
        errors = validate_manifest(data, manifest)
        if errors:
            failures += 1
            print(f"\n❌ {manifest.relative_to(REPO_ROOT)}")
            for error in errors:
                print(f"   - {error}")
        else:
            print(f"✅ {manifest.relative_to(REPO_ROOT)}")

    return len(manifests), failures


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Agent Platform manifests.")
    parser.add_argument(
        "--manifests-dir",
        type=Path,
        default=DEFAULT_MANIFEST_DIR,
        help="Directory containing agent manifests (default: DevAge/agent_platform/manifests)",
    )
    args = parser.parse_args()

    total, failures = validate_directory(args.manifests_dir)

    if total == 0:
        sys.exit(1)

    if failures:
        print(f"\n{failures}/{total} manifests failed validation.", file=sys.stderr)
        sys.exit(1)

    print(f"\nAll {total} manifests validated successfully.")


if __name__ == "__main__":
    main()
