#!/usr/bin/env python3
"""
verify_claim.py

Minimal claims hygiene checker for outbound text, with a focus on MergeProof.

Usage:
    python scripts/verify_claim.py path/to/file1.md [path/to/file2.md ...]
    python scripts/verify_claim.py --stdin  < some_text.txt

Exit codes:
    0 = all clear
    1 = forbidden phrase detected
    2 = usage error
"""

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

# --------- CONFIG: MERGEPROOF CLAIM RULES ---------

MERGEPROOF_FORBIDDEN_PHRASES = [
    "fully autonomous ci autopilot",
    "fully-autonomous ci autopilot",
    "set-and-forget ci",
    "set and forget ci",
    "one-click ci autopilot",
    "one click ci autopilot",
    "production-ready mergeproof saas",
    "mergeproof saas product",
    "mergeproof is a self-serve saas",
    "guaranteed ci improvement",
    "guaranteed revenue uplift",
]

MERGEPROOF_ALLOWED_DESCRIPTORS = [
    "guided pilot service",
    "guided ci test-hardening sprint",
    "internal alpha service",
    "dogfood-ready",
    "pilot engagement",
    "human-operated service using internal tools",
]


def normalize(text: str) -> str:
    return text.lower()


def check_text(label: str, text: str) -> List[Tuple[str, str]]:
    """
    Return list of (phrase, label) for each forbidden phrase found.
    """
    norm = normalize(text)
    hits: List[Tuple[str, str]] = []
    for phrase in MERGEPROOF_FORBIDDEN_PHRASES:
        if phrase in norm:
            hits.append((phrase, label))
    return hits


def read_path(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception as e:
        raise RuntimeError(f"Failed to read {path}: {e}") from e


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify outbound claims hygiene.")
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read content from stdin instead of files.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Files to check for forbidden claims.",
    )
    args = parser.parse_args(argv)

    if not args.stdin and not args.paths:
        parser.print_usage(sys.stderr)
        raise SystemExit(2)

    return args


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    violations: List[Tuple[str, str]] = []

    if args.stdin:
        text = sys.stdin.read()
        violations.extend(check_text("<stdin>", text))

    for p in args.paths:
        path = Path(p)
        if not path.is_file():
            print(f"[verify_claim] WARNING: {path} does not exist or is not a file.", file=sys.stderr)
            continue
        text = read_path(path)
        violations.extend(check_text(str(path), text))

    if violations:
        print("[verify_claim] Forbidden MergeProof claims detected:", file=sys.stderr)
        for phrase, label in violations:
            print(f"  - '{phrase}' found in {label}", file=sys.stderr)

        print(
            "\n[verify_claim] Allowed ways to describe MergeProof include:",
            file=sys.stderr,
        )
        for desc in MERGEPROOF_ALLOWED_DESCRIPTORS:
            print(f"  - {desc}", file=sys.stderr)

        return 1

    print("[verify_claim] OK: no forbidden MergeProof claims found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
