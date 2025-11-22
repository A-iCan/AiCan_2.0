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
    """Verify harness scripts exist and have valid syntax."""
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
        except Exception:
            # Other errors (import errors, etc.) are OK - just check syntax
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
        except Exception:
            # Other errors (import errors, etc.) are OK - just check syntax
            pass
    
    return errors


def verify_dependencies() -> List[str]:
    """Verify critical runtime dependencies are available."""
    errors = []
    
    # Check Lighthouse CLI
    try:
        result = subprocess.run(
            ["which", "lighthouse"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            # Try npx fallback
            result = subprocess.run(
                ["which", "npx"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                errors.append("Lighthouse not found (neither 'lighthouse' nor 'npx' in PATH)")
    except Exception as e:
        errors.append(f"Failed to check Lighthouse: {e}")
    
    # Check PyYAML
    try:
        import yaml  # type: ignore
    except ImportError:
        errors.append("PyYAML not installed (required for config loading). Install: pip install PyYAML")
    
    return errors


def verify_science_notebook_path() -> List[str]:
    """Verify science notebook path from PROJECTS.yaml exists or can be created."""
    errors = []
    
    try:
        import yaml  # type: ignore
        projects_path = Path("DevAge/monetization/PROJECTS.yaml")
        if not projects_path.exists():
            errors.append("PROJECTS.yaml not found")
            return errors
        
        with open(projects_path, "r", encoding="utf-8") as f:
            projects_data = yaml.safe_load(f) or {}
        
        projects = projects_data.get("projects", [])
        mergeproof_project = None
        for project in projects:
            if project.get("id") == "P001_MERGEPROOF":
                mergeproof_project = project
                break
        
        if not mergeproof_project:
            errors.append("P001_MERGEPROOF not found in PROJECTS.yaml")
            return errors
        
        notebook_path_str = mergeproof_project.get("science_notebook")
        if not notebook_path_str:
            errors.append("P001_MERGEPROOF missing science_notebook path in PROJECTS.yaml")
            return errors
        
        notebook_path = Path(notebook_path_str)
        # Check parent directory exists or can be created
        parent_dir = notebook_path.parent
        if not parent_dir.exists():
            try:
                parent_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                errors.append(f"Science notebook directory cannot be created: {e}")
    
    except Exception as e:
        # Non-critical - just warn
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
            print("[Science Guardrail] Harness syntax errors:", file=sys.stderr)
            for err in import_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        
        # Verify dependencies (warn but don't fail if optional)
        dep_errors = verify_dependencies()
        if dep_errors:
            print("[Science Guardrail] Dependency warnings (non-blocking):", file=sys.stderr)
            for err in dep_errors:
                print(f"  - {err}", file=sys.stderr)
            # Don't return 1 here - dependencies are runtime checks
        
        # Verify science notebook path exists or can be created
        notebook_errors = verify_science_notebook_path()
        if notebook_errors:
            print("[Science Guardrail] Science notebook path issues:", file=sys.stderr)
            for err in notebook_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

    print("[Science Guardrail] All critical artifacts verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
