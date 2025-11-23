#!/usr/bin/env python3
"""
Log MergeProof audit run to audit_runs.jsonl

Usage:
    python scripts/log_audit_run.py --summary <path-to-summary.json>
"""

import argparse
import fcntl
import json
import os
import platform
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def get_engine_commit(engine_root: str | Path | None = None) -> str:
    """Get the engine commit SHA from the MergeProof engine repository."""
    try:
        root = engine_root or Path(__file__).parent.parent
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root),
            check=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip()
    except Exception:
        return "UNKNOWN"


def get_engine_version(engine_root: str | Path | None = None) -> str:
    """Get the engine version label from DevAge/mergeproof_notebook/engine_version.txt."""
    try:
        root = engine_root or Path(__file__).parent.parent
        version_path = root / "DevAge" / "mergeproof_notebook" / "engine_version.txt"
        if version_path.is_file():
            return version_path.read_text(encoding="utf-8").strip()
    except Exception:
        pass
    return "UNKNOWN"


def load_summary(summary_path: Path) -> dict:
    """Load summary.json"""
    with summary_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def log_audit_run(summary_path: Path, audit_runs_path: Path, repo_slug: Optional[str] = None, audit_date: Optional[str] = None) -> None:
    """Append audit run record to audit_runs.jsonl"""
    summary = load_summary(summary_path)
    
    # Ensure engine_commit and engine_version are in summary.json (if not already present)
    needs_update = False
    if "engine_commit" not in summary:
        summary["engine_commit"] = get_engine_commit()
        needs_update = True
    if "engine_version" not in summary:
        summary["engine_version"] = get_engine_version()
        needs_update = True
    
    if needs_update:
        # Write updated summary back atomically
        tmp_fd, tmp_path = tempfile.mkstemp(
            suffix='.json',
            dir=summary_path.parent,
            text=True
        )
        try:
            with os.fdopen(tmp_fd, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2)
            os.replace(tmp_path, summary_path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    
    # Extract data from summary, use provided parameters if available
    repo_full_name = summary.get("repo_full_name", "UNKNOWN/UNKNOWN")
    # Use provided repo_slug or extract from summary/path
    if not repo_slug:
        repo_slug = summary.get("subject_id") or summary_path.parent.parent.name
    
    branch = summary.get("branch", "main")
    # Use provided audit_date or get from summary
    if not audit_date:
        audit_date = summary.get("audit_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    verdict = summary.get("verdict", "UNKNOWN")
    risk_score = summary.get("risk_score")
    
    metrics = summary.get("metrics", {})
    num_tests = metrics.get("num_tests", 0)
    num_failures = metrics.get("num_failures", 0)
    
    findings = summary.get("findings", [])
    num_findings = len(findings)
    
    # Get runtime from engine_metadata if available
    engine_metadata = summary.get("engine_metadata", {})
    runtime_seconds = engine_metadata.get("elapsed_seconds")
    if runtime_seconds is None:
        runtime_seconds = None  # Will be null in JSON
    
    # Construct relative paths from workspace root
    workspace_root = Path(__file__).parent.parent
    
    # Resolve to absolute paths first
    summary_path_abs = summary_path.resolve()
    workspace_root_abs = workspace_root.resolve()
    
    # Get relative path if within workspace, otherwise use absolute
    try:
        summary_rel = summary_path_abs.relative_to(workspace_root_abs)
    except ValueError:
        # If not in workspace, use absolute path
        summary_rel = summary_path_abs
    
    report_rel = summary_path_abs.parent / "report.md"
    if report_rel.exists():
        try:
            report_rel = report_rel.relative_to(workspace_root_abs)
        except ValueError:
            report_rel = report_rel
    else:
        report_rel = None
    
    # Create audit run record
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "repo_full_name": repo_full_name,
        "repo_slug": repo_slug,
        "branch": branch,
        "date": audit_date,
        "summary_path": str(summary_rel),
        "report_path": str(report_rel) if report_rel else None,
        "verdict": verdict,
        "risk_score": risk_score,
        "num_tests": num_tests,
        "num_failures": num_failures,
        "num_findings": num_findings,
        "runtime_seconds": runtime_seconds,
        "error": None
    }
    
    # Ensure audit_runs.jsonl exists and append atomically with file locking
    audit_runs_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Atomic append with file locking to prevent race conditions
    with audit_runs_path.open("a", encoding="utf-8") as f:
        try:
            # Acquire exclusive lock (blocks until available)
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            json.dump(record, f, ensure_ascii=False)
            f.write("\n")
            f.flush()  # Ensure written to disk
        finally:
            # Release lock
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    
    print(f"[MergeProof] Logged audit run to {audit_runs_path}")
    print(f"  Repo: {repo_full_name}")
    print(f"  Verdict: {verdict}")
    print(f"  Risk Score: {risk_score}")


def log_audit_environment(
    summary_path: Path,
    environment_path: Path,
    repo_slug: Optional[str] = None,
    audit_date: Optional[str] = None
) -> None:
    """Append environment metadata to audit_environment.jsonl for reproducibility"""
    summary = load_summary(summary_path)
    
    # Extract subject_id from summary or use provided repo_slug
    subject_id = repo_slug or summary.get("subject_id") or summary_path.parent.parent.name
    repo_url = summary.get("repo_url", "UNKNOWN")
    branch = summary.get("branch", "main")
    if not audit_date:
        audit_date = summary.get("audit_date", datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    
    # Get Python version
    python_version = sys.version.split()[0]
    
    # Get platform info (uname -a equivalent)
    try:
        uname_result = subprocess.run(
            ["uname", "-a"],
            capture_output=True,
            text=True,
            timeout=5
        )
        platform_info = uname_result.stdout.strip() if uname_result.returncode == 0 else platform.uname()._asdict()
    except Exception:
        platform_info = str(platform.uname())
    
    # Get engine commit and version (git rev-parse HEAD from engine repo)
    engine_commit = get_engine_commit()
    engine_version = get_engine_version()
    
    # Create environment record
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "subject_id": subject_id,
        "repo_url": repo_url,
        "branch": branch,
        "audit_date": audit_date,
        "python_version": python_version,
        "platform": str(platform_info),
        "engine_commit": engine_commit,
        "engine_version": engine_version,
        "random_seed": None,
        "notes": "Single-trial MergeProof audit, double-blind protocol"
    }
    
    # Ensure environment log exists and append atomically with file locking
    environment_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Atomic append with file locking to prevent race conditions
    with environment_path.open("a", encoding="utf-8") as f:
        try:
            # Acquire exclusive lock (blocks until available)
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            json.dump(record, f, ensure_ascii=False)
            f.write("\n")
            f.flush()  # Ensure written to disk
        finally:
            # Release lock
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    
    print(f"[MergeProof] Logged environment metadata to {environment_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Log MergeProof audit run to audit_runs.jsonl")
    parser.add_argument(
        "--summary",
        required=True,
        type=Path,
        help="Path to summary.json from audit"
    )
    parser.add_argument(
        "--audit-runs",
        type=Path,
        default=Path(__file__).parent.parent / "mergeproof_notebook" / "experiments" / "audit_runs.jsonl",
        help="Path to audit_runs.jsonl (default: mergeproof_notebook/experiments/audit_runs.jsonl)"
    )
    parser.add_argument(
        "--repo-slug",
        type=str,
        default=None,
        help="Neutral subject identifier (e.g., SUBJECT_ALPHA). If not provided, extracted from summary or path."
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Audit date in YYYY-MM-DD format. If not provided, extracted from summary."
    )
    parser.add_argument(
        "--log-environment",
        action="store_true",
        help="Also log environment metadata to audit_environment.jsonl"
    )
    parser.add_argument(
        "--environment-path",
        type=Path,
        default=Path(__file__).parent.parent / "mergeproof_notebook" / "experiments" / "audit_environment.jsonl",
        help="Path to audit_environment.jsonl (default: mergeproof_notebook/experiments/audit_environment.jsonl)"
    )
    
    args = parser.parse_args()
    
    if not args.summary.exists():
        print(f"ERROR: Summary file not found: {args.summary}", file=sys.stderr)
        return 1
    
    try:
        log_audit_run(args.summary, args.audit_runs, args.repo_slug, args.date)
        
        # Optionally log environment metadata
        if args.log_environment:
            log_audit_environment(args.summary, args.environment_path, args.repo_slug, args.date)
        
        return 0
    except Exception as e:
        print(f"ERROR: Failed to log audit run: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
