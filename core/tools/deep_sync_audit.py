#!/usr/bin/env python3
"""
Deep-Sync Audit v1.3 - Terminal ↔ Notion ↔ Attachment Integrity
Validates JSON coordination files, attachment hashes, and Notion sync status
Produces H₀M-compliant outcome locks with Golden Signals metrics
"""
import os
import json
import hashlib
import time
import concurrent.futures
import uuid
import psutil
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

ROOT = Path.home() / 'DevAge'
COORD = ROOT / 's23g' / 'coordination'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
SYNC_FILE = OUTCOME_LOCKS / f"SYNC_{uuid.uuid4()}.json"
NOTION_TOKEN = os.getenv("NOTION_TOKEN")

OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)

def file_hash(path: Path) -> str:
    """Compute SHA-256 hash of file"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def audit_file(filepath: Path) -> Dict[str, Any]:
    """Audit single JSON coordination file for integrity"""
    status = {"file": str(filepath), "ok": True, "issues": []}

    try:
        with open(filepath) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        status.update(ok=False, issues=[f"JSON parse error: {e}"])
        return status
    except Exception as e:
        status.update(ok=False, issues=[f"File read error: {e}"])
        return status

    # Check evidence_base document integrity
    evidence_base = data.get("evidence_base", {})
    doc_path = evidence_base.get("document")
    expected_hash = evidence_base.get("hash")

    if doc_path:
        full_path = ROOT / doc_path
        if full_path.is_file():
            if expected_hash:
                actual_hash = file_hash(full_path)
                if actual_hash != expected_hash:
                    status["ok"] = False
                    status["issues"].append(f"Hash mismatch: expected {expected_hash[:8]}..., got {actual_hash[:8]}...")
        else:
            status["ok"] = False
            status["issues"].append(f"Missing document: {doc_path}")

    # Check for Notion attachment metadata
    notion_meta = data.get("notion_attachment")
    if notion_meta and not NOTION_TOKEN:
        status["issues"].append("Notion attachment present but NOTION_TOKEN not set (warning)")

    return status

def run_audit() -> Dict[str, Any]:
    """Execute parallel audit across all coordination files"""
    t0 = time.time()
    cpu0 = psutil.cpu_percent(interval=None)

    # Collect all JSON files in coordination directory
    files = []
    if COORD.exists():
        files = list(COORD.rglob("*.json"))

    print(f"🔍 Deep-Sync Audit v1.3")
    print(f"📁 Scanning: {COORD}")
    print(f"📊 Files found: {len(files)}")

    # Parallel audit execution
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        for result in executor.map(audit_file, files):
            results.append(result)

    t1 = time.time()
    cpu1 = psutil.cpu_percent(interval=None)

    # Analyze results
    failed = [r for r in results if not r["ok"]]
    warned = [r for r in results if r["issues"] and r["ok"]]

    # Compute Golden Signals
    latency_ms = (t1 - t0) * 1000
    error_rate = len(failed) / max(1, len(files))
    throughput = len(files) / max(0.001, t1 - t0)

    # SVC Decision: PASS/BLOCK
    svc_decision = "BLOCK" if failed else "PASS"

    # H₀M Outcome Lock
    outcome = {
        "experiment_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "audit_type": "deep_sync_integrity",
        "version": "v1.3",
        "svc_decision": svc_decision,

        # File Statistics
        "files_total": len(files),
        "files_passed": len([r for r in results if r["ok"]]),
        "files_failed": len(failed),
        "files_warned": len(warned),

        # Golden Signals (H₀M Metrics)
        "metrics": {
            "latency_p95_ms": round(latency_ms, 2),
            "error_rate": round(error_rate, 4),
            "throughput_fps": round(throughput, 2),
            "saturation_cpu_pct": round(cpu1, 2)
        },

        # Failure Details
        "failures": [
            {
                "file": r["file"],
                "issues": r["issues"]
            }
            for r in failed
        ] if failed else [],

        # Warnings
        "warnings": [
            {
                "file": r["file"],
                "issues": r["issues"]
            }
            for r in warned
        ] if warned else [],

        # Environment
        "environment": {
            "root": str(ROOT),
            "coordination_dir": str(COORD),
            "notion_token_present": bool(NOTION_TOKEN),
            "cpu_cores": psutil.cpu_count(),
            "memory_mb": round(psutil.virtual_memory().total / 1024 / 1024)
        }
    }

    # Write outcome lock
    with open(SYNC_FILE, 'w') as f:
        json.dump(outcome, f, indent=2)

    # Display results
    print(f"\n{'='*60}")
    print(f"🔒 Deep-Sync Audit Complete")
    print(f"{'='*60}")
    print(f"SVC Decision: {svc_decision}")
    print(f"Files Audited: {len(files)}")
    print(f"✅ Passed: {outcome['files_passed']}")
    print(f"❌ Failed: {outcome['files_failed']}")
    print(f"⚠️  Warnings: {outcome['files_warned']}")
    print(f"\n📊 Golden Signals:")
    print(f"  Latency: {outcome['metrics']['latency_p95_ms']:.2f} ms")
    print(f"  Error Rate: {outcome['metrics']['error_rate']:.4f}")
    print(f"  Throughput: {outcome['metrics']['throughput_fps']:.2f} files/sec")
    print(f"  CPU: {outcome['metrics']['saturation_cpu_pct']:.2f}%")
    print(f"\n📝 Outcome Lock: {SYNC_FILE}")

    if failed:
        print(f"\n❌ FAILURES DETECTED:")
        for f in failed:
            print(f"  {f['file']}")
            for issue in f['issues']:
                print(f"    - {issue}")

    return outcome

if __name__ == '__main__':
    try:
        outcome = run_audit()
        exit(0 if outcome['svc_decision'] == 'PASS' else 1)
    except Exception as e:
        print(f"❌ Audit failed with exception: {e}")
        exit(2)
