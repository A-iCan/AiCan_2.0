#!/usr/bin/env python3
"""
Automated Cleanup Tool
Compresses and archives old coordination files to free disk space
"""

import os
import sys
import gzip
import shutil
import argparse
from pathlib import Path
from datetime import datetime, timezone, timedelta

def cleanup_coordination_directory(target_dir: str, compress: bool = False, age_hours: int = 24):
    """
    Clean up old coordination files

    Args:
        target_dir: Directory to clean (e.g., ~/DevAge/s23g/coordination)
        compress: If True, compress files before archiving
        age_hours: Files older than this many hours will be archived
    """
    target_path = Path(target_dir).expanduser()
    archive_dir = target_path / "archive"
    archive_dir.mkdir(exist_ok=True)

    # Calculate cutoff time
    cutoff_time = datetime.now() - timedelta(hours=age_hours)

    stats = {
        "files_scanned": 0,
        "files_archived": 0,
        "files_compressed": 0,
        "bytes_freed": 0,
        "bytes_compressed": 0
    }

    print(f"🧹 Cleaning {target_path}")
    print(f"📅 Archiving files older than {age_hours} hours ({cutoff_time.isoformat()})")
    print(f"📦 Compress: {compress}")
    print()

    # Process all JSON files (excluding already archived)
    for json_file in target_path.glob("*.json"):
        stats["files_scanned"] += 1

        # Skip if already in archive or processed
        if "archive" in str(json_file) or "processed" in str(json_file):
            continue

        # Check file age
        file_mtime = datetime.fromtimestamp(json_file.stat().st_mtime)
        if file_mtime > cutoff_time:
            continue  # File is too new, skip

        # Archive old file
        file_size = json_file.stat().st_size

        if compress:
            # Compress and archive
            archive_path = archive_dir / f"{json_file.name}.gz"
            with open(json_file, 'rb') as f_in:
                with gzip.open(archive_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)

            compressed_size = archive_path.stat().st_size
            stats["files_compressed"] += 1
            stats["bytes_compressed"] += (file_size - compressed_size)

            # Remove original
            json_file.unlink()
            stats["bytes_freed"] += file_size

            print(f"✅ Compressed: {json_file.name} ({file_size} → {compressed_size} bytes, {100 * compressed_size / file_size:.1f}%)")
        else:
            # Just move to archive
            archive_path = archive_dir / json_file.name
            shutil.move(str(json_file), str(archive_path))
            stats["bytes_freed"] += file_size

            print(f"✅ Archived: {json_file.name} ({file_size} bytes)")

        stats["files_archived"] += 1

    print()
    print("📊 Cleanup Summary:")
    print(f"  Files scanned: {stats['files_scanned']}")
    print(f"  Files archived: {stats['files_archived']}")
    if compress:
        print(f"  Files compressed: {stats['files_compressed']}")
        print(f"  Space saved by compression: {stats['bytes_compressed'] / 1024 / 1024:.2f} MB")
    print(f"  Total disk space freed: {stats['bytes_freed'] / 1024 / 1024:.2f} MB")

    return stats

def main():
    parser = argparse.ArgumentParser(description="Automated cleanup for coordination files")
    parser.add_argument("--target", required=True, help="Target directory to clean")
    parser.add_argument("--compress", action="store_true", help="Compress files before archiving")
    parser.add_argument("--age-hours", type=int, default=24, help="Archive files older than N hours (default: 24)")

    args = parser.parse_args()

    stats = cleanup_coordination_directory(
        target_dir=args.target,
        compress=args.compress,
        age_hours=args.age_hours
    )

    print()
    print("✅ Cleanup complete!")

if __name__ == "__main__":
    main()
