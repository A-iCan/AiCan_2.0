from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, Dict, Any
import hmac
import hashlib
import os

from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import PlainTextResponse

from aican.agents.registry import get_registry_counters
from aican.agents.master_taa_agent import MasterTAAAgent
from aican.agents.social.base import SocialChannel, SocialPost
from aican.agents.social.facebook_agent import FacebookAgent
from aican.agents.social.instagram_agent import InstagramAgent


app = FastAPI(title="AiCan Agents API", version="0.1.0")


# Metrics
AGENT_RUNS = Counter("agent_runs_total", "Total agent run loops", ["agent"])
SOCIAL_GUARDRAIL_SUCCESS = Counter(
    "social_guardrail_success_total", "Social guardrail successes", ["channel"]
)
SOCIAL_GUARDRAIL_FAIL = Counter(
    "social_guardrail_fail_total", "Social guardrail failures", ["channel"]
)


class SocialPublishRequest(BaseModel):
    channel: SocialChannel
    caption: Optional[str] = None
    content: Optional[str] = None
    media_url: Optional[str] = None
    dry_run: bool = True

class TuDelegateRequest(BaseModel):
    agent: str
    task: str
    payload: Dict[str, Any] = {}


@app.get("/healthz")
def healthz() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> PlainTextResponse:
    data = generate_latest()
    return PlainTextResponse(content=data, media_type=CONTENT_TYPE_LATEST)


@app.get("/registry/counters")
def registry_counters() -> Dict[str, Any]:
    return get_registry_counters()


@app.post("/agents/master/run")
def run_master_once() -> Dict[str, Any]:
    agent = MasterTAAAgent()
    ops = agent.run_autonomous_loop()
    AGENT_RUNS.labels(agent="master_taa").inc()
    return {"opportunities": len(ops)}


@app.post("/agents/social/publish")
def social_publish(req: SocialPublishRequest) -> Dict[str, Any]:
    if req.channel in (SocialChannel.FACEBOOK, SocialChannel.FACEBOOK_PAGE):
        agent = FacebookAgent(dry_run=req.dry_run)
    elif req.channel in (SocialChannel.INSTAGRAM, SocialChannel.INSTAGRAM_BUSINESS):
        agent = InstagramAgent(dry_run=req.dry_run)
    else:
        raise HTTPException(status_code=400, detail="Unsupported channel")

    post = SocialPost(channel=req.channel, content=req.content, caption=req.caption, media_url=req.media_url)
    res = agent.publish(post)
    status = getattr(res, "status", "UNKNOWN")
    if status == "SUCCESS":
        SOCIAL_GUARDRAIL_SUCCESS.labels(channel=req.channel.value).inc()
    elif status == "FAILED":
        SOCIAL_GUARDRAIL_FAIL.labels(channel=req.channel.value).inc()

    return {"status": status, "channel": getattr(res, "channel", None), "error": getattr(res, "error", None)}

@app.post("/agents/tu/delegate")
def tu_delegate(req: TuDelegateRequest) -> Dict[str, Any]:
    # Minimal delegator: log intent; future: integrate with real tu_agent_supervisor
    AGENT_RUNS.labels(agent="tu_delegate").inc()
    accepted = req.agent in {"facebook", "instagram", "sales", "product", "master_taa"}
    return {
        "accepted": accepted,
        "routed_to": req.agent if accepted else None,
        "task": req.task,
        "payload_keys": list(req.payload.keys()),
    }

def _verify_hmac(secret: str, body: bytes, signature: str) -> bool:
    try:
        # Allow forms like "sha256=hex" or raw hex
        sig = signature.split("=", 1)[-1].strip()
        digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(digest, sig)
    except Exception:
        return False

@app.post("/webhooks/gumroad")
async def gumroad_webhook(request: Request) -> Dict[str, Any]:
    secret = os.environ.get("N8N_HMAC_SECRET", "")
    raw = await request.body()
    sig = request.headers.get("X-Signature") or request.headers.get("X-Hub-Signature", "")
    if not secret or not sig or not _verify_hmac(secret, raw, sig):
        raise HTTPException(status_code=401, detail="invalid signature")
    # Minimal parse
    try:
        body = await request.json()
    except Exception:
        body = {"raw": raw.decode("utf-8", errors="replace")}
    # Emit metrics
    AGENT_RUNS.labels(agent="gumroad_webhook").inc()
    # Naive transform to opportunity fields (future: richer mapping)
    email = (body.get("purchaser", {}) or {}).get("email") or body.get("email")
    product = body.get("product_id") or body.get("product_name") or "UNKNOWN"
    price = body.get("price") or 0
    # Return normalized envelope that Tu can consume
    return {
        "status": "accepted",
        "lead_email": email,
        "product": product,
        "price": price,
        "received_at": request.headers.get("Date"),
    }


