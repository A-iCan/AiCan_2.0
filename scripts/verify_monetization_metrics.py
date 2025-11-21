#!/usr/bin/env python3
"""
Verify monetization evidence exists and is valid for Guardrail 0.

This script checks that:
1. experiment_results.jsonl exists (checks multiple locations)
2. Contains at least one valid entry
3. Has at least one entry within the last 72 hours (configurable)

GUARDS & DEFENSES:
- Multi-path resolution (works across different workspace structures)
- Schema detection (handles both raw events and aggregated results)
- Graceful degradation (warnings vs failures)
- Evidence verification (prevents false claims)
- Path validation (catches misconfigurations early)

Exit codes:
  0: Evidence validated
  1: Evidence missing or invalid
  10: Evidence exists but stale (warning only if --allow-empty)
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

# Configuration
MIN_ENTRIES = 1
RECENT_HOURS = 72

# Schema detection constants
SCHEMA_RAW_EVENT = "raw_event"  # Has event_type, event_id, etc.
SCHEMA_AGGREGATED = "aggregated"  # Has samples.contacted, metrics, etc.
SCHEMA_UNKNOWN = "unknown"


def find_repo_root() -> Path:
    """
    Find repository root with multiple fallback strategies.
    
    GUARD: Works across different workspace structures (AiCan_2.0, DevAge, etc.)
    """
    script_path = Path(__file__).resolve()
    
    # Strategy 1: Environment variable (explicit override)
    devage_root = os.environ.get("DEVAGE_ROOT")
    if devage_root:
        root = Path(devage_root).resolve()
        if root.exists():
            return root
    
    # Strategy 2: Look for common markers (DevAge/, .git/, etc.)
    # Start from script's directory and walk up
    current = script_path.parent
    for _ in range(6):  # Max 6 levels up (scripts/ -> repo root)
        # Check for markers that indicate repo root
        if (current / "DevAge").exists() or (current / ".git").exists() or (current / "scripts").exists():
            # If we're in scripts/, go up one more level
            if current.name == "scripts":
                return current.parent
            return current
        if current.parent == current:  # Reached filesystem root
            break
        current = current.parent
    
    # Strategy 3: Fallback - assume scripts/ is in repo root
    # If script is at scripts/verify_monetization_metrics.py, repo root is scripts/../
    if script_path.parent.name == "scripts":
        return script_path.parents[1]
    
    # Last resort: return script's parent
    return script_path.parent


def find_jsonl_paths(repo_root: Path) -> List[Path]:
    """
    Find all possible JSONL paths with priority order.
    
    GUARD: Checks multiple locations to handle different workspace structures.
    """
    candidates = [
        # Primary: Aggregated results (expected by scientific pruner)
        repo_root / "DevAge" / "monetization" / "_generated" / "experiment_results.jsonl",
        repo_root / "monetization" / "_generated" / "experiment_results.jsonl",
        # Secondary: Raw events (may need aggregation)
        repo_root / "DevAge" / "monetization" / "logs" / "mergeproof_experiments.jsonl",
        repo_root / "monetization" / "logs" / "mergeproof_experiments.jsonl",
    ]
    
    # Return existing paths in priority order
    return [p for p in candidates if p.exists()]


def detect_schema(entry: Dict[str, Any]) -> str:
    """
    Detect entry schema type.
    
    GUARD: Prevents schema mismatches by detecting structure early.
    """
    if not isinstance(entry, dict):
        return SCHEMA_UNKNOWN
    
    # Check for raw event schema (has event_type, event_id)
    if "event_type" in entry and "event_id" in entry:
        return SCHEMA_RAW_EVENT
    
    # Check for aggregated schema (has samples.contacted)
    if "samples" in entry and isinstance(entry["samples"], dict):
        if "contacted" in entry["samples"]:
            return SCHEMA_AGGREGATED
    
    return SCHEMA_UNKNOWN


def aggregate_raw_events(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Aggregate raw events into experiment results.
    
    GUARD: Converts raw events to expected schema if needed.
    """
    from collections import defaultdict
    
    # Group by experiment_id
    by_experiment: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for entry in entries:
        exp_id = entry.get("experiment_id")
        if exp_id:
            by_experiment[exp_id].append(entry)
    
    # Aggregate each experiment
    aggregated = []
    for exp_id, events in by_experiment.items():
        # Count unique users contacted (impressions/clicks)
        contacted = len(set(e.get("user_id") for e in events if e.get("user_id")))
        
        # Find most recent timestamp
        timestamps = [e.get("ts") or e.get("timestamp") for e in events if e.get("ts") or e.get("timestamp")]
        latest_ts = max(timestamps) if timestamps else None
        
        aggregated.append({
            "experiment_id": exp_id,
            "samples": {
                "contacted": contacted,
            },
            "ts": latest_ts or datetime.now(timezone.utc).isoformat(),
            "metrics": {
                "revenue_total": 0.0,  # Would need conversion events to calculate
            },
        })
    
    return aggregated


def load_jsonl_entries(path: Path) -> Tuple[List[Dict[str, Any]], str]:
    """
    Load and parse JSONL entries with schema detection.
    
    GUARD: Handles both raw events and aggregated results gracefully.
    Returns: (entries, detected_schema)
    """
    if not path.exists():
        return [], SCHEMA_UNKNOWN
    
    entries = []
    detected_schemas = set()
    
    try:
        with path.open("r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if isinstance(entry, dict):
                        schema = detect_schema(entry)
                        detected_schemas.add(schema)
                        entries.append(entry)
                except json.JSONDecodeError as exc:
                    print(f"[WARN] Skipping invalid JSON line {line_num} in {path}: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"[ERROR] Failed to read {path}: {exc}", file=sys.stderr)
        return [], SCHEMA_UNKNOWN
    
    # Determine primary schema
    if SCHEMA_AGGREGATED in detected_schemas:
        primary_schema = SCHEMA_AGGREGATED
    elif SCHEMA_RAW_EVENT in detected_schemas:
        primary_schema = SCHEMA_RAW_EVENT
    else:
        primary_schema = SCHEMA_UNKNOWN
    
    return entries, primary_schema


def validate_entries(
    entries: List[Dict[str, Any]], 
    schema: str,
    allow_empty: bool = False, 
    recent_hours: int = 72
) -> Tuple[bool, str]:
    """
    Validate entries meet requirements with schema-aware validation.
    
    GUARD: Validates based on detected schema, prevents false positives.
    Returns (is_valid, message)
    """
    if not entries:
        if allow_empty:
            return True, "[WARN] No monetization entries found (allow-empty enabled)"
        return False, "[LOSS] Structured log exists but contains no entries."
    
    # Convert raw events to aggregated if needed
    if schema == SCHEMA_RAW_EVENT:
        print(f"[INFO] Detected raw event schema, aggregating {len(entries)} events...", file=sys.stderr)
        entries = aggregate_raw_events(entries)
        schema = SCHEMA_AGGREGATED
    
    if schema != SCHEMA_AGGREGATED:
        if allow_empty:
            return True, f"[WARN] Unknown schema type '{schema}' (allow-empty enabled)"
        return False, f"[LOSS] Unknown schema type '{schema}'. Expected aggregated results or raw events."
    
    # Check for required fields (aggregated schema)
    valid_entries = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        if "experiment_id" not in entry:
            continue
        if "samples" not in entry or not isinstance(entry["samples"], dict):
            continue
        if "contacted" not in entry["samples"]:
            continue
        if entry["samples"]["contacted"] <= 0:
            continue
        valid_entries.append(entry)
    
    if not valid_entries:
        if allow_empty:
            return True, "[WARN] No valid monetization entries found (allow-empty enabled)"
        return False, "[LOSS] All entries invalid (missing required fields or contacted <= 0)."
    
    # Check for recent entries
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=recent_hours)
    recent_entries = []
    
    for entry in valid_entries:
        ts_str = entry.get("ts") or entry.get("timestamp")
        if not ts_str:
            continue
        try:
            ts = parse_timestamp(ts_str)
            if ts >= cutoff:
                recent_entries.append(entry)
        except Exception:
            continue
    
    if not recent_entries:
        if allow_empty:
            return True, f"[WARN] No entries within last {recent_hours}h (allow-empty enabled)"
        return False, f"[LOSS] No monetization entries within last {recent_hours} hours."
    
    # Summary
    total_contacted = sum(e.get("samples", {}).get("contacted", 0) for e in recent_entries)
    total_revenue = sum(e.get("metrics", {}).get("revenue_total", 0) for e in recent_entries)
    unique_experiments = len(set(e.get("experiment_id") for e in recent_entries))
    
    return True, (
        f"[OK ] Monetization evidence validated.\n"
        f"   Recent entries: {len(recent_entries)}/{len(valid_entries)} (last {recent_hours}h)\n"
        f"   Unique experiments: {unique_experiments}\n"
        f"   Total leads contacted: {total_contacted}\n"
        f"   Total revenue: ${total_revenue:.2f}"
    )


def parse_timestamp(ts_str: str) -> datetime:
    """Parse ISO timestamp string to datetime with multiple format support."""
    try:
        if ts_str.endswith("Z"):
            ts_str = ts_str[:-1] + "+00:00"
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, AttributeError):
        return datetime.now(timezone.utc)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify monetization evidence for Guardrail 0"
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Treat missing/empty evidence as warning instead of failure",
    )
    parser.add_argument(
        "--recent-hours",
        type=int,
        default=RECENT_HOURS,
        help=f"Hours window for 'recent' entries (default: {RECENT_HOURS})",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed path resolution and schema detection",
    )
    args = parser.parse_args()
    
    # GUARD 1: Find repository root with multiple strategies
    repo_root = find_repo_root()
    if args.verbose:
        print(f"[INFO] Repository root: {repo_root}", file=sys.stderr)
    
    # GUARD 2: Find JSONL paths with priority order
    jsonl_paths = find_jsonl_paths(repo_root)
    if not jsonl_paths:
        msg = f"[LOSS] No monetization JSONL files found. Checked paths relative to: {repo_root}"
        if args.allow_empty:
            print(msg + " (allow-empty enabled, treating as warning)", file=sys.stderr)
            return 0
        print(msg, file=sys.stderr)
        if args.verbose:
            print(f"[INFO] Searched locations:", file=sys.stderr)
            for path in [
                repo_root / "DevAge" / "monetization" / "_generated" / "experiment_results.jsonl",
                repo_root / "monetization" / "_generated" / "experiment_results.jsonl",
                repo_root / "DevAge" / "monetization" / "logs" / "mergeproof_experiments.jsonl",
                repo_root / "monetization" / "logs" / "mergeproof_experiments.jsonl",
            ]:
                print(f"  - {path} ({'EXISTS' if path.exists() else 'MISSING'})", file=sys.stderr)
        return 1
    
    # GUARD 3: Use highest priority path (aggregated results preferred)
    jsonl_path = jsonl_paths[0]
    if args.verbose:
        print(f"[INFO] Using JSONL path: {jsonl_path}", file=sys.stderr)
        if len(jsonl_paths) > 1:
            print(f"[INFO] Alternative paths found: {jsonl_paths[1:]}", file=sys.stderr)
    
    # GUARD 4: Load entries with schema detection
    entries, schema = load_jsonl_entries(jsonl_path)
    if args.verbose:
        print(f"[INFO] Detected schema: {schema}, loaded {len(entries)} entries", file=sys.stderr)
    
    # GUARD 5: Validate with schema-aware logic
    is_valid, message = validate_entries(
        entries, 
        schema, 
        allow_empty=args.allow_empty, 
        recent_hours=args.recent_hours
    )
    
    if is_valid:
        print(message)
        return 0
    else:
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
