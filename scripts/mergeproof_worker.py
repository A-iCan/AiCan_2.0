#!/usr/bin/env python
# scripts/mergeproof_worker.py

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict

from aican.mergeproof.service import run_analysis_request
from aican.mergeproof.models import MergeProofAnalysisRequest, RepoProvider, AnalysisStatus

REPO_ROOT = Path(__file__).resolve().parents[1]
QUEUE_FILE = REPO_ROOT / "data" / "mergeproof" / "queue.jsonl"
RESULTS_FILE = REPO_ROOT / "data" / "mergeproof" / "results.jsonl"
QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)


def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    line = json.dumps(payload, sort_keys=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _load_queue_items() -> Dict[str, Dict[str, object]]:
    if not QUEUE_FILE.exists():
        return {}
    items: Dict[str, Dict[str, object]] = {}
    with QUEUE_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            req_id = str(obj.get("request_id", ""))
            if req_id:
                items[req_id] = obj
    return items


def _truncate_queue() -> None:
    # simple reset; for more advanced behavior, implement a real queue
    QUEUE_FILE.write_text("", encoding="utf-8")


def process_queue_once() -> int:
    items = _load_queue_items()
    if not items:
        return 0

    processed = 0

    for req_id, payload in items.items():
        try:
            req = MergeProofAnalysisRequest(
                request_id=req_id,
                repo_id=str(payload["repo_id"]),
                provider=RepoProvider(str(payload["provider"])),
                external_repo_slug=str(payload["external_repo_slug"]),
                pr_number=payload.get("pr_number"),
                commit_sha=payload.get("commit_sha"),
                triggered_by=str(payload.get("triggered_by", "worker")),
                status=AnalysisStatus.PENDING,
            )
        except Exception as exc:
            _append_jsonl(
                RESULTS_FILE,
                {
                    "request_id": req_id,
                    "status": "failed",
                    "error": f"failed to reconstruct request: {repr(exc)}",
                },
            )
            continue

        result = run_analysis_request(req)
        _append_jsonl(RESULTS_FILE, result.to_dict())
        processed += 1

    _truncate_queue()
    return processed


def main() -> int:
    print(f"[mergeproof_worker] Watching queue: {QUEUE_FILE}")
    while True:
        count = process_queue_once()
        if count > 0:
            print(f"[mergeproof_worker] processed {count} items")
        time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())

