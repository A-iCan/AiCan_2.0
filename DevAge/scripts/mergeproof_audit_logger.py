#!/usr/bin/env python
"""
MergeProof Audit Logger (SOP v25.2 Compliant).

Appends a single line to MERGEPROOF_AUDIT_REPORT.md with atomic write protocol.

Usage:
    python scripts/mergeproof_audit_logger.py \
        --pr-number 123 \
        --commit-sha "$GITHUB_SHA" \
        --profile monetization \
        --ev-json artifacts/mergeproof_ev.json \
        --science-json artifacts/mergeproof_science.json \
        --quality-status "$QUALITY_STATUS" \
        --decision "MERGED" \
        --actor "$GITHUB_ACTOR"
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


AUDIT_PATH = Path("MERGEPROOF_AUDIT_REPORT.md")


def emit_verification(agent_id: str, command: str, output: str) -> Dict[str, Any]:
    """Emit verification block per SOP §5."""
    return {
        "command": command,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
    }


def load_json(path: Path) -> Optional[Dict[str, Any]]:
    """Load JSON file, return None if not found."""
    if not path.is_file():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        sys.stderr.write(f"[ERROR] mergeproof_audit_logger: failed to load {path}: {e}\n")
        return None


def ensure_header(audit_path: Path) -> None:
    """Ensure audit file exists with header (atomic write)."""
    if audit_path.exists():
        return
    
    header = (
        "# MergeProof Audit Report\n\n"
        "| timestamp_utc | pr_number | commit_sha | profile | decision | "
        "ev_usd | ev_reason | science_ok | science_reason | quality_status | actor | verification |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    )
    
    # Atomic write per SOP §5
    tmp_path = Path(f"{audit_path}.tmp.{os.getpid()}")
    try:
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8") as f:
            f.write(header)
        tmp_path.rename(audit_path)
    except Exception as e:
        if tmp_path.exists():
            tmp_path.unlink()
        raise RuntimeError(f"Failed to create audit header: {e}") from e


def escape_tsv(value: str) -> str:
    """Escape pipe characters and newlines for TSV format."""
    return value.replace("|", "\\|").replace("\n", " ").replace("\r", "")


def append_row_atomic(
    audit_path: Path,
    pr_number: int,
    commit_sha: str,
    profile: str,
    decision: str,
    quality_status: str,
    actor: str,
    ev_info: Optional[Dict[str, Any]],
    science_info: Optional[Dict[str, Any]],
    verification: Optional[Dict[str, Any]] = None,
) -> None:
    """Append row to audit file with atomic write protocol + file locking (SOP §5)."""
    try:
        import fcntl
    except ImportError:
        # Windows doesn't have fcntl, use alternative locking
        fcntl = None
    
    timestamp = datetime.now(timezone.utc).isoformat()
    
    ev_usd = ""
    ev_reason = ""
    if ev_info is not None:
        ev_usd = str(ev_info.get("ev_usd", ""))
        ev_reason = escape_tsv(str(ev_info.get("reason", "")))
    
    science_ok = ""
    science_reason = ""
    if science_info is not None:
        science_ok = str(science_info.get("ok", ""))
        science_reason = escape_tsv(str(science_info.get("reason", "")))
    
    verification_str = escape_tsv(json.dumps(verification) if verification else "")
    
    row = (
        f"| {timestamp} | {pr_number} | {commit_sha} | {profile} | {decision} | "
        f"{ev_usd} | {ev_reason} | {science_ok} | {science_reason} | {quality_status} | {actor} | {verification_str} |\n"
    )
    
    # Atomic append per SOP §5: tmp → move protocol + file locking
    tmp_path = Path(f"{audit_path}.tmp.{os.getpid()}.{os.urandom(4).hex()}")
    try:
        # Ensure directory exists
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Read existing content with file lock
        existing_content = ""
        if audit_path.exists():
            with audit_path.open("r+", encoding="utf-8") as f:
                if fcntl is not None:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)  # Exclusive lock
                existing_content = f.read()
                # Lock released when file closes
        
        # Write to temp file
        with tmp_path.open("w", encoding="utf-8") as f:
            f.write(existing_content)
            f.write(row)
            f.flush()
            os.fsync(f.fileno())  # Force write to disk
        
        # Atomic move (atomic operation)
        tmp_path.rename(audit_path)
    except Exception as e:
        # Cleanup on failure
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass
        raise RuntimeError(f"Failed to append audit row: {e}") from e


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr-number", type=int, required=True)
    parser.add_argument("--commit-sha", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--decision", required=True, help="e.g. MERGED, REJECTED, PENDING")
    parser.add_argument("--quality-status", required=True, help="e.g. PASSED or FAILED")
    parser.add_argument("--actor", required=True, help="GitHub actor")
    parser.add_argument("--ev-json", help="Path to mergeproof_ev.json", default=None)
    parser.add_argument("--science-json", help="Path to mergeproof_science.json", default=None)
    args = parser.parse_args()
    
    try:
        ev_info = load_json(Path(args.ev_json)) if args.ev_json else None
        science_info = load_json(Path(args.science_json)) if args.science_json else None
        
        ensure_header(AUDIT_PATH)
        
        # Generate verification block
        verification = emit_verification(
            agent_id="mergeproof_audit_logger",
            command=f"python scripts/mergeproof_audit_logger.py --pr-number {args.pr_number} --decision {args.decision}",
            output=f"Row appended: PR {args.pr_number}, decision {args.decision}",
        )
        
        append_row_atomic(
            pr_number=args.pr_number,
            commit_sha=args.commit_sha,
            profile=args.profile,
            decision=args.decision,
            quality_status=args.quality_status,
            actor=args.actor,
            ev_info=ev_info,
            science_info=science_info,
            verification=verification,
        )
        
        print("MergeProof audit row appended.")
        return 0
    except Exception as e:
        sys.stderr.write(f"[ERROR] mergeproof_audit_logger: {e}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())

