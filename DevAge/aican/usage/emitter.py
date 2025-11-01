#!/usr/bin/env python3
"""
Lightweight usage emitter for agents.

Priority:
1) If USAGE_EVENT_WEBHOOK_URL is set → POST JSON event there
2) Else if USAGE_EVENT_FILE is set → append JSONL
3) Else no-op (safe default)
"""
import json
import os
import sys
import time
from datetime import datetime
from typing import Any, Dict, Optional

try:
    import requests  # available in Actions; optional at runtime
except Exception:
    requests = None


def _now_iso() -> str:
    try:
        return datetime.utcnow().isoformat() + "Z"
    except Exception:
        return str(time.time())


def emit_usage_event(
    agent_id: str,
    event: str,
    quantity: int = 1,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    payload = {
        "ts": int(time.time()),
        "ts_iso": _now_iso(),
        "agent_id": agent_id,
        "event": event,
        "quantity": int(quantity),
        "metadata": metadata or {},
    }

    # (1) HTTP webhook
    url = os.getenv("USAGE_EVENT_WEBHOOK_URL", "").strip()
    if url and requests:
        try:
            requests.post(url, json=payload, timeout=5)
            return
        except Exception:
            pass  # fall through to file

    # (2) JSONL file (repository-local)
    fpath = os.getenv("USAGE_EVENT_FILE", "DevAge/billing/usage_events.jsonl")
    try:
        os.makedirs(os.path.dirname(fpath), exist_ok=True)
        with open(fpath, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
    except Exception:
        # (3) no-op
        sys.stderr.write("[usage-emitter] failed to write usage event; continuing\n")
