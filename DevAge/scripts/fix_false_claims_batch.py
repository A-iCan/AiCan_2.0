#!/usr/bin/env python3
"""
Batch Fix False Claims - Replaces "Production Ready" with "Pilot Service Ready"

Usage:
    python3 scripts/fix_false_claims_batch.py --dry-run  # Preview changes
    python3 scripts/fix_false_claims_batch.py --fix     # Apply fixes
"""

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

# Replacement patterns: (pattern, replacement, description)
REPLACEMENTS = [
    (r"\bproduction\s+ready\b", "pilot service ready", "Production Ready"),
    (r"\bproduction-ready\b", "pilot-service-ready", "Production-Ready"),
    (r"\bready\s+for\s+sale\b", "pilot service available", "Ready for Sale"),
    (r"\bready\s+to\s+sell\b", "pilot service available", "Ready to Sell"),
    (r"\bready\s+for\s+production\b", "pilot service ready", "Ready for Production"),
]

# Files to exclude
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
    r"worktrees",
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
    r"adversarial",
    r"audit",
    r"assessment",
]


def should_exclude(path: Path) -> bool:
    """Check if path should be excluded from scanning."""
    path_str = str(path)
    return any(re.search(pattern, path_str, re.IGNORECASE) for pattern in EXCLUDE_PATTERNS)


def is_allowed_context(line: str) -> bool:
    """Check if line contains allowed context (e.g., 'don't sell', 'not ready')."""
    line_lower = line.lower()
    return any(re.search(pattern, line_lower) for pattern in ALLOWED_CONTEXTS)


def fix_file(path: Path, dry_run: bool = True) -> List[Tuple[int, str, str]]:
    """Fix false claims in a file. Returns list of (line_num, old_text, new_text)."""
    changes = []
    
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        
        new_lines = []
        for line_num, line in enumerate(lines, 1):
            original_line = line
            new_line = line
            
            # Skip if in allowed context
            if is_allowed_context(line):
                new_lines.append(line)
                continue
            
            # Apply replacements
            for pattern, replacement, _ in REPLACEMENTS:
                if re.search(pattern, new_line, re.IGNORECASE):
                    # Preserve case (title case, uppercase, lowercase)
                    if new_line.isupper():
                        new_line = re.sub(pattern, replacement.upper(), new_line, flags=re.IGNORECASE)
                    elif new_line.istitle() or (new_line[0].isupper() and ' ' in new_line):
                        new_line = re.sub(pattern, replacement.title(), new_line, flags=re.IGNORECASE)
                    else:
                        new_line = re.sub(pattern, replacement, new_line, flags=re.IGNORECASE)
                    
                    if new_line != original_line:
                        changes.append((line_num, original_line.strip(), new_line.strip()))
            
            new_lines.append(new_line)
        
        # Write changes if not dry run
        if not dry_run and changes:
            # Atomic write per SOP §5
            tmp_path = path.with_suffix(path.suffix + f".tmp.{Path(__file__).stem}")
            try:
                with tmp_path.open("w", encoding="utf-8") as f:
                    f.writelines(new_lines)
                tmp_path.replace(path)
            except Exception as e:
                if tmp_path.exists():
                    tmp_path.unlink()
                raise e
    
    except Exception as e:
        sys.stderr.write(f"Error processing {path}: {e}\n")
    
    return changes


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Batch fix false claims in repository"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without applying"
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Apply fixes (requires --fix flag)"
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root directory (default: current directory)"
    )
    parser.add_argument(
        "--extensions",
        nargs="+",
        default=[".md", ".yaml", ".yml", ".txt"],
        help="File extensions to process (default: .md .yaml .yml .txt)"
    )
    args = parser.parse_args()
    
    if args.fix and args.dry_run:
        sys.stderr.write("Error: Cannot use --fix and --dry-run together\n")
        return 1
    
    if args.fix:
        print("⚠️  APPLYING FIXES (not dry-run)\n")
    else:
        print("🔍 DRY-RUN MODE (preview only)\n")
    
    root = args.root.resolve()
    if not root.exists():
        sys.stderr.write(f"Error: Root directory does not exist: {root}\n")
        return 1
    
    total_files = 0
    total_changes = 0
    
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        
        if should_exclude(path):
            continue
        
        if path.suffix.lower() not in args.extensions:
            continue
        
        changes = fix_file(path, dry_run=not args.fix)
        if changes:
            total_files += 1
            total_changes += len(changes)
            print(f"📄 {path.relative_to(root)}")
            for line_num, old_text, new_text in changes:
                print(f"  Line {line_num}:")
                print(f"    - {old_text[:80]}{'...' if len(old_text) > 80 else ''}")
                print(f"    + {new_text[:80]}{'...' if len(new_text) > 80 else ''}")
            print()
    
    print("=" * 80)
    if args.fix:
        print(f"✅ Fixed {total_changes} claims in {total_files} file(s)")
    else:
        print(f"📊 Would fix {total_changes} claims in {total_files} file(s)")
        print("   Run with --fix to apply changes")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

