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

    # HARDENED ROUTING: All intake MUST pass through Subscription-First router (mandatory gate)
    # Respects SUBSCRIPTION_ROUTING_ENABLED environment variable for consistency
    if event in {"issue_comment", "pull_request_review_comment"}:
        comment = payload.get("comment", {}).get("body", "")
        if "@AiCan-Orchestrator" in comment:
            # MANDATORY: Route through Subscription-First router before any dispatch
            from orchestrator.services.subscription_router import SubscriptionRouter
            from orchestrator.services.bus import append_task

            # Check if subscription routing is enabled (respects environment variable)
            subscription_routing_enabled = os.environ.get("SUBSCRIPTION_ROUTING_ENABLED", "true").lower() == "true"

            # Create task payload for routing
            task_payload = {
                "source": "github",
                "delivery": delivery,
                "event": event,
                "ts": datetime.now(timezone.utc).isoformat(),
                "comment": comment,
                "repo": payload.get("repository", {}).get("full_name"),
                "issue": payload.get("issue", {}).get("number") or payload.get("pull_request", {}).get("number"),
                "correlation_id": f"webhook-{delivery}",
                "routing_enabled": subscription_routing_enabled,
            }

            # Route through subscription-first gate (enforces quotas, prioritizes subscriptions)
            try:
                router = SubscriptionRouter()
                routed_task = router.route(task_payload) if subscription_routing_enabled else task_payload

                # Only append if routing succeeded (quotas not exhausted)
                if routed_task:
                    append_task(routed_task)
                else:
                    # Routing failed due to quota exhaustion or subscription unavailability
                    return JSONResponse(
                        {"error": "subscription_router_quota_exhausted", "ok": False},
                        status_code=429
                    )
            except Exception as router_error:
                # Router service unavailable - return 503 so GitHub retries
                import traceback
                error_trace = traceback.format_exc()
                return JSONResponse(
                    {
                        "error": "routing_service_unavailable",
                        "ok": False,
                        "detail": str(router_error)
                    },
                    status_code=503
                )
    return JSONResponse({"ok": True})

app = Starlette(debug=False, routes=[Route("/webhook", webhook, methods=["POST"])])

