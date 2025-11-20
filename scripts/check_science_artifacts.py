#!/usr/bin/env python3
"""Guard critical MergeProof science artifacts."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List

CRITICAL_PATHS = [
    Path("DevAge/monetization/PROJECTS.yaml"),
    Path("DevAge/monetization/notebook/SCIENCE_NOTEBOOK_MERGEPROOF.md"),
    Path("scripts/mergeproof_eval.py"),
    Path("scripts/validate_mergeproof_claims.py"),
]


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def ensure_exists(paths: Iterable[Path]) -> List[str]:
    missing: List[str] = []
    for item in paths:
        if not item.exists():
            missing.append(rel(item))
    return missing


def staged_deletions(paths: Iterable[Path]) -> List[str]:
    try:
        diff = subprocess.check_output(
            ["git", "diff", "--cached", "--name-status"],
            text=True,
        )
    except subprocess.CalledProcessError as exc:  # pragma: no cover
        return [f"Failed to inspect staged changes: {exc}"]

    critical = {str(p) for p in paths}
    blocked: List[str] = []
    for line in diff.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("D") and len(parts) >= 2:
            if parts[1] in critical:
                blocked.append(parts[1])
        elif status.startswith("R") and len(parts) >= 3:
            if parts[1] in critical:
                blocked.append(parts[1] + " (renamed)")
    return blocked


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify MergeProof science artifacts")
    parser.add_argument("--ci", action="store_true")
    parser.add_argument("--pre-commit", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    missing = ensure_exists(CRITICAL_PATHS)
    if missing:
        print("[Science Guardrail] Missing critical files:", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        return 1

    if args.pre_commit:
        blocked = staged_deletions(CRITICAL_PATHS)
        if blocked:
            print("[Science Guardrail] Blocked staged deletion/rename of:", file=sys.stderr)
            for entry in blocked:
                print(f"  - {entry}", file=sys.stderr)
            return 1

    print("[Science Guardrail] All critical artifacts verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
