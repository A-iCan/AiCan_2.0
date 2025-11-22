#!/usr/bin/env python
"""
scripts/verify_mergeproof_claims.py

Purpose
-------
Adversarial claims-hygiene checker for all text that mentions "MergeProof".

This script enforces the rules in:
    DevAge/coordination/MERGEPROOF_CLAIMS_SPEC.md

It is deliberately simple and dependency-free:
    - stdlib only
    - no ML, no network calls

Usage
-----
    python scripts/verify_mergeproof_claims.py path/to/file1.md path/to/file2.txt ...

Exit codes
----------
    0  = all files either contain no MergeProof claims OR only allowed patterns
    1  = one or more violations were found

Intended integrations
---------------------
    - Locally, via pre-commit or as a manual check.
    - In CI (Scientific Gate) once GitHub Actions is re-enabled.

Design constraints
------------------
    - Adversarial: errs on the side of FAIL to avoid over-claiming.
    - Only activates when "MergeProof" appears in the file.
    - Does NOT attempt to parse Markdown/HTML semantically; pure text scan.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Patterns — tuned for MergeProof claims hygiene
# ---------------------------------------------------------------------------

# Forbidden phrases (case-insensitive).
# These are "hard-block" patterns that should not appear in any MergeProof context.
FORBIDDEN_PATTERNS = [
    # Overstated productization
    r"\bmergeproof\b.*\bproduction[- ]ready\b",
    r"\bproduction[- ]ready\b.*\bmergeproof\b",
    r"\bmergeproof\b.*\bself[- ]serve\b",
    r"\bself[- ]serve\b.*\bmergeproof\b",
    r"\bmergeproof\b.*\b(one[- ]click|1[- ]click)\b.*\b(ci|autopilot)\b",
    r"\bone[- ]click\b.*\bmergeproof\b",

    # Absolute guarantees
    r"\bmergeproof\b.*\bguarantee(s|d)?\b.*\b(no regressions|regression[- ]free|zero bugs)\b",
    r"\bguarantee(s|d)?\b.*\bmergeproof\b.*\b(no regressions|regression[- ]free|zero bugs)\b",
    r"\bmergeproof\b.*\b100%\b.*\b(reliable|safe|bug[- ]free)\b",

    # SaaS GA claims
    r"\bmergeproof\b.*\b(saas)\b.*\b(available|today|general(ly)? available)\b",
    r"\bmergeproof\b.*\bga\b\b",  # rough, but catches "GA" near MergeProof

    # Evidence inflation
    r"\bmergeproof\b.*\b(dozens|hundreds|thousands)\b.*\b(team|customer|org)s?\b",
]

# Conditional patterns:
# Numeric claims that MUST be tied to a specific pilot artifact.
CONDITIONAL_NUMERIC_PATTERNS = [
    # e.g., "MergeProof improved CI pass rate by 23%"
    r"\bmergeproof\b.*\b(improve[sd]?|increase[sd]?|reduc(?:ed|es|ing))\b.*\b\d{1,3}%\b",
    # e.g., "MergeProof reduced time-to-green by 120 seconds"
    r"\bmergeproof\b.*\b(improve[sd]?|increase[sd]?|reduc(?:ed|es|ing))\b.*\b\d+\s*(seconds?|mins?|minutes?)\b",
]


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Violation:
    filepath: Path
    lineno: int
    kind: str  # "FORBIDDEN" or "CONDITIONAL"
    pattern: str
    line: str

    def format(self) -> str:
        return (
            f"[{self.kind}] {self.filepath}:{self.lineno}: "
            f"pattern={self.pattern!r} line={self.line.strip()!r}"
        )


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def file_mentions_mergeproof(text: str) -> bool:
    """Quick check: only run expensive scans if 'MergeProof' appears at all."""
    return "mergeproof" in text.lower()


def scan_file(path: Path) -> List[Violation]:
    violations: List[Violation] = []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:
        violations.append(
            Violation(
                filepath=path,
                lineno=0,
                kind="ERROR",
                pattern="READ_ERROR",
                line=f"Error reading file: {exc}",
            )
        )
        return violations

    if not file_mentions_mergeproof(text):
        return violations  # no MergeProof, no problem

    # Pre-compile regexes (case-insensitive).
    forbidden_res = [re.compile(pat, re.IGNORECASE) for pat in FORBIDDEN_PATTERNS]
    conditional_res = [re.compile(pat, re.IGNORECASE) for pat in CONDITIONAL_NUMERIC_PATTERNS]

    for lineno, line in enumerate(text.splitlines(), start=1):
        lower = line.lower()
        if "mergeproof" not in lower:
            continue

        # Forbidden checks
        for pat, rex in zip(FORBIDDEN_PATTERNS, forbidden_res):
            if rex.search(line):
                violations.append(
                    Violation(
                        filepath=path,
                        lineno=lineno,
                        kind="FORBIDDEN",
                        pattern=pat,
                        line=line,
                    )
                )

        # Conditional numeric checks:
        # if we see a numeric claim, we require the file to mention an eval artifact.
        for pat, rex in zip(CONDITIONAL_NUMERIC_PATTERNS, conditional_res):
            if rex.search(line):
                # Minimal heuristic: file must mention "DevAge/mergeproof_evals"
                # If not, treat this as a violation.
                if "DevAge/mergeproof_evals".lower() not in text.lower():
                    violations.append(
                        Violation(
                            filepath=path,
                            lineno=lineno,
                            kind="CONDITIONAL",
                            pattern=pat,
                            line=line,
                        )
                    )

    return violations


def scan_paths(paths: List[Path]) -> Tuple[List[Violation], int]:
    all_violations: List[Violation] = []
    files_checked = 0
    for p in paths:
        if p.is_dir():
            for sub in p.rglob("*"):
                if sub.is_file():
                    files_checked += 1
                    all_violations.extend(scan_file(sub))
        elif p.is_file():
            files_checked += 1
            all_violations.extend(scan_file(p))
        else:
            # ignore non-existent paths
            continue
    return all_violations, files_checked


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify MergeProof-related claims against MERGEPROOF_CLAIMS_SPEC."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="Files or directories to scan.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    ns = parse_args(argv or sys.argv[1:])
    paths = [Path(p) for p in ns.paths]

    violations, files_checked = scan_paths(paths)

    print(f"Checked {files_checked} file(s).")
    if not violations:
        print("No MergeProof claims violations found.")
        return 0

    print(f"Found {len(violations)} potential violation(s):")
    for v in violations:
        print(v.format())

    # Adversarial: any violation fails the build.
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

