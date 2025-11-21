#!/usr/bin/env python3
"""
Audit script to find and document unsafe MergeProof claims.

P0-4: Claims Cleanup - Remove unsafe claims (production-ready, WCAG/axe, AI-grade, simulated revenue)
"""

import re
from pathlib import Path
from typing import List, Tuple, Dict
import json

UNSAFE_PATTERNS = {
    "production-ready": r"production-ready|production ready|ready for production",
    "ready-for-sale": r"ready for sale|ready to sell|market-ready",
    "wcag-automation": r"WCAG.*automation|automated WCAG|full WCAG|complete WCAG",
    "axe-automation": r"axe.*automation|automated axe|full axe|complete axe",
    "lighthouse-automation": r"Lighthouse.*automation|automated Lighthouse|full Lighthouse",
    "ai-grade": r"AI-grade|AI grade|artificial intelligence.*grade",
    "simulated-revenue": r"simulated revenue|\$.*in.*days.*simulated|\$.*revenue.*simulated",
}

EXCLUDE_PATHS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "venv",
    "env",
    ".venv",
    "archive",
    "worktrees",
}

EXCLUDE_FILES = {
    "audit_unsafe_claims.py",  # This script itself
    "ADVERSARIAL_ASSESSMENT_MERGEPROOF_READINESS.md",  # Adversarial assessments are OK
}


def should_scan(path: Path) -> bool:
    """Check if path should be scanned."""
    path_str = str(path)
    for exclude in EXCLUDE_PATHS:
        if exclude in path_str:
            return False
    if path.name in EXCLUDE_FILES:
        return False
    return True


def scan_file(file_path: Path) -> List[Tuple[str, int, str]]:
    """Scan a file for unsafe claims."""
    findings = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        lines = content.splitlines()
        
        for pattern_name, pattern in UNSAFE_PATTERNS.items():
            regex = re.compile(pattern, re.IGNORECASE)
            for line_num, line in enumerate(lines, 1):
                if regex.search(line):
                    findings.append((pattern_name, line_num, line.strip()))
    except Exception as e:
        pass  # Skip files we can't read
    
    return findings


def audit_repo(root: Path = Path(".")) -> Dict[str, List[Dict]]:
    """Audit the repository for unsafe claims."""
    results = {}
    
    # Scan markdown, YAML, and text files
    extensions = {".md", ".yaml", ".yml", ".txt", ".rst", ".adoc"}
    
    for ext in extensions:
        for file_path in root.rglob(f"*{ext}"):
            if not should_scan(file_path):
                continue
            
            findings = scan_file(file_path)
            if findings:
                rel_path = str(file_path.relative_to(root))
                results[rel_path] = [
                    {"pattern": p, "line": l, "content": c}
                    for p, l, c in findings
                ]
    
    return results


def main():
    """Main entry point."""
    root = Path(".")
    print("=" * 80)
    print("🔍 P0-4: UNSAFE CLAIMS AUDIT")
    print("=" * 80)
    print()
    
    results = audit_repo(root)
    
    # Summary
    total_files = len(results)
    total_findings = sum(len(v) for v in results.values())
    
    print(f"📊 SUMMARY")
    print(f"  Files with unsafe claims: {total_files}")
    print(f"  Total findings: {total_findings}")
    print()
    
    # Group by pattern
    pattern_counts = {}
    for file_findings in results.values():
        for finding in file_findings:
            pattern = finding["pattern"]
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
    
    print("📋 FINDINGS BY PATTERN")
    for pattern, count in sorted(pattern_counts.items(), key=lambda x: -x[1]):
        print(f"  {pattern}: {count}")
    print()
    
    # Top 20 files
    print("🔴 TOP 20 FILES WITH UNSAFE CLAIMS")
    sorted_files = sorted(results.items(), key=lambda x: -len(x[1]))
    for i, (file_path, findings) in enumerate(sorted_files[:20], 1):
        print(f"  {i}. {file_path} ({len(findings)} findings)")
        for finding in findings[:3]:  # Show first 3 per file
            print(f"     Line {finding['line']}: {finding['pattern']}")
        if len(findings) > 3:
            print(f"     ... and {len(findings) - 3} more")
    print()
    
    # Write JSON report
    report_path = Path("DevAge/monetization/_generated/unsafe_claims_audit.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as f:
        json.dump({
            "summary": {
                "total_files": total_files,
                "total_findings": total_findings,
                "pattern_counts": pattern_counts,
            },
            "findings": results,
        }, f, indent=2)
    
    print(f"✅ Full report written to: {report_path}")
    print()
    print("⚠️  NEXT STEPS:")
    print("  1. Review top files manually")
    print("  2. Create PRs to remove/soften unsafe claims")
    print("  3. Replace with honest language: 'internal R&D', 'alpha-stage', 'methodology'")
    print()


if __name__ == "__main__":
    main()

