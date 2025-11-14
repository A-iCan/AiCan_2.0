#!/usr/bin/env python3
"""
Oboe Writer Adapter - C³ Bus Integration

Provides a unified interface for writing to bus files using:
1. oboe.edit_file (when available) for audit trail
2. Direct file append (fallback)

Part of AVE v24 C³ Bus integration.
"""

import os
import json


def _ensure_parent(path: str):
    """Ensure parent directory exists"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


# Attempt to import oboe client; fallback to local file operations
try:
    import oboe  # pragma: no cover
    _HAS_OBOE = True
except Exception:  # noqa: BLE001
    _HAS_OBOE = False


def append_jsonl(path: str, record: dict):
    """
    Append a JSON record to a JSONL file.
    
    Uses oboe.edit_file when available for audit trail,
    otherwise falls back to direct file append.
    
    Args:
        path: Path to JSONL file
        record: Dictionary to append as JSON line
    """
    line = json.dumps(record, ensure_ascii=False)
    _ensure_parent(path)
    
    if _HAS_OBOE and os.environ.get("C3_USE_OBOE", "false").lower() == "true":
        # Use oboe.edit_file for audit trail
        oboe.edit_file(path, operation="append", content=line + "\n")  # type: ignore[attr-defined]
    else:
        # Fallback to direct file append
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def read_jsonl(path: str, limit: int = 1000) -> list:
    """
    Read JSONL file with error handling.
    
    Args:
        path: Path to JSONL file
        limit: Maximum number of lines to read
    
    Returns:
        List of parsed JSON objects
    """
    if not os.path.exists(path):
        return []
    
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= limit:
                break
            try:
                records.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue  # Skip malformed lines
    
    return records

