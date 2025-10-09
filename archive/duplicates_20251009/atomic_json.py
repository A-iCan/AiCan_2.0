#!/usr/bin/env python3
"""
Atomic JSON write utilities for crash-safety
Based on: https://danluu.com/file-consistency/
"""
import json, os, tempfile, shutil
from pathlib import Path

def atomic_write_json(path: Path, data: dict):
    """Write JSON atomically with temp file + rename"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())  # Force to disk
        shutil.move(tmp, path)  # Atomic rename
    except:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise

def atomic_append_jsonl(path: Path, data: dict):
    """Append to JSONL atomically"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a') as f:
        f.write(json.dumps(data) + "\n")
        f.flush()
        os.fsync(f.fileno())
