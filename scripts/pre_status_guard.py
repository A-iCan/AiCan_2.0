#!/usr/bin/env python3
"""
pre_status_guard.py

Guard: Verify STATUS messages before posting to Team Bus.

Prevents posting misleading claims about file existence or branch state.

Usage:
    python3 scripts/pre_status_guard.py <status_message.json>

Checks:
    1. Branch context included in message
    2. Claimed files actually exist
    3. Verification commands are valid
    4. No misleading "ready" claims without evidence

Exit codes:
    0: STATUS message passes all checks
    1: STATUS message fails checks (do not post)
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]


def get_current_branch() -> str:
    """Get current git branch name."""
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip() or "unknown"
    except:
        return "unknown"


def check_branch_context(data: Dict) -> tuple[bool, str]:
    """Check if STATUS message includes branch context."""
    body = data.get("body", "")
    payload = data.get("payload", {})
    current_branch = get_current_branch()
    
    # Check various places branch might be mentioned
    branch_mentioned = (
        "branch" in body.lower() or
        "branch" in str(payload).lower() or
        payload.get("branch") is not None or
        payload.get("current_branch") is not None
    )
    
    if not branch_mentioned:
        return False, f"STATUS message missing branch context (current: {current_branch})"
    
    return True, ""


def check_file_claims(data: Dict) -> tuple[bool, List[str]]:
    """Check if claimed files exist."""
    payload = data.get("payload", {})
    missing = []
    
    # Check files_created
    if "files_created" in payload:
        for item in payload["files_created"]:
            if isinstance(item, str):
                file_path = ROOT / item
                if not file_path.exists():
                    missing.append(item)
    
    # Check files_changed
    if "files_changed" in payload:
        for item in payload["files_changed"]:
            if isinstance(item, str):
                file_path = ROOT / item
                if not file_path.exists():
                    missing.append(item)
    
    return len(missing) == 0, missing


def check_verification_commands(data: Dict) -> tuple[bool, str]:
    """Check if verification commands are valid."""
    verification = data.get("verification", {})
    if not verification:
        return True, ""  # No verification is OK
    
    command = verification.get("command", "")
    if not command:
        return True, ""  # Empty command is OK
    
    # Check if command references files that exist
    if "test -f" in command:
        import re
        matches = re.findall(r'test -f ([^\s&|]+)', command)
        for match in matches:
            file_path = ROOT / match
            if not file_path.exists():
                return False, f"Verification command references missing file: {match}"
    
    return True, ""


def check_misleading_claims(data: Dict) -> tuple[bool, List[str]]:
    """Check for misleading claims without evidence."""
    body = data.get("body", "").lower()
    payload_str = str(data.get("payload", {})).lower()
    combined = body + " " + payload_str
    
    warnings = []
    
    # Check for "ready" claims
    if "ready" in combined or "ready for" in combined:
        if "verified" not in combined and "test" not in combined and "evidence" not in combined:
            warnings.append("Claims 'ready' but no verification/evidence mentioned")
    
    # Check for "working" claims
    if "working" in combined or "works" in combined:
        if "verified" not in combined and "test" not in combined:
            warnings.append("Claims 'working' but no verification mentioned")
    
    # Check for "complete" claims
    if "complete" in combined:
        if "verified" not in combined and "test" not in combined:
            warnings.append("Claims 'complete' but no verification mentioned")
    
    return len(warnings) == 0, warnings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify STATUS message before posting to Team Bus."
    )
    parser.add_argument(
        "status_file",
        type=str,
        help="Path to STATUS message JSON file",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on warnings (default: warnings only)",
    )
    
    args = parser.parse_args()
    
    status_path = Path(args.status_file)
    if not status_path.exists():
        print(f"❌ Status file not found: {status_path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(status_path) as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error parsing JSON: {e}", file=sys.stderr)
        sys.exit(1)
    
    errors = []
    warnings = []
    
    # Check 1: Branch context
    has_branch, branch_msg = check_branch_context(data)
    if not has_branch:
        errors.append(f"❌ {branch_msg}")
    
    # Check 2: File claims
    files_exist, missing = check_file_claims(data)
    if not files_exist:
        errors.append(f"❌ Claimed files missing: {', '.join(missing[:5])}")
        if len(missing) > 5:
            errors.append(f"   ... and {len(missing) - 5} more")
    
    # Check 3: Verification commands
    cmd_valid, cmd_msg = check_verification_commands(data)
    if not cmd_valid:
        errors.append(f"❌ {cmd_msg}")
    
    # Check 4: Misleading claims
    no_misleading, misleading_warnings = check_misleading_claims(data)
    if not no_misleading:
        if args.strict:
            errors.extend([f"❌ {w}" for w in misleading_warnings])
        else:
            warnings.extend([f"⚠️  {w}" for w in misleading_warnings])
    
    # Report
    if errors:
        print("❌ STATUS MESSAGE FAILED VERIFICATION:", file=sys.stderr)
        print("", file=sys.stderr)
        for error in errors:
            print(f"   {error}", file=sys.stderr)
        print("", file=sys.stderr)
        print("   DO NOT POST to Team Bus until fixed.", file=sys.stderr)
        sys.exit(1)
    
    if warnings:
        print("⚠️  STATUS MESSAGE HAS WARNINGS:", file=sys.stderr)
        print("", file=sys.stderr)
        for warning in warnings:
            print(f"   {warning}", file=sys.stderr)
        print("", file=sys.stderr)
        if args.strict:
            print("   (--strict mode: treating warnings as errors)", file=sys.stderr)
            sys.exit(1)
    
    print("✅ STATUS message passes all checks")
    print(f"   Current branch: {get_current_branch()}")
    print("   Ready to post to Team Bus")
    sys.exit(0)


if __name__ == "__main__":
    main()

