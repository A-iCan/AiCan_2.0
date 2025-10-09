#!/usr/bin/env python3
"""Atomic JSON write utilities for crash-safety"""
import json, os, tempfile, shutil
from pathlib import Path

def atomic_write_json(path: Path, data: dict):
    """Write JSON atomically with temp file + rename"""
    path = Path(path)
    # Ensure parent directory exists and is writable
    parent_dir = path.parent.resolve()
    if not parent_dir.is_dir():
        parent_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(parent_dir), prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        shutil.move(tmp, path)
    except:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise

def atomic_read_json(path: Path):
    """Read JSON safely"""
    with open(path) as f:
        return json.load(f)
