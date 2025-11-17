"""
Simple JSONL registry for ADSM hypotheses and runs.
"""
from __future__ import annotations
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable

REGISTRY_FILE = Path("outcome_locks/adsm_registry.jsonl")
REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)


def append_record(record: Dict[str, Any]) -> None:
    with open(REGISTRY_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")


def read_records(limit: int | None = None) -> Iterable[Dict[str, Any]]:
    if not REGISTRY_FILE.exists():
        return []
    out = []
    with open(REGISTRY_FILE) as f:
        for i, line in enumerate(f, 1):
            try:
                out.append(json.loads(line))
            except Exception:
                continue
            if limit and i >= limit:
                break
    return out


