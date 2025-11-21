#!/usr/bin/env python3
"""
Guard against false claims in status reports.

This script verifies that claims made in status reports are backed by evidence.
It prevents the recurrence of false claims by requiring verification.

Usage:
    python3 scripts/verify_claims_guard.py --claim "33 entries" --verify "python3 scripts/verify_monetization_metrics.py"
"""
import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Optional


def run_verification(command: str) -> tuple[int, str, str]:
    """Run verification command and return (exit_code, stdout, stderr)."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return 1, "", "Verification command timed out after 30s"
    except Exception as exc:
        return 1, "", f"Verification failed: {exc}"


def verify_claim(claim: str, verification_command: str, expected_pattern: Optional[str] = None) -> bool:
    """
    Verify a claim by running a verification command.
    
    Args:
        claim: The claim being made (e.g., "33 entries")
        verification_command: Command to run for verification
        expected_pattern: Optional pattern to search for in output
    
    Returns:
        True if claim is verified, False otherwise
    """
    print(f"[VERIFY] Claim: {claim}")
    print(f"[VERIFY] Running: {verification_command}")
    
    exit_code, stdout, stderr = run_verification(verification_command)
    
    if exit_code != 0:
        print(f"[FAIL] Verification command failed (exit code {exit_code})", file=sys.stderr)
        if stderr:
            print(f"[FAIL] stderr: {stderr}", file=sys.stderr)
        return False
    
    output = stdout + stderr
    
    if expected_pattern:
        if expected_pattern in output:
            print(f"[OK  ] Claim verified: pattern '{expected_pattern}' found in output")
            return True
        else:
            print(f"[FAIL] Claim NOT verified: pattern '{expected_pattern}' not found", file=sys.stderr)
            print(f"[FAIL] Output: {output[:200]}", file=sys.stderr)
            return False
    
    # If no pattern, just check that command succeeded
    print(f"[OK  ] Claim verified: verification command succeeded")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Guard against false claims by requiring verification"
    )
    parser.add_argument(
        "--claim",
        required=True,
        help="The claim being made (e.g., '33 entries')",
    )
    parser.add_argument(
        "--verify",
        required=True,
        help="Command to run for verification",
    )
    parser.add_argument(
        "--pattern",
        help="Optional pattern to search for in verification output",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail if verification doesn't match pattern exactly",
    )
    
    args = parser.parse_args()
    
    is_verified = verify_claim(args.claim, args.verify, args.pattern)
    
    if not is_verified:
        print("\n[ERROR] Claim verification failed. Do not make this claim without evidence.", file=sys.stderr)
        return 1
    
    print("\n[OK  ] Claim verified. Safe to include in status report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

