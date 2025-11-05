#!/usr/bin/env python3
import base64
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse
from starlette.routing import Route

REPO_STATE_DIR = Path(".github/agent_state")
REPO_STATE_DIR.mkdir(parents=True, exist_ok=True)
DELIVERED_DIR = REPO_STATE_DIR / "delivered"
DELIVERED_DIR.mkdir(exist_ok=True)

WEBHOOK_SECRET = os.environ.get("GITHUB_WEBHOOK_SECRET", "")
REPLAY_TTL_SECONDS = 60 * 10  # ten minutes

async def verify_signature(request: Request) -> bool:
    sig = request.headers.get("X-Hub-Signature-256", "")
    if not sig.startswith("sha256="):
        return False
    body = await request.body()
    digest = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest("sha256=" + digest, sig)

async def webhook(request: Request):
    if not await verify_signature(request):
        return PlainTextResponse("signature mismatch", status_code=401)

    event = request.headers.get("X-GitHub-Event", "")
    delivery = request.headers.get("X-GitHub-Delivery", "")
    ts_hdr = request.headers.get("X-GitHub-Delivery-Timestamp") or ""

    # Replay protection
    try:
        delivered_ts = datetime.fromisoformat(ts_hdr.replace("Z", "+00:00")) if ts_hdr else datetime.now(timezone.utc)
    except Exception:
        delivered_ts = datetime.now(timezone.utc)
    if (datetime.now(timezone.utc) - delivered_ts).total_seconds() > REPLAY_TTL_SECONDS:
        return PlainTextResponse("stale", status_code=202)

    ledger = (DELIVERED_DIR / f"{delivery}.json")
    if ledger.exists():
        return PlainTextResponse("duplicate", status_code=200)

    payload = await request.json()

    # Persist ledger atomically
    tmp = ledger.with_suffix(".tmp")
    tmp.write_text(json.dumps({"event": event, "payload": payload}, indent=2))
    tmp.replace(ledger)

    # Minimal routing: only accept explicit agent mentions
    if event in {"issue_comment", "pull_request_review_comment"}:
        comment = payload.get("comment", {}).get("body", "")
        if "@AiCan-Orchestrator" in comment:
            # Enqueue task for orchestrator (append to message bus)
            from orchestrator.services.bus import append_task
            append_task({
                "source": "github",
                "delivery": delivery,
                "event": event,
                "ts": datetime.now(timezone.utc).isoformat(),
                "comment": comment,
                "repo": payload.get("repository", {}).get("full_name"),
                "issue": payload.get("issue", {}).get("number") or payload.get("pull_request", {}).get("number"),
            })
    return JSONResponse({"ok": True})

app = Starlette(debug=False, routes=[Route("/webhook", webhook, methods=["POST"])])

