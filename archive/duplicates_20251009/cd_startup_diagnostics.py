#!/usr/bin/env python3
import json, os, time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / "DevAge" / "s23g"
COORD = ROOT / "coordination"

def check_blockers():
    issues = []
    
    # 1. Check CC freshness
    cc_files = list(COORD.glob("CC_TO_CD*.json"))
    if cc_files:
        latest = max(cc_files, key=lambda f: f.stat().st_mtime)
        age_min = (time.time() - latest.stat().st_mtime) / 60
        if age_min > 10:
            issues.append({"type": "CC_STALE", "age_minutes": round(age_min, 1)})
    
    # 2. Check monitor loops
    for log in (ROOT / "logs").glob("*.log"):
        try:
            lines = log.read_text().split("\n")
            if len([l for l in lines[-100:] if "events processed" in l]) > 50:
                issues.append({"type": "MONITOR_LOOP", "file": log.name})
        except: pass
    
    # 3. Check JSON corruption
    corrupt = []
    for f in COORD.glob("*.json"):
        try: json.loads(f.read_text())
        except: corrupt.append(f.name)
    if corrupt: issues.append({"type": "JSON_CORRUPT", "count": len(corrupt)})
    
    # 4. Check control files
    ctrl = COORD / "CC_MONITOR_CONTROL.json"
    if ctrl.exists():
        try:
            data = json.loads(ctrl.read_text())
            if not data.get("monitor_enabled", True):
                issues.append({"type": "MONITOR_DISABLED"})
        except: pass
    
    return issues

if __name__ == "__main__":
    issues = check_blockers()
    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "issues_found": len(issues),
        "issues": issues,
        "status": "BLOCKED" if issues else "HEALTHY"
    }
    
    out = COORD / f"CD_STARTUP_DIAGNOSTICS_{int(time.time())}.json"
    out.write_text(json.dumps(result, indent=2))
    
    if issues:
        print(f"🔴 {len(issues)} blockers detected")
        for i in issues: print(f"  - {i}")
    else:
        print("✅ No blockers")
