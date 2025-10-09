#!/usr/bin/env python3
"""
Archive Old Coordination Files - Disk Cleanup
FAIL FAST Track 3: Reduce disk usage from 96% WARNING threshold

Strategy:
- Archive files older than 7 days to compressed archive
- Keep recent files for active coordination
- Maintain audit trail for compliance
"""

import json
import tarfile
import shutil
from pathlib import Path
from datetime import datetime, timezone, timedelta

def archive_old_coordination_files():
    """Archive coordination files older than 7 days"""

    coord_dir = Path.home() / "DevAge/s23g/coordination"
    archive_dir = Path.home() / "DevAge/s23g/archives"
    archive_dir.mkdir(parents=True, exist_ok=True)

    # Cutoff: 7 days ago
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)

    # Find old files
    old_files = []
    for f in coord_dir.glob("*.json"):
        if f.stat().st_mtime < cutoff.timestamp():
            old_files.append(f)

    if not old_files:
        print("No files to archive (all files < 7 days old)")
        return {
            "status": "SKIP",
            "reason": "No files older than 7 days",
            "disk_freed": 0
        }

    # Create archive
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    archive_path = archive_dir / f"coordination_archive_{timestamp}.tar.gz"

    total_size = 0
    with tarfile.open(archive_path, "w:gz") as tar:
        for f in old_files:
            tar.add(f, arcname=f.name)
            total_size += f.stat().st_size
            f.unlink()  # Delete after archiving

    # Create manifest
    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "archive_file": archive_path.name,
        "files_archived": len(old_files),
        "disk_freed_bytes": total_size,
        "disk_freed_mb": round(total_size / 1024 / 1024, 2),
        "cutoff_date": cutoff.isoformat(),
        "files": [f.name for f in old_files]
    }

    manifest_path = archive_dir / f"manifest_{timestamp}.json"
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)

    # Check disk usage after cleanup
    usage = shutil.disk_usage("/System/Volumes/Data")
    usage_pct = int(100 * usage.used / usage.total)

    print(f"✅ Archived {len(old_files)} files")
    print(f"💾 Disk freed: {manifest['disk_freed_mb']} MB")
    print(f"📊 Disk usage: {usage_pct}%")

    return {
        "status": "SUCCESS",
        "files_archived": len(old_files),
        "disk_freed_mb": manifest['disk_freed_mb'],
        "disk_usage_after": usage_pct,
        "archive_path": str(archive_path),
        "manifest_path": str(manifest_path)
    }

if __name__ == "__main__":
    result = archive_old_coordination_files()
    print(json.dumps(result, indent=2))
