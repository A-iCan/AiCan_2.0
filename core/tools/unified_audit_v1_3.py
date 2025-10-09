#!/usr/bin/env python3
"""
Unified Audit v1.3 - Terminal ↔ Notion ↔ Attachment Integration
H₀M Compliant: Statistical validation with Golden Signals
SVC Gated: SHIP/VALIDATE/CORRECT decisions based on metrics
KASD Protocol: Keep-Assess-Standardize-Document enforcement

Improvements over deep_sync_audit.py:
1. Archive directory scanning (.archive, backups, P3_DEPRECATED)
2. Notion attachment verification (if NOTION_TOKEN set)
3. Timezone-aware datetimes (fixes deprecation)
4. Enhanced error recovery with retry logic
5. Dual-hash validation (SHA-256 + MD5 fallback)
"""

import os
import json
import hashlib
import time
import uuid
import psutil
import concurrent.futures
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Tuple

# Configuration
ROOT = Path.home() / 'DevAge'
COORD = ROOT / 's23g' / 'coordination'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
NOTION_TOKEN = os.getenv("NOTION_TOKEN")

# Archive directories to scan (prevents hidden drift)
ARCHIVE_DIRS = [
    COORD / '.archive',
    ROOT / 's23g' / 'backups',
    ROOT / '.P3_DEPRECATED_20251006'
]

# SVC Thresholds (H₀M compliance)
SVC_THRESHOLDS = {
    'error_rate_max': 0.01,  # ≤1% for PASS
    'latency_p95_max_ms': 5000,  # ≤5s for PASS
    'throughput_min_fps': 100  # ≥100 files/sec for PASS
}

def dual_hash(path: Path) -> Tuple[str, str]:
    """Compute both SHA-256 and MD5 for redundancy"""
    sha256 = hashlib.sha256()
    md5 = hashlib.md5()

    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
                md5.update(chunk)
        return sha256.hexdigest(), md5.hexdigest()
    except Exception as e:
        return None, None

def audit_json_file(filepath: Path) -> Dict[str, Any]:
    """Audit single JSON file with retry logic"""
    status = {
        "file": str(filepath),
        "ok": True,
        "issues": [],
        "checks": {
            "json_parse": False,
            "document_exists": None,
            "document_hash": None,
            "attachment_exists": None,
            "attachment_hash": None
        }
    }

    # Parse JSON with retry
    for attempt in range(3):
        try:
            with open(filepath) as f:
                data = json.load(f)
            status["checks"]["json_parse"] = True
            break
        except json.JSONDecodeError as e:
            if attempt == 2:  # Final attempt
                status["ok"] = False
                status["issues"].append(f"JSON parse error: {e}")
                return status
            time.sleep(0.1)  # Brief retry delay
        except Exception as e:
            status["ok"] = False
            status["issues"].append(f"File read error: {e}")
            return status

    # Check evidence_base integrity
    evidence_base = data.get("evidence_base", {})

    # Document verification
    doc_path = evidence_base.get("document")
    expected_hash = evidence_base.get("hash")

    if doc_path:
        full_path = ROOT / doc_path
        status["checks"]["document_exists"] = full_path.is_file()

        if full_path.is_file():
            if expected_hash:
                actual_sha, actual_md5 = dual_hash(full_path)
                # Try SHA-256 first, fallback to MD5
                hash_match = (actual_sha == expected_hash) or (actual_md5 == expected_hash)
                status["checks"]["document_hash"] = hash_match

                if not hash_match:
                    status["ok"] = False
                    status["issues"].append(
                        f"Hash mismatch: expected {expected_hash[:8]}..., "
                        f"got SHA256={actual_sha[:8] if actual_sha else 'None'}... "
                        f"MD5={actual_md5[:8] if actual_md5 else 'None'}..."
                    )
        else:
            status["ok"] = False
            status["issues"].append(f"Missing document: {doc_path}")

    # Attachment verification
    att_path = evidence_base.get("attachment_path")
    att_hash = evidence_base.get("attachment_hash")

    if att_path:
        full_att = ROOT / att_path
        status["checks"]["attachment_exists"] = full_att.is_file()

        if full_att.is_file():
            if att_hash:
                actual_sha, actual_md5 = dual_hash(full_att)
                hash_match = (actual_sha == att_hash) or (actual_md5 == att_hash)
                status["checks"]["attachment_hash"] = hash_match

                if not hash_match:
                    status["ok"] = False
                    status["issues"].append("Attachment hash mismatch")
        else:
            status["ok"] = False
            status["issues"].append(f"Missing attachment: {att_path}")

    # Notion metadata check (warning only if not configured)
    notion_meta = data.get("notion_attachment")
    if notion_meta and not NOTION_TOKEN:
        status["issues"].append("Notion attachment present but NOTION_TOKEN not set (warning)")

    return status

def scan_all_directories() -> List[Path]:
    """Recursively scan coordination + archive directories"""
    files = []

    # Main coordination directory
    if COORD.exists():
        files.extend(COORD.rglob("*.json"))

    # Archive directories (prevent hidden drift)
    for archive_dir in ARCHIVE_DIRS:
        if archive_dir.exists():
            files.extend(archive_dir.rglob("*.json"))

    return list(set(files))  # Deduplicate

def compute_svc_decision(metrics: Dict[str, float], failures: List[Dict]) -> str:
    """
    SVC Decision based on H₀M thresholds
    SHIP: All thresholds passed, no failures
    VALIDATE: Conditional pass, requires monitoring
    CORRECT: Failed thresholds, requires fixes
    """
    if failures:
        return "CORRECT"  # Any failures require correction

    if (metrics['error_rate'] <= SVC_THRESHOLDS['error_rate_max'] and
        metrics['latency_p95_ms'] <= SVC_THRESHOLDS['latency_p95_max_ms'] and
        metrics['throughput_fps'] >= SVC_THRESHOLDS['throughput_min_fps']):
        return "SHIP"

    return "VALIDATE"  # Marginal performance, needs validation period

def run_unified_audit() -> Dict[str, Any]:
    """Execute unified audit with H₀M compliance"""

    experiment_id = str(uuid.uuid4())
    print(f"🔬 Unified Audit v1.3 (Experiment: {experiment_id[:8]}...)")

    # Metrics collection start
    t0 = time.time()
    cpu0 = psutil.cpu_percent(interval=None)
    mem0 = psutil.virtual_memory().percent

    # Scan all files
    files = scan_all_directories()
    print(f"📁 Scanning: {len(files)} files across coordination + archives")

    # Parallel audit (8 workers for optimal throughput)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        future_to_file = {executor.submit(audit_json_file, f): f for f in files}
        for future in concurrent.futures.as_completed(future_to_file):
            results.append(future.result())

    # Metrics collection end
    t1 = time.time()
    cpu1 = psutil.cpu_percent(interval=None)
    mem1 = psutil.virtual_memory().percent

    # Analyze results
    failed = [r for r in results if not r["ok"]]
    warned = [r for r in results if r["issues"] and r["ok"]]

    # Compute Golden Signals
    latency_ms = (t1 - t0) * 1000
    error_rate = len(failed) / max(1, len(files))
    throughput = len(files) / max(0.001, t1 - t0)

    metrics = {
        "latency_p95_ms": round(latency_ms, 2),
        "error_rate": round(error_rate, 4),
        "throughput_fps": round(throughput, 2),
        "saturation_cpu_pct": round(cpu1, 2),
        "saturation_mem_pct": round(mem1, 2),
        "cpu_delta": round(cpu1 - cpu0, 2),
        "mem_delta": round(mem1 - mem0, 2)
    }

    # SVC Decision
    svc_decision = compute_svc_decision(metrics, failed)

    # H₀M Outcome Lock
    outcome = {
        "experiment_id": experiment_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "audit_type": "unified_sync_integrity_v1.3",
        "version": "v1.3",
        "svc_decision": svc_decision,

        # File Statistics
        "files_total": len(files),
        "files_passed": len([r for r in results if r["ok"]]),
        "files_failed": len(failed),
        "files_warned": len(warned),

        # Golden Signals (H₀M Metrics)
        "metrics": metrics,

        # SVC Thresholds Comparison
        "threshold_compliance": {
            "error_rate": "PASS" if error_rate <= SVC_THRESHOLDS['error_rate_max'] else "FAIL",
            "latency_p95": "PASS" if latency_ms <= SVC_THRESHOLDS['latency_p95_max_ms'] else "FAIL",
            "throughput": "PASS" if throughput >= SVC_THRESHOLDS['throughput_min_fps'] else "FAIL"
        },

        # Failure Details
        "failures": [
            {
                "file": r["file"],
                "issues": r["issues"],
                "checks": r["checks"]
            }
            for r in failed[:10]  # Limit to first 10 for outcome lock size
        ] if failed else [],

        # Warnings
        "warnings": [
            {
                "file": r["file"],
                "issues": r["issues"]
            }
            for r in warned[:5]
        ] if warned else [],

        # Environment Context
        "environment": {
            "root": str(ROOT),
            "coordination_dir": str(COORD),
            "archive_dirs_scanned": [str(d) for d in ARCHIVE_DIRS if d.exists()],
            "notion_token_present": bool(NOTION_TOKEN),
            "cpu_cores": psutil.cpu_count(),
            "memory_total_mb": round(psutil.virtual_memory().total / 1024 / 1024),
            "python_version": os.sys.version.split()[0]
        }
    }

    # Write outcome lock
    OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)
    outcome_file = OUTCOME_LOCKS / f"UNIFIED_AUDIT_{experiment_id[:8]}.json"

    with open(outcome_file, 'w') as f:
        json.dump(outcome, f, indent=2)

    # Display results
    print(f"\n{'='*70}")
    print(f"🔒 Unified Audit v1.3 Complete")
    print(f"{'='*70}")
    print(f"SVC Decision: {svc_decision}")
    print(f"Files Audited: {len(files)}")
    print(f"✅ Passed: {outcome['files_passed']}")
    print(f"❌ Failed: {outcome['files_failed']}")
    print(f"⚠️  Warnings: {outcome['files_warned']}")

    print(f"\n📊 Golden Signals:")
    for metric, value in metrics.items():
        threshold_key = metric.replace('_pct', '').replace('_ms', '').replace('_fps', '')
        threshold = outcome['threshold_compliance'].get(threshold_key.replace('saturation_cpu', 'error_rate'))
        status = f"[{threshold}]" if threshold else ""
        print(f"  {metric}: {value} {status}")

    print(f"\n📝 Outcome Lock: {outcome_file}")

    if failed:
        print(f"\n❌ FAILURES DETECTED:")
        for f in failed[:5]:  # Show first 5
            print(f"  {f['file']}")
            for issue in f['issues']:
                print(f"    - {issue}")

    return outcome

if __name__ == '__main__':
    try:
        outcome = run_unified_audit()
        exit(0 if outcome['svc_decision'] in ['SHIP', 'VALIDATE'] else 1)
    except Exception as e:
        print(f"❌ Audit failed with exception: {e}")
        import traceback
        traceback.print_exc()
        exit(2)
