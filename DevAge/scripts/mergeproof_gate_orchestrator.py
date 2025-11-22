#!/usr/bin/env python
"""
MergeProof Gate Orchestrator (SOP v25.2 Compliant).

Reads outputs from:
- Quality stage (via env or file)
- EV gate (artifacts/mergeproof_ev.json)
- Science gate (artifacts/mergeproof_science.json)

Then decides whether the PR passes the MergeProof gate and prints a human-readable
summary.

Usage:
    python scripts/mergeproof_gate_orchestrator.py \
        --pr-number "$PR_NUMBER" \
        --quality-status "$QUALITY_STATUS" \
        --ev-json artifacts/mergeproof_ev.json \
        --science-json artifacts/mergeproof_science.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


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
        sys.stderr.write(f"WARNING: JSON file not found at {path}\n")
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        sys.stderr.write(f"[ERROR] mergeproof_gate_orchestrator: failed to load {path}: {e}\n")
        return None


def load_cursor_cli_summary(path: Optional[Path]) -> Optional[Dict[str, Any]]:
    """Load Cursor CLI summary from mergeproof_summary.txt file."""
    if not path or not path.is_file():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            content = f.read().strip()
            # Find MERGEPROOF_SUMMARY line
            for line in reversed(content.split('\n')):
                if line.startswith("MERGEPROOF_SUMMARY:"):
                    json_part = line[len("MERGEPROOF_SUMMARY:"):].strip()
                    return json.loads(json_part)
    except Exception as e:
        sys.stderr.write(f"[WARNING] Failed to parse Cursor CLI summary: {e}\n")
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr-number", type=int, required=True)
    parser.add_argument("--quality-status", required=True, help="PASSED or FAILED")
    parser.add_argument("--ev-json", required=True)
    parser.add_argument("--science-json", required=True)
    parser.add_argument("--cursor-cli-json", default="", help="Optional: path to Cursor CLI summary file")
    args = parser.parse_args()

    ev_info = load_json(Path(args.ev_json))
    science_info = load_json(Path(args.science_json))
    cursor_cli_info = load_cursor_cli_summary(Path(args.cursor_cli_json)) if args.cursor_cli_json else None

    quality_ok = args.quality_status.upper() == "PASSED"
    ev_ok = bool(ev_info and ev_info.get("ok"))
    science_ok = bool(science_info and science_info.get("ok"))
    
    # Cursor CLI is optional - only block if it found critical issues
    cursor_cli_ok = True
    if cursor_cli_info:
        critical_count = cursor_cli_info.get("critical", 0) or 0
        cursor_cli_ok = critical_count == 0

    reasons = []
    if not quality_ok:
        reasons.append("QUALITY FAILED")
    if not ev_ok:
        ev_reason = (ev_info or {}).get("reason", "unknown")
        reasons.append(f"EV FAILED ({ev_reason})")
    if not science_ok:
        science_reason = (science_info or {}).get("reason", "unknown")
        reasons.append(f"SCIENCE FAILED ({science_reason})")
    if not cursor_cli_ok:
        critical_count = (cursor_cli_info or {}).get("critical", 0) or 0
        reasons.append(f"CURSOR CLI FAILED ({critical_count} critical issues)")

    all_ok = quality_ok and ev_ok and science_ok and cursor_cli_ok

    # Generate verification block
    cursor_status = "OK" if cursor_cli_ok else ("FAIL" if cursor_cli_info else "SKIPPED")
    verification = emit_verification(
        agent_id="mergeproof_gate_orchestrator",
        command=f"python scripts/mergeproof_gate_orchestrator.py --pr-number {args.pr_number}",
        output=f"Gate {'PASSED' if all_ok else 'FAILED'}: quality={quality_ok}, ev={ev_ok}, science={science_ok}, cursor_cli={cursor_status}",
    )

    print("MergeProof Gate Summary")
    print("=======================")
    print(f"PR: {args.pr_number}")
    print(f"Quality: {'OK' if quality_ok else 'FAIL'}")
    print(f"EV: {'OK' if ev_ok else 'FAIL'}")
    print(f"Science: {'OK' if science_ok else 'FAIL'}")
    print(f"Cursor CLI: {cursor_status}")
    print(f"Verification: {json.dumps(verification)}")

    if all_ok:
        print("RESULT: PASS (MergeProof gate satisfied)")
        return 0

    print("RESULT: FAIL (MergeProof gate not satisfied)")
    for r in reasons:
        print(f"- {r}")
    return 1


if __name__ == "__main__":
    sys.exit(main())

