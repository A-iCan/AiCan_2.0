#!/usr/bin/env python3
"""
Consolidate Scientific Notebook Logs

Scans known locations for agent activity logs and consolidates them into a
canonical JSONL scientific notebook. Operates in dry-run mode by default for safety.

Usage:
    python consolidate_notebook.py [--dry-run] [--output PATH]
    
Examples:
    # Dry run (default) - creates preview file
    python consolidate_notebook.py
    
    # Write to canonical location
    python consolidate_notebook.py --no-dry-run
    
    # Custom output location
    python consolidate_notebook.py --no-dry-run --output /path/to/notebook.jsonl
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Iterator
import gzip


# Known locations for agent activity logs (relative to repo root)
LOG_LOCATIONS = [
    "DevAge/bus/message_bus.jsonl",
    "DevAge/bus/telemetry_bus.jsonl",
    "DevAge/bus/monitoring_bus.jsonl",
    "DevAge/bus/outbox/bus_outbox.jsonl",
    "DevAge/bus/outbox/sop_v17_3_1_envelopes.jsonl",
    "DevAge/coordination/CG_ASSESS_CU.jsonl",
    "logs/asset_integrations.jsonl",
    "data/enhanced_monitor/events.jsonl",
]

# Canonical notebook location
CANONICAL_NOTEBOOK = ".ai_can/notebook/message_notebook.jsonl"

# Preview location for dry-run mode
PREVIEW_DIR = ".github/workflow-logs"


def find_repo_root() -> Path:
    """Find the repository root by looking for .git directory."""
    current = Path.cwd()
    
    # Check if we're already at repo root
    if (current / ".git").exists():
        return current
    
    # Walk up the directory tree
    for parent in current.parents:
        if (parent / ".git").exists():
            return parent
    
    # Fallback to current directory
    return current


def scan_jsonl_file(file_path: Path) -> Iterator[Dict[str, Any]]:
    """
    Scan a JSONL file and yield valid JSON objects.
    
    Args:
        file_path: Path to JSONL file
        
    Yields:
        Dict containing parsed JSON objects
    """
    try:
        # Handle gzipped files
        if file_path.suffix == ".gz":
            with gzip.open(file_path, "rt", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError as e:
                        print(f"Warning: Invalid JSON at {file_path}:{line_num}: {e}", 
                              file=sys.stderr)
        else:
            with open(file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError as e:
                        print(f"Warning: Invalid JSON at {file_path}:{line_num}: {e}", 
                              file=sys.stderr)
    except Exception as e:
        print(f"Warning: Could not read {file_path}: {e}", file=sys.stderr)


def consolidate_logs(repo_root: Path) -> List[Dict[str, Any]]:
    """
    Consolidate all agent activity logs into a single list.
    
    Args:
        repo_root: Path to repository root
        
    Returns:
        List of consolidated log entries with metadata
    """
    consolidated = []
    stats = {
        "files_scanned": 0,
        "files_found": 0,
        "entries_collected": 0,
        "errors": 0,
    }
    
    print(f"Scanning {len(LOG_LOCATIONS)} known log locations...")
    
    for location in LOG_LOCATIONS:
        file_path = repo_root / location
        
        stats["files_scanned"] += 1
        
        if not file_path.exists():
            print(f"  - {location}: Not found (skipping)")
            continue
        
        stats["files_found"] += 1
        print(f"  - {location}: Found")
        
        entry_count = 0
        for entry in scan_jsonl_file(file_path):
            # Skip non-dict entries
            if not isinstance(entry, dict):
                continue
            
            # Add source metadata to each entry
            enhanced_entry = {
                **entry,
                "_consolidation_metadata": {
                    "source_file": location,
                    "consolidated_at": datetime.now().isoformat() + "Z",
                }
            }
            consolidated.append(enhanced_entry)
            entry_count += 1
        
        stats["entries_collected"] += entry_count
        print(f"    Collected {entry_count} entries")
    
    # Sort by timestamp if available
    def get_timestamp(entry: Dict[str, Any]) -> str:
        # Try various timestamp fields
        for ts_field in ["ts", "timestamp", "created_at", "_consolidation_metadata.consolidated_at"]:
            if "." in ts_field:
                # Nested field
                parts = ts_field.split(".")
                value = entry
                for part in parts:
                    if isinstance(value, dict) and part in value:
                        value = value[part]
                    else:
                        value = None
                        break
                if value:
                    return value
            elif ts_field in entry:
                return entry[ts_field]
        return ""
    
    consolidated.sort(key=get_timestamp)
    
    print(f"\nConsolidation summary:")
    print(f"  Files scanned: {stats['files_scanned']}")
    print(f"  Files found: {stats['files_found']}")
    print(f"  Total entries: {stats['entries_collected']}")
    
    return consolidated


def write_notebook(entries: List[Dict[str, Any]], output_path: Path, dry_run: bool = True, repo_root: Path = None):
    """
    Write consolidated entries to notebook file.
    
    Args:
        entries: List of consolidated log entries
        output_path: Path to output file
        dry_run: If True, write to preview location instead
        repo_root: Repository root path
    """
    if dry_run:
        # Create preview file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if repo_root:
            preview_path = repo_root / PREVIEW_DIR / f"consolidation_preview_{timestamp}.jsonl"
        else:
            preview_path = Path(PREVIEW_DIR) / f"consolidation_preview_{timestamp}.jsonl"
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        actual_output = preview_path
        print(f"\nDRY-RUN MODE: Writing preview to {actual_output}")
    else:
        # Write to canonical location
        output_path.parent.mkdir(parents=True, exist_ok=True)
        actual_output = output_path
        print(f"\nWriting consolidated notebook to {actual_output}")
    
    with open(actual_output, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    print(f"Successfully wrote {len(entries)} entries")
    print(f"Output file: {actual_output}")
    
    # Show sample entries
    if entries:
        print(f"\nFirst entry preview:")
        print(f"  {json.dumps(entries[0], indent=2)[:200]}...")
        if len(entries) > 1:
            print(f"\nLast entry preview:")
            print(f"  {json.dumps(entries[-1], indent=2)[:200]}...")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Consolidate agent activity logs into scientific notebook"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Dry-run mode (default): write preview instead of canonical notebook"
    )
    parser.add_argument(
        "--no-dry-run",
        action="store_false",
        dest="dry_run",
        help="Write to canonical notebook location"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help=f"Custom output path (default: {CANONICAL_NOTEBOOK})"
    )
    
    args = parser.parse_args()
    
    # Find repo root
    repo_root = find_repo_root()
    print(f"Repository root: {repo_root}")
    
    # Consolidate logs
    entries = consolidate_logs(repo_root)
    
    if not entries:
        print("\nNo entries found. Nothing to consolidate.")
        return 0
    
    # Determine output path
    output_path = args.output if args.output else repo_root / CANONICAL_NOTEBOOK
    
    # Write notebook
    write_notebook(entries, output_path, dry_run=args.dry_run, repo_root=repo_root)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
