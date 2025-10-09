#!/usr/bin/env python3
import os
import json
import shutil
from pathlib import Path
from datetime import datetime, timedelta

COORD_DIR = Path.home() / "DevAge/s23g/coordination"
ARCHIVE_DIR = Path.home() / "DevAge/s23g/coordination/archive/20251007"
CUTOFF_HOURS = 24

ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

PATTERNS = [
    "CC_TO_CD_*.json",
    "CD_TO_CC_RESPONSE_*.json",
    "CC_TO_CD_ACK_*.json",
    "CC_TO_CD_RESULT_*.json"
]

EXCLUDE = [
    "cc_bridge_heartbeat.json",
    "CLEANUP_REPORT_*.json",
    "CD_TO_CC_DEPLOY_TAA_*.json",
    "CD_TO_CC_BASELINE_*.json",
    "CD_TO_CC_RESTART_*.json"
]

cutoff_time = datetime.now() - timedelta(hours=CUTOFF_HOURS)
archived = 0
kept = 0
errors = 0
start_time = datetime.now()

for pattern in PATTERNS:
    for file in COORD_DIR.glob(pattern):
        should_exclude = any(file.match(excl) for excl in EXCLUDE)
        if should_exclude:
            kept += 1
            continue
        mtime = datetime.fromtimestamp(file.stat().st_mtime)
        if mtime < cutoff_time:
            try:
                shutil.move(str(file), str(ARCHIVE_DIR / file.name))
                archived += 1
            except:
                errors += 1
        else:
            kept += 1

execution_time = (datetime.now() - start_time).total_seconds()
report = {
    "timestamp": datetime.now().isoformat() + "Z",
    "archived_count": archived,
    "kept_count": kept,
    "error_count": errors,
    "archive_directory": str(ARCHIVE_DIR),
    "execution_time_seconds": execution_time,
    "status": "SUCCESS" if errors == 0 else "PARTIAL"
}
report_path = COORD_DIR / f"CLEANUP_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
with open(report_path, 'w') as f:
    json.dump(report, f, indent=2)
print(f"Archived: {archived}, Kept: {kept}, Errors: {errors}")
