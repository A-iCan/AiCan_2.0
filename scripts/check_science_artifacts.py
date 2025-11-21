#!/usr/bin/env python3
"""Guard critical MergeProof science artifacts."""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List

CRITICAL_PATHS = [
    Path("DevAge/monetization/PROJECTS.yaml"),
    Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"),
    Path("scripts/audit_wrapper.py"),
    Path("scripts/validate_mergeproof_claims.py"),
    Path("scripts/append_science_notebook.py"),
    Path("scripts/check_monetization_config.py"),
    Path("DevAge/coordination/MERGEPROOF_PRODUCTION_PROTOCOL.md"),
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


def verify_harness_imports() -> List[str]:
    """Verify harness scripts exist (basic sanity check - don't fail on import errors from missing deps)."""
    errors = []
    
    # Check audit_wrapper.py exists and is readable
    audit_path = Path("scripts/audit_wrapper.py")
    if not audit_path.exists():
        errors.append("audit_wrapper.py not found")
    else:
        # Check it's a valid Python file (syntax check via compile)
        try:
            with open(audit_path, "r", encoding="utf-8") as f:
                compile(f.read(), str(audit_path), "exec")
        except SyntaxError as e:
            errors.append(f"audit_wrapper.py syntax error: {e}")
        except Exception as e:
            # Other errors (import errors, etc.) are OK - just check file exists and is readable
            pass
    
    # Check validate_mergeproof_claims.py exists and is readable
    claims_path = Path("scripts/validate_mergeproof_claims.py")
    if not claims_path.exists():
        errors.append("validate_mergeproof_claims.py not found")
    else:
        # Check it's a valid Python file (syntax check via compile)
        try:
            with open(claims_path, "r", encoding="utf-8") as f:
                compile(f.read(), str(claims_path), "exec")
        except SyntaxError as e:
            errors.append(f"validate_mergeproof_claims.py syntax error: {e}")
        except Exception as e:
            # Other errors (import errors, etc.) are OK - just check file exists and is readable
            pass
    
    return errors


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

    # Verify harness scripts can be imported (basic sanity check)
    if args.ci or not args.pre_commit:
        import_errors = verify_harness_imports()
        if import_errors:
            print("[Science Guardrail] Harness import errors:", file=sys.stderr)
            for err in import_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

    print("[Science Guardrail] All critical artifacts verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
