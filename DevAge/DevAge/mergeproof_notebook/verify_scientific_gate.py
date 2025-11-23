#!/usr/bin/env python3
"""
Scientific Gate Verifier for MergeProof Trials

This script "audits the auditor" by verifying consistency across:
- summary.json
- audit_environment.jsonl
- aggregate_trials.json

It checks for:
- engine_version consistency (no duplicate/conflicting values)
- engine_commit consistency across all artifacts
- client_commit consistency across all artifacts
- Presence of required fields in environment log

Usage:
    python3 DevAge/mergeproof_notebook/verify_scientific_gate.py [SUBJECT_ID]

If SUBJECT_ID is not provided, defaults to SUBJECT_CHARLIE.
"""

import json
import sys
from pathlib import Path

AUDITS_ROOT = Path("DevAge/audits")
EXPERIMENTS_DIR = Path("DevAge/mergeproof_notebook/experiments")
RUNS_LOG = EXPERIMENTS_DIR / "audit_runs.jsonl"
ENV_LOG = EXPERIMENTS_DIR / "audit_environment.jsonl"
AGG_JSON = EXPERIMENTS_DIR / "aggregate_trials.json"


def load_latest_summary_for_subject(subject_id: str) -> Path | None:
    """Load the latest summary.json for a given subject."""
    subject_dir = AUDITS_ROOT / subject_id
    if not subject_dir.is_dir():
        print(f"[FAIL] No audits found for subject {subject_id}")
        return None

    # Sort date directories lexicographically (YYYY-MM-DD)
    date_dirs = sorted([d for d in subject_dir.iterdir() if d.is_dir()])
    if not date_dirs:
        print(f"[FAIL] No dated runs found for subject {subject_id}")
        return None

    latest = date_dirs[-1]
    summary_path = latest / "summary.json"
    if not summary_path.is_file():
        print(f"[FAIL] No summary.json at {summary_path}")
        return None

    return summary_path


def load_latest_env_entry_for_subject(subject_id: str) -> dict | None:
    """Load the latest environment log entry for a given subject."""
    if not ENV_LOG.is_file():
        print("[WARN] No environment log found")
        return None

    latest_for_subject = None
    with ENV_LOG.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("subject_id") == subject_id:
                latest_for_subject = entry

    if latest_for_subject is None:
        print(f"[WARN] No environment entries for subject {subject_id}")
    return latest_for_subject


def load_agg_row_for_subject(subject_id: str) -> dict | None:
    """Load the aggregate row for a given subject."""
    if not AGG_JSON.is_file():
        print("[WARN] No aggregate_trials.json found")
        return None

    rows = json.loads(AGG_JSON.read_text())
    for row in rows:
        if row.get("subject_id") == subject_id:
            return row

    print(f"[WARN] No aggregate row for subject {subject_id}")
    return None


def check_subject(subject_id: str) -> int:
    """
    Verify scientific gate consistency for a subject.
    Returns 0 on PASS, non-zero on FAIL.
    """
    status = 0
    print(f"\n{'='*60}")
    print(f"Scientific Gate Verification: {subject_id}")
    print(f"{'='*60}\n")

    # Load summary
    summary_path = load_latest_summary_for_subject(subject_id)
    if summary_path is None:
        return 1

    summary = json.loads(summary_path.read_text())
    print(f"[INFO] Summary loaded from: {summary_path}")

    # Check 1: engine_version consistency within summary.json
    print("\n[CHECK 1] engine_version consistency in summary.json")
    top_engine_version = summary.get("engine_version")
    meta = summary.get("engine_metadata") or {}
    meta_engine_version = meta.get("engine_version")

    if top_engine_version and meta_engine_version:
        if top_engine_version != meta_engine_version:
            print(f"  ❌ FAIL: engine_version mismatch")
            print(f"     Top-level: {top_engine_version}")
            print(f"     Metadata:  {meta_engine_version}")
            print(f"     Violates Single Source of Truth (SSOT)")
            status = 1
        else:
            print(f"  ✅ PASS: engine_version consistent ({top_engine_version})")
    elif top_engine_version:
        print(f"  ✅ PASS: engine_version present at top-level ({top_engine_version})")
        if meta_engine_version:
            print(f"  ⚠️  WARN: metadata.engine_version also present but matches")
    elif meta_engine_version:
        print(f"  ⚠️  WARN: engine_version only in metadata ({meta_engine_version})")
        print(f"     Consider moving to top-level for consistency")
    else:
        print(f"  ❌ FAIL: No engine_version found in summary")
        status = 1

    # Check 2: Environment log consistency
    print("\n[CHECK 2] Environment log consistency")
    env_entry = load_latest_env_entry_for_subject(subject_id)
    if env_entry:
        env_engine_commit = env_entry.get("engine_commit")
        env_engine_version = env_entry.get("engine_version")
        env_timestamp = env_entry.get("timestamp", "UNKNOWN")

        print(f"  [INFO] Latest env entry timestamp: {env_timestamp}")

        # Check engine_commit
        if not env_engine_commit:
            print(f"  ❌ FAIL: No engine_commit in environment log")
            status = 1
        elif summary.get("engine_commit"):
            if summary["engine_commit"] != env_engine_commit:
                print(f"  ❌ FAIL: engine_commit mismatch")
                print(f"     Summary: {summary['engine_commit']}")
                print(f"     Env log:  {env_engine_commit}")
                status = 1
            else:
                print(f"  ✅ PASS: engine_commit consistent ({env_engine_commit[:12]}...)")

        # Check engine_version in env log
        if not env_engine_version:
            print(f"  ❌ FAIL: No engine_version in environment log")
            print(f"     This entry was likely created before engine_version logging was implemented")
            status = 1
        elif top_engine_version:
            if top_engine_version != env_engine_version:
                print(f"  ❌ FAIL: engine_version mismatch")
                print(f"     Summary: {top_engine_version}")
                print(f"     Env log:  {env_engine_version}")
                status = 1
            else:
                print(f"  ✅ PASS: engine_version consistent ({env_engine_version})")
        else:
            print(f"  ⚠️  WARN: engine_version in env log but not in summary top-level")
    else:
        print(f"  ⚠️  WARN: No environment log entries found (skipping env checks)")

    # Check 3: Aggregator consistency
    print("\n[CHECK 3] Aggregator consistency")
    agg_row = load_agg_row_for_subject(subject_id)
    if agg_row:
        print(f"  [INFO] Aggregate row found")
        
        # Check each critical field
        for field in ("client_commit", "engine_commit", "engine_version"):
            s_val = summary.get(field)
            a_val = agg_row.get(field)
            
            if s_val and a_val:
                if s_val != a_val:
                    print(f"  ❌ FAIL: {field} mismatch")
                    print(f"     Summary:   {s_val}")
                    print(f"     Aggregate: {a_val}")
                    status = 1
                else:
                    print(f"  ✅ PASS: {field} consistent ({s_val[:12] if len(s_val) > 12 else s_val}...)")
            elif s_val and not a_val:
                print(f"  ❌ FAIL: {field} in summary but missing in aggregate")
                status = 1
            elif not s_val and a_val:
                print(f"  ⚠️  WARN: {field} in aggregate but missing in summary")
            else:
                print(f"  ⚠️  WARN: {field} missing in both summary and aggregate")
    else:
        print(f"  ⚠️  WARN: No aggregate row found (skipping aggregator checks)")

    # Check 4: Required reproducibility fields
    print("\n[CHECK 4] Required reproducibility fields")
    required_fields = {
        "client_commit": "Client repository commit SHA",
        "engine_commit": "Engine repository commit SHA",
        "subject_id": "Subject identifier (double-blind)",
        "repo_url": "Repository URL",
        "branch": "Branch name",
        "audit_date": "Audit date"
    }
    
    missing = []
    for field, description in required_fields.items():
        if field not in summary or not summary[field]:
            missing.append(f"{field} ({description})")
        else:
            print(f"  ✅ {field}: {summary[field][:50] if len(str(summary[field])) > 50 else summary[field]}")
    
    if missing:
        print(f"  ❌ FAIL: Missing required fields: {', '.join(missing)}")
        status = 1
    else:
        print(f"  ✅ PASS: All required reproducibility fields present")

    return status


def main():
    """Main entry point."""
    subject_id = sys.argv[1] if len(sys.argv) > 1 else "SUBJECT_CHARLIE"
    
    exit_code = check_subject(subject_id)
    
    print(f"\n{'='*60}")
    if exit_code == 0:
        print(f"[PASS] Scientific gate checks passed for {subject_id}")
        print(f"\nThis trial is scientifically consistent and ready for:")
        print(f"  - Research publication")
        print(f"  - Case study use")
        print(f"  - Monetization (client reports)")
    else:
        print(f"[FAIL] Scientific gate checks failed for {subject_id}")
        print(f"\nThis trial has consistency issues that must be fixed before:")
        print(f"  - Research publication")
        print(f"  - Case study use")
        print(f"  - Monetization (client reports)")
        print(f"\nNext steps:")
        print(f"  1. Fix the issues identified above")
        print(f"  2. Re-run this verification script")
        print(f"  3. Optionally backfill missing data for this trial")
    print(f"{'='*60}\n")
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

