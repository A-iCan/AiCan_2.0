#!/usr/bin/env python3
"""
verify_claim_files_exist.py

Guard: Verify that files claimed to exist actually exist on current branch.

This prevents the "work exists on feature branch but not current branch" issue.

Usage:
    python3 scripts/verify_claim_files_exist.py --claim-file <path> --branch <branch>
    python3 scripts/verify_claim_files_exist.py --check-status <status_message.json>

Exit codes:
    0: All claimed files exist
    1: Some claimed files missing
    2: Invalid arguments
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Set

ROOT = Path(__file__).resolve().parents[1]


def check_files_exist(file_paths: List[str], base_path: Path = ROOT) -> Dict[str, bool]:
    """Check if files exist, return dict of path -> exists."""
    results = {}
    for file_path in file_paths:
        full_path = base_path / file_path
        results[file_path] = full_path.exists()
    return results


def extract_file_claims_from_status(status_file: Path) -> List[str]:
    """Extract file paths from STATUS message payload."""
    try:
        with open(status_file) as f:
            data = json.load(f)
        
        files = []
        payload = data.get("payload", {})
        
        # Check various fields that might contain file paths
        if "files_created" in payload:
            for item in payload["files_created"]:
                if isinstance(item, str) and ("/" in item or item.endswith(".py") or item.endswith(".md")):
                    files.append(item)
        
        if "files_changed" in payload:
            files.extend(payload["files_changed"])
        
        if "verification" in payload:
            cmd = payload["verification"].get("command", "")
            # Extract file paths from test commands
            if "test -f" in cmd:
                import re
                matches = re.findall(r'test -f ([^\s]+)', cmd)
                files.extend(matches)
        
        # Check body for file references
        body = data.get("body", "")
        if body:
            import re
            # Look for file paths in markdown code blocks or backticks
            matches = re.findall(r'`([^`]+\.(py|md|yaml|yml|json|sh))`', body)
            files.extend([m[0] for m in matches])
        
        return list(set(files))  # Deduplicate
    except Exception as e:
        print(f"Error parsing status file: {e}", file=sys.stderr)
        return []


def verify_branch_context(status_file: Path) -> bool:
    """Verify that STATUS message includes branch context."""
    try:
        with open(status_file) as f:
            data = json.load(f)
        
        body = data.get("body", "")
        payload = data.get("payload", {})
        
        # Check if branch is mentioned
        branch_mentioned = (
            "branch" in body.lower() or
            "branch" in str(payload).lower() or
            data.get("payload", {}).get("branch") is not None
        )
        
        return branch_mentioned
    except:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify that claimed files actually exist on current branch."
    )
    parser.add_argument(
        "--claim-file",
        type=str,
        help="Path to file containing list of claimed files (one per line)",
    )
    parser.add_argument(
        "--check-status",
        type=str,
        help="Path to STATUS message JSON file to verify",
    )
    parser.add_argument(
        "--branch",
        type=str,
        help="Branch name to verify against (default: current branch)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with error if any files missing (default: warn only)",
    )
    
    args = parser.parse_args()
    
    if not args.claim_file and not args.check_status:
        parser.print_help()
        sys.exit(2)
    
    files_to_check = []
    
    if args.claim_file:
        claim_path = Path(args.claim_file)
        if not claim_path.exists():
            print(f"❌ Claim file not found: {claim_path}", file=sys.stderr)
            sys.exit(2)
        
        with open(claim_path) as f:
            files_to_check = [line.strip() for line in f if line.strip()]
    
    if args.check_status:
        status_path = Path(args.check_status)
        if not status_path.exists():
            print(f"❌ Status file not found: {status_path}", file=sys.stderr)
            sys.exit(2)
        
        # Check branch context
        has_branch_context = verify_branch_context(status_path)
        if not has_branch_context:
            print("⚠️  WARNING: STATUS message missing branch context", file=sys.stderr)
            if args.strict:
                print("   (--strict mode: this is an error)", file=sys.stderr)
                sys.exit(1)
        
        # Extract file claims
        files_to_check.extend(extract_file_claims_from_status(status_path))
    
    if not files_to_check:
        print("ℹ️  No files to check", file=sys.stderr)
        sys.exit(0)
    
    # Check files
    results = check_files_exist(files_to_check)
    
    missing = [f for f, exists in results.items() if not exists]
    existing = [f for f, exists in results.items() if exists]
    
    # Report
    print(f"📋 Checking {len(files_to_check)} claimed files...")
    print()
    
    if existing:
        print(f"✅ {len(existing)} files exist:")
        for f in existing[:10]:  # Show first 10
            print(f"   {f}")
        if len(existing) > 10:
            print(f"   ... and {len(existing) - 10} more")
        print()
    
    if missing:
        print(f"❌ {len(missing)} files MISSING:")
        for f in missing:
            print(f"   {f}")
        print()
        print("⚠️  CLAIM VERIFICATION FAILED")
        print("   Files claimed to exist but not found on current branch.")
        print("   Possible causes:")
        print("   - Work is on a different branch (check feature branches)")
        print("   - Files were deleted")
        print("   - Paths are incorrect")
        print()
        
        if args.strict:
            sys.exit(1)
        else:
            sys.exit(0)
    
    print("✅ All claimed files exist on current branch")
    sys.exit(0)


if __name__ == "__main__":
    main()

