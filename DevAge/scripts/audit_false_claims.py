#!/usr/bin/env python3
"""
Claims Hygiene Auditor - Finds False Claims in Repository

Scans repository for false "Ready for Sale" / "Production Ready" claims
that violate the Anti-Hallucination Protocol.

Usage:
    python3 scripts/audit_false_claims.py --fix  # Auto-fix (dry-run by default)
    python3 scripts/audit_false_claims.py --report-only  # Just report
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

# Patterns that indicate false claims
FALSE_CLAIM_PATTERNS = [
    (r"ready\s+for\s+sale", "Ready for Sale"),
    (r"ready\s+to\s+sell", "Ready to Sell"),
    (r"production\s+ready", "Production Ready"),
    (r"ready\s+for\s+production", "Ready for Production"),
    (r"fully\s+automated", "Fully Automated"),
    (r"guarantees?\s+(compliance|wcag|accessibility|security)", "Compliance Guarantees"),
]

# Files to exclude from scanning
EXCLUDE_PATTERNS = [
    r"node_modules",
    r"\.git",
    r"__pycache__",
    r"\.pytest_cache",
    r"\.venv",
    r"venv",
    r"\.env",
    r"dist",
    r"build",
]

# Files that are ALLOWED to have these terms (with context)
ALLOWED_CONTEXTS = [
    r"don't\s+sell",
    r"not\s+ready",
    r"experimental",
    r"pilot",
    r"beta",
    r"NOT\s+claim",
    r"does\s+NOT",
    r"out\s+of\s+scope",
]


def should_exclude(path: Path) -> bool:
    """Check if path should be excluded from scanning."""
    path_str = str(path)
    return any(re.search(pattern, path_str, re.IGNORECASE) for pattern in EXCLUDE_PATTERNS)


def is_allowed_context(line: str) -> bool:
    """Check if line contains allowed context (e.g., 'don't sell', 'not ready')."""
    line_lower = line.lower()
    return any(re.search(pattern, line_lower) for pattern in ALLOWED_CONTEXTS)


def scan_file(path: Path) -> List[Tuple[int, str, str]]:
    """Scan a file for false claims. Returns list of (line_num, pattern_name, line_text)."""
    findings = []
    
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for line_num, line in enumerate(f, 1):
                for pattern, name in FALSE_CLAIM_PATTERNS:
                    if re.search(pattern, line, re.IGNORECASE):
                        # Skip if it's in an allowed context
                        if is_allowed_context(line):
                            continue
                        findings.append((line_num, name, line.strip()))
    except Exception as e:
        sys.stderr.write(f"Error reading {path}: {e}\n")
    
    return findings


def scan_repository(root: Path, extensions: List[str] = None) -> dict:
    """Scan repository for false claims."""
    if extensions is None:
        extensions = [".md", ".yaml", ".yml", ".txt", ".rst"]
    
    findings = {}
    
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        
        if should_exclude(path):
            continue
        
        if path.suffix.lower() not in extensions:
            continue
        
        file_findings = scan_file(path)
        if file_findings:
            findings[str(path.relative_to(root))] = file_findings
    
    return findings


def print_report(findings: dict) -> None:
    """Print audit report."""
    if not findings:
        print("✅ No false claims detected!")
        return
    
    print("🚨 FALSE CLAIMS DETECTED\n")
    print("=" * 80)
    
    total_files = len(findings)
    total_issues = sum(len(v) for v in findings.values())
    
    print(f"Files with issues: {total_files}")
    print(f"Total issues: {total_issues}\n")
    
    for file_path, file_findings in sorted(findings.items()):
        print(f"\n📄 {file_path}")
        print("-" * 80)
        for line_num, pattern_name, line_text in file_findings:
            print(f"  Line {line_num}: [{pattern_name}]")
            print(f"    {line_text[:100]}{'...' if len(line_text) > 100 else ''}")
    
    print("\n" + "=" * 80)
    print(f"\n⚠️  ACTION REQUIRED: Strip false claims from {total_files} file(s)")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit repository for false claims (Ready for Sale, Production Ready, etc.)"
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Only report findings, don't attempt fixes"
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Attempt to fix findings (currently just reports - manual fix required)"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current directory)"
    )
    args = parser.parse_args()
    
    root = args.root.resolve()
    if not root.exists():
        sys.stderr.write(f"Error: Root directory does not exist: {root}\n")
        return 1
    
    print(f"🔍 Scanning repository: {root}\n")
    findings = scan_repository(root)
    
    print_report(findings)
    
    if findings:
        if args.fix:
            print("\n⚠️  Auto-fix not yet implemented. Manual fixes required.")
            print("   Recommended: Create PR to strip false claims, align with 'Pilot/Service' framing.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

