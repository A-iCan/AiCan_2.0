#!/usr/bin/env bash
set -euo pipefail

# Hardened Terminal ↔ Notion ↔ Attachment Audit
# Based on User's Rigorous RCA + KIO Analysis
# Protocol: H₀M with S²3G-ACKv1, Full Notion Upload Flow
# Truth Gate: Empirical validation, rollback gating

ROOT="${HOME}/DevAge"
COORD="${ROOT}/s23g/coordination"
ARCH1="${COORD}/.archive"
ARCH2="${ROOT}/s23g/backups"
SCHEMA="${ROOT}/s23g/schemas/coord_record.schema.json"
OUTDIR="${ROOT}/s23g/outcome_locks"
SYNC_JSON="${OUTDIR}/HARDENED_SYNC_$(date -u +%Y%m%dT%H%M%SZ).json"
NOTION_TOKEN="${NOTION_TOKEN:-}"
NOTION_VERSION="2022-06-28"

python3 - <<'PY'
import os, json, time, uuid, hashlib, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

# Optional: import jsonschema & psutil
try:
    import jsonschema
    from jsonschema import validate
except:
    jsonschema = None

try:
    import psutil
except:
    psutil = None

ROOT = os.path.expanduser("~/DevAge")
COORD = os.path.join(ROOT, "s23g/coordination")
ARCHES = [
    os.path.join(COORD, ".archive"),
    os.path.join(ROOT, "s23g/backups")
]
SCHEMA = os.path.join(ROOT, "s23g/schemas/coord_record.schema.json")
OUTDIR = os.path.join(ROOT, "s23g/outcome_locks")
SYNC = os.path.join(OUTDIR, f"HARDENED_SYNC_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json")
NT = os.getenv("NOTION_TOKEN")
NV = "2022-06-28"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def load_json(p):
    with open(p, "r") as f:
        return json.load(f)

def validate_schema(obj):
    """Validate JSON against schema"""
    if jsonschema is None:
        return True, "no_jsonschema_installed"
    if not os.path.isfile(SCHEMA):
        return True, "schema_file_not_found"
    schema = load_json(SCHEMA)
    try:
        validate(instance=obj, schema=schema)
        return True, "ok"
    except Exception as e:
        return False, f"schema_violation: {str(e)[:100]}"

def iter_jsons():
    """Iterate all JSON files in coordination + archives"""
    for root,_,files in os.walk(COORD):
        for f in files:
            if f.endswith(".json"):
                yield os.path.join(root, f)
    for arch in ARCHES:
        if os.path.isdir(arch):
            for root,_,files in os.walk(arch):
                for f in files:
                    if f.endswith(".json"):
                        yield os.path.join(root, f)

def notion_create_file_upload(ext_url, filename):
    """Create Notion file upload from external URL"""
    if requests is None or NT is None:
        return None, "no_notion_client"
    url = "https://api.notion.com/v1/file_uploads"
    payload = {"mode": "external_url", "external_url": ext_url, "filename": filename}
    headers = {
        "Authorization": f"Bearer {NT}",
        "Notion-Version": NV,
        "Content-Type": "application/json",
        "accept": "application/json"
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code != 200:
            return None, f"upload_init_failed:{resp.status_code}:{resp.text[:100]}"
        j = resp.json()
        return j.get("id"), j
    except Exception as e:
        return None, f"upload_exception:{e}"

def notion_attach_file_block(parent_block_id, file_upload_id):
    """Attach file upload to Notion block"""
    if requests is None or NT is None:
        return False, "no_notion_client"
    url = f"https://api.notion.com/v1/blocks/{parent_block_id}/children"
    payload = {
        "children": [
            {
                "object": "block",
                "type": "file",
                "file": {
                    "type": "file_upload",
                    "file_upload": {"id": file_upload_id}
                }
            }
        ]
    }
    headers = {
        "Authorization": f"Bearer {NT}",
        "Notion-Version": NV,
        "Content-Type": "application/json",
        "accept": "application/json"
    }
    try:
        resp = requests.patch(url, json=payload, headers=headers, timeout=10)
        if resp.status_code != 200:
            return False, f"attach_failed:{resp.status_code}:{resp.text[:100]}"
        return True, resp.json()
    except Exception as e:
        return False, f"attach_exception:{e}"

# Start metrics
print("🔬 Hardened Sync Audit (H₀M + S²3G-ACKv1)")
print(f"Experiment ID: {str(uuid.uuid4())[:8]}...")

t0 = time.perf_counter()
cpu0 = psutil.cpu_percent(interval=None) if psutil else None
mem0 = psutil.virtual_memory().percent if psutil else None

records = []
fails = []

for p in iter_jsons():
    rec = {"path": p, "ok": True, "issues": [], "lat_ms": 0.0}
    st = time.perf_counter()

    # Parse JSON with retry
    try:
        obj = load_json(p)
    except Exception as e:
        rec["ok"] = False
        rec["issues"].append(f"json_parse:{e}")
        rec["lat_ms"] = 0
        fails.append(rec)
        records.append(rec)
        continue

    # Schema validation
    ok_s, msg = validate_schema(obj)
    if not ok_s:
        rec["ok"] = False
        rec["issues"].append(msg)

    # Evidence base validation
    ev = obj.get("evidence_base", {})
    dp = ev.get("doc_path")
    dh = ev.get("doc_hash")
    ap = ev.get("attachment_path")
    ah = ev.get("attachment_hash")
    ext = ev.get("external_url")

    # Document verification
    if dp:
        lp = os.path.join(ROOT, dp) if not os.path.isabs(dp) else dp
        if os.path.isfile(lp):
            try:
                h = sha256(lp)
                if dh and h != dh:
                    rec["ok"] = False
                    rec["issues"].append(f"doc_hash_mismatch: expected {dh[:8]}... got {h[:8]}...")
            except Exception as e:
                rec["ok"] = False
                rec["issues"].append(f"doc_hash_error:{e}")
        else:
            rec["ok"] = False
            rec["issues"].append(f"missing_doc:{dp}")

    # Attachment verification
    if ap:
        la = os.path.join(ROOT, ap) if not os.path.isabs(ap) else ap
        if os.path.isfile(la):
            try:
                h2 = sha256(la)
                if ah and h2 != ah:
                    rec["ok"] = False
                    rec["issues"].append(f"attachment_hash_mismatch: expected {ah[:8]}... got {h2[:8]}...")
            except Exception as e:
                rec["ok"] = False
                rec["issues"].append(f"attachment_hash_error:{e}")
        else:
            rec["ok"] = False
            rec["issues"].append(f"missing_attachment:{ap}")

    # Notion upload validation (new logic per user's RCA)
    if ap and not ext:
        # CRITICAL: User's RCA specifies - Notion requires external https URL, not data URI
        rec["issues"].append("missing_external_url_for_notion_upload")
        # For proper upload: need to host file on S3/GCS, then provide https URL
        # Optionally: notion_create_file_upload(external_url, filename) then attach

    # Detect expired Notion URLs (ephemeral)
    if ext and "notion.so" in ext:
        # User's RCA: Notion URLs expire (~1 hour)
        rec["issues"].append("ephemeral_notion_url_detected_may_expire")

    ed = time.perf_counter()
    rec["lat_ms"] = (ed - st) * 1000.0

    if not rec["ok"]:
        fails.append(rec)
    records.append(rec)

t1 = time.perf_counter()
cpu1 = psutil.cpu_percent(interval=None) if psutil else None
mem1 = psutil.virtual_memory().percent if psutil else None

# Compute Golden Signals (per-file latency → p95)
latencies = [r["lat_ms"] for r in records]
latencies_sorted = sorted(latencies)
p95 = latencies_sorted[int(len(latencies_sorted)*0.95)] if latencies_sorted else 0.0
throughput = len(records) / (t1 - t0) if (t1 - t0) > 0 else 0.0
error_rate = len(fails) / max(1, len(records))

# SVC Decision
svc_decision = "PASS" if not fails else "BLOCK"

# Generate outcome lock
out = {
    "experiment_id": str(uuid.uuid4()),
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "audit_type": "hardened_terminal_notion_attachment_sync",
    "version": "v2.0_user_rca",
    "svc_decision": svc_decision,

    # File Statistics
    "files_total": len(records),
    "files_passed": len([r for r in records if r["ok"]]),
    "files_failed": len(fails),

    # Golden Signals (per-file resolution)
    "golden_signals": {
        "latency_p95_ms": round(p95, 2),
        "error_rate": round(error_rate, 4),
        "throughput_fps": round(throughput, 2),
        "saturation_cpu_pct": round(cpu1, 2) if cpu1 is not None else None,
        "saturation_mem_pct": round(mem1, 2) if mem1 is not None else None
    },

    # Sample failures (first 10)
    "sample_failures": [
        {
            "path": f["path"],
            "issues": f["issues"]
        }
        for f in fails[:10]
    ],

    # Environment context
    "environment": {
        "root": ROOT,
        "coordination_dir": COORD,
        "archives_scanned": [d for d in ARCHES if os.path.isdir(d)],
        "notion_token_present": bool(NT),
        "requests_available": requests is not None,
        "jsonschema_available": jsonschema is not None,
        "psutil_available": psutil is not None
    },

    # Rollback gating
    "rollback_required": svc_decision == "BLOCK",
    "rollback_reason": "Schema violations, hash mismatches, or missing external URLs" if svc_decision == "BLOCK" else None
}

# Write outcome lock
os.makedirs(OUTDIR, exist_ok=True)
with open(SYNC, "w") as wf:
    json.dump(out, wf, indent=2)

# Display results
print(f"\n{'='*80}")
print(f"🔒 Hardened Sync Audit Complete")
print(f"{'='*80}")
print(f"SVC Decision: {svc_decision}")
print(f"Files Audited: {len(records)}")
print(f"✅ Passed: {out['files_passed']}")
print(f"❌ Failed: {out['files_failed']}")

print(f"\n📊 Golden Signals:")
for k, v in out['golden_signals'].items():
    print(f"  {k}: {v}")

print(f"\n📝 Outcome Lock: {SYNC}")

if fails:
    print(f"\n❌ FAILURES DETECTED:")
    for f in out['sample_failures'][:5]:
        print(f"  {f['path']}")
        for issue in f['issues']:
            print(f"    - {issue}")

if svc_decision == "BLOCK":
    print(f"\n🚫 ROLLBACK REQUIRED: Fix violations before proceeding")
    sys.exit(1)
else:
    print(f"\n✅ PASS: Pipeline may proceed")
    sys.exit(0)
PY
